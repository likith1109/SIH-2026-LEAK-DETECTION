"""
End-to-end P3 pipeline. Produces the structured result for P4 (alerting).

Usage: python3 pipeline.py
Requires artifacts/predictions_residuals.parquet to exist (run inference.py first).
"""
import json
import pandas as pd

import anomaly_detection as ad
import valve_isolation as vi

GROUND_TRUTH = {  # for the printed self-check only; NOT used by the pipeline itself
    'leak_1': {'pipe': 'P5', 'nodes': {'J4', 'J5'}, 'window': (21600, 64800)},
    'leak_2': {'pipe': 'P12', 'nodes': {'J7', 'J8'}, 'window': (14400, 72000)},
    'leak_3': {'pipe': 'P2', 'nodes': {'J1', 'J2'}, 'window': (7200, 79200)},
    'leak_4': {'pipe': 'P18', 'nodes': {'J9', 'J12'}, 'window': (28800, 57600)},
}

# Nodes empirically found to be chronic false-positive anomaly candidates
# across multiple leak scenarios in this baseline model -- flagged in the
# output itself, not just in code comments, per team decision.
CHRONICALLY_UNRELIABLE_NODES = {'J2', 'J6'}


def run_pipeline_for_scenario(df_z, G, scenario_id, disruption_threshold_pct=25.0, top_n=3):
    ranking = ad.localize_leak(df_z, scenario_id)
    candidates = list(ranking.index[:top_n])
    primary = candidates[0]
    alternates = candidates[1:]

    iso = vi.isolate_leak(G, primary, disruption_threshold_pct, alternates=alternates)

    result = {
        'scenario_id': scenario_id,
        'leak_localization': {
            'primary_candidate': primary,
            'alternate_candidates': alternates,
            'primary_anomaly_score_z': round(float(ranking.loc[primary, 'mean']), 3),
            'method': 'per-node z-score vs normal-scenario baseline, mean pressure+head residual',
            'candidate_reliability_note': (
                f'{primary} is a node flagged as chronically hard-to-predict by this '
                f'baseline model across multiple scenarios -- treat with extra caution.'
                if primary in CHRONICALLY_UNRELIABLE_NODES else None
            ),
        },
        'valve_isolation': {
            'status': iso['status'],
            'auto_recommended': iso['auto_recommended'],
            'valves_to_close': iso['valves_to_close'],
            'network_disruption_pct': iso['network_disruption_pct'],
            'message': iso['message'],
        },
        'assumptions': [
            'Valves assumed present at both ends of every pipe (no real valve '
            'placement data exists in the simulated dataset).',
            'Localization uses only nodes with a normal-scenario baseline '
            '(the synthetic leak-injection node itself is excluded).',
            f'Isolation plans disrupting more than {disruption_threshold_pct}% of the '
            'network are NOT auto-recommended; manual verification is flagged instead.',
        ],
    }
    return result


if __name__ == '__main__':
    df = pd.read_parquet('artifacts/predictions_residuals.parquet')
    baselines = ad.build_node_baselines(df)
    df_z = ad.compute_zscores(df, baselines)
    G = vi.build_base_graph()

    all_results = []
    for sid in ['leak_1', 'leak_2', 'leak_3', 'leak_4']:
        result = run_pipeline_for_scenario(df_z, G, sid)
        all_results.append(result)

        gt = GROUND_TRUTH[sid]
        correct = result['leak_localization']['primary_candidate'] in gt['nodes']
        print(f"=== {sid} (ground truth: {gt['pipe']}, nodes {sorted(gt['nodes'])}, "
              f"primary pick correct = {correct}) ===")
        print(json.dumps(result, indent=2))
        print()

    with open('artifacts/pipeline_output.json', 'w') as f:
        json.dump(all_results, f, indent=2)
    print('Saved full structured output to artifacts/pipeline_output.json')
