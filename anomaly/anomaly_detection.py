"""
Per-node z-score anomaly detection, calibrated against the `normal` scenario.

Why z-score and not raw residual: baseline GNN pressure MAE is comparable to
(or bigger than) the actual leak-driven pressure drop, and different nodes
have very different baseline prediction difficulty regardless of leaks
(verified empirically -- see NOTES.md). Raw residual thresholds would just
flag whichever node the model is worst at, not the leaking one. Z-scoring
each node against its OWN normal-scenario noise distribution removes that
per-node bias.
"""
import numpy as np
import pandas as pd

TARGETS = ['pressure', 'head']  # demand excluded: GNN demand MAE (0.0075-0.0107)
# is currently WORSE than the naive mean-baseline (0.0084-0.0092) per both
# AGENTS.md and our own retrain -- not a reliable anomaly signal right now.


JUNCTION_NODES = {f'J{i}' for i in range(1, 16)}  # exclude R1/T1 (sources, not leak sites)


def build_node_baselines(df):
    """
    Per-node mean/std of residuals from the `normal` scenario.

    Uses ALL base nodes (both 'observed' and 'hidden' under the sensor mask),
    not just hidden ones. Verified empirically that 'observed' nodes still
    get a real, non-trivial model prediction (std 8-49m, not a passthrough)
    since SAGEConv aggregates over neighbors regardless of whether a node's
    own true value was fed in. This matters: with only 8/17 nodes hidden,
    restricting to hidden-only meant leak_3 and leak_4's true leak-adjacent
    junctions (J1/J2 and J9/J12) were never checkable at all, since they
    happened to fall in the 'observed' set under our fixed mask.
    """
    normal = df[df.scenario_id == 'normal']
    baselines = {}
    for node_id, grp in normal.groupby('node_id'):
        stats = {}
        for t in TARGETS:
            vals = grp[f'residual_{t}'].values
            stats[t] = {'mean': vals.mean(), 'std': max(vals.std(), 1e-6)}
        baselines[node_id] = stats
    return baselines


def compute_zscores(df, baselines):
    df = df.copy()  # now scoring ALL base nodes, observed + hidden alike
    for t in TARGETS:
        z_col = f'z_{t}'
        df[z_col] = np.nan
        for node_id, stats in baselines.items():
            mask = df.node_id == node_id
            df.loc[mask, z_col] = (
                (df.loc[mask, f'residual_{t}'] - stats[t]['mean']) / stats[t]['std']
            )
    # leak-injected node has no `normal`-scenario baseline (it doesn't exist
    # in the normal topology) -- keep its raw residual separately, flagged
    df['has_baseline'] = df.node_id.isin(baselines.keys())
    df['combined_abs_z'] = df[[f'z_{t}' for t in TARGETS]].abs().mean(axis=1)
    return df


def localize_leak(df_z, scenario_id, t_start=None, t_end=None):
    """
    Aggregate |z| per node, using only nodes with a real baseline (excludes
    the synthetic leak-split node itself -- detecting "the phantom node I
    inserted" isn't a valid signal for a real deployment where no such node
    exists ahead of time).

    If t_start/t_end given, restrict to that window (e.g. once an anomaly
    is FLAGGED, localize using only the timesteps since the flag -- rather
    than diluting the signal with hours of pre-leak normal behavior).
    """
    sub = df_z[(df_z.scenario_id == scenario_id) & (df_z.has_baseline)
               & (df_z.node_id.isin(JUNCTION_NODES))]
    if t_start is not None:
        sub = sub[(sub.timestep >= t_start) & (sub.timestep <= t_end)]
    agg = sub.groupby('node_id')['combined_abs_z'].agg(['mean', 'max', 'count'])
    agg = agg.sort_values('mean', ascending=False)
    return agg


if __name__ == '__main__':
    df = pd.read_parquet('artifacts/predictions_residuals.parquet')
    baselines = build_node_baselines(df)
    print('Per-node NORMAL-scenario baseline (mean residual, std residual):')
    for node_id, stats in baselines.items():
        print(f"  {node_id}: pressure mean={stats['pressure']['mean']:+.2f} "
              f"std={stats['pressure']['std']:.2f}")

    df_z = compute_zscores(df, baselines)

    ground_truth = {
        'leak_1': {'pipe': 'P5', 'nodes': {'J4', 'J5'}, 'window': (21600, 64800)},
        'leak_2': {'pipe': 'P12', 'nodes': {'J7', 'J8'}, 'window': (14400, 72000)},
        'leak_3': {'pipe': 'P2', 'nodes': {'J1', 'J2'}, 'window': (7200, 79200)},
        'leak_4': {'pipe': 'P18', 'nodes': {'J9', 'J12'}, 'window': (28800, 57600)},
    }

    print('\n' + '=' * 70)
    print('HONEST ACCURACY CHECK (full-scenario average vs. window-restricted)')
    print('=' * 70)
    hits_full_top1 = hits_full_top3 = hits_win_top1 = hits_win_top3 = 0
    for sid, gt in ground_truth.items():
        full = localize_leak(df_z, sid)
        win = localize_leak(df_z, sid, *gt['window'])

        full_top1 = full.index[0] in gt['nodes']
        full_top3 = bool(gt['nodes'] & set(full.index[:3]))
        win_top1 = win.index[0] in gt['nodes']
        win_top3 = bool(gt['nodes'] & set(win.index[:3]))

        hits_full_top1 += full_top1
        hits_full_top3 += full_top3
        hits_win_top1 += win_top1
        hits_win_top3 += win_top3

        print(f'\n{sid} (true leak pipe {gt["pipe"]}, nodes {sorted(gt["nodes"])}):')
        print(f'  Full-scenario avg -> top pick: {full.index[0]} (correct={full_top1}), '
              f'top-3: {list(full.index[:3])} (contains truth={full_top3})')
        print(f'  Window-only avg    -> top pick: {win.index[0]} (correct={win_top1}), '
              f'top-3: {list(win.index[:3])} (contains truth={win_top3})')

    print(f'\n--- SUMMARY over 4 leak scenarios ---')
    print(f'Full-scenario average : top-1 accuracy = {hits_full_top1}/4, top-3 accuracy = {hits_full_top3}/4')
    print(f'Window-restricted     : top-1 accuracy = {hits_win_top1}/4, top-3 accuracy = {hits_win_top3}/4')
