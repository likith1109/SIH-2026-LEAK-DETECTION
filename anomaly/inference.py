"""
Generates the P2 -> P3 handoff artifact that does NOT currently exist in the repo.

P2's train.py only prints metrics, it never saves predictions. This script:
  1. Loads P2's model.py and best_model.pt (read-only imports, no edits to /model)
  2. Runs the model on every scenario (normal, leak_1..4) using ONE fixed,
     deterministic sensor mask so residuals are comparable across scenarios
  3. Saves per-node, per-timestep predictions + residuals to anomaly/artifacts/

Run this before anomaly_detection.py.
"""
import os
import sys
import random
import numpy as np
import pandas as pd
import torch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'model'))
from model import Net                      # noqa: E402  (P2's model, read-only)
from dataset import load_scenario, generate_dominating_mask  # noqa: E402
from train import compute_normalization_stats, normalize_features  # noqa: E402

import network_utils as nu

DATA_ROOT = os.path.join(os.path.dirname(__file__), '..', 'simulation', 'data')
MODEL_PATH = os.path.join(os.path.dirname(__file__), '..', 'model', 'best_model.pt')
ARTIFACT_DIR = os.path.join(os.path.dirname(__file__), 'artifacts')
os.makedirs(ARTIFACT_DIR, exist_ok=True)

TRAIN_SCENARIOS = ['normal', 'leak_1', 'leak_2', 'leak_3']
TEST_SCENARIOS = ['leak_4']
ALL_SCENARIOS = TRAIN_SCENARIOS + TEST_SCENARIOS
TARGET_NAMES = ['pressure', 'demand', 'head']


def get_shared_base_mask(base_edge_index):
    """
    ONE fixed mask over the 17 base nodes, reused for EVERY scenario.

    DEVIATION FROM P2's OWN EVAL, on purpose: dataset.py's fixed_masks are
    seeded per-scenario (hash(scenario_id)), so each scenario hides a
    DIFFERENT set of nodes. We checked this empirically -- e.g. leak_1 hides
    {J1,J2,J3,J7,J8,J10,J11,J14,J15} while normal hides {J3,J6,J8,J9,J11,
    J13,J15,R1,T1}. Only 4 of leak_1's 9 hidden nodes overlap with normal's
    hidden set, so there'd be no "normal" baseline residual to calibrate
    5 of those 9 nodes against at all.

    Anomaly detection needs to compare the SAME physical node's residual in
    a leak scenario against that SAME node's residual distribution in the
    normal scenario. That requires one shared mask across all scenarios, so
    we build it once here instead of reusing dataset.py's per-scenario logic.
    """
    random.seed(42)
    return generate_dominating_mask(17, base_edge_index, target_frac=0.3)


def build_scenario_mask(base_mask, num_nodes):
    """Extend the shared 17-node base mask to a scenario's full node count.
    The extra leak-split node (index 17), when present, is always hidden."""
    mask = base_mask.clone()
    if num_nodes == 18:
        mask = torch.cat([mask, torch.tensor([False])])
    return mask


def run_inference():
    # 1. Build normalization stats exactly as train.py does: fit on train split only
    train_data_for_norm = []
    for sid in TRAIN_SCENARIOS:
        train_data_for_norm.extend(load_scenario(DATA_ROOT, sid, 'train'))
    feat_mean, feat_std = compute_normalization_stats(train_data_for_norm)

    # 2. Load model
    model = Net(in_dim=10, hid=64, out_dim=3)
    model.load_state_dict(torch.load(MODEL_PATH, map_location='cpu'))
    model.eval()

    node_id_map = nu.base_node_index_to_id()

    # build the shared base mask once, from normal's topology (base nodes
    # 0-16 have identical topology in every scenario -- verified earlier)
    normal_data = load_scenario(DATA_ROOT, 'normal', 'train')
    base_mask = get_shared_base_mask(normal_data[0].edge_index)
    print(f'Shared base mask (observed=True): '
          f'{[node_id_map[i] for i in range(17) if base_mask[i]]}')

    rows = []
    for sid in ALL_SCENARIOS:
        split = 'train' if sid in TRAIN_SCENARIOS else 'test'
        data_list = load_scenario(DATA_ROOT, sid, split)
        num_nodes = data_list[0].x_static.size(0)
        mask = build_scenario_mask(base_mask, num_nodes)
        obs_flag_col = mask.float().unsqueeze(-1)

        for data in data_list:
            normalize_features(data, feat_mean, feat_std)  # in-place, matches train.py
            dyn_obs = data.dyn_full.clone()
            dyn_obs[~mask] = 0.0
            x = torch.cat([data.x_static, dyn_obs, obs_flag_col], dim=1)

            with torch.no_grad():
                pred = model(x, data.edge_index)

            # IMPORTANT: P2's train.py never normalizes data.y (only x_static/
            # dyn_full get normalized). The model is therefore trained to output
            # raw physical units directly -- pred and data.y are ALREADY
            # comparable with no de-normalization needed. (Verified by reading
            # train.py: loss is `pred[hidden] - batch.y[hidden]` where batch.y
            # is untouched by normalize_features.)
            pred_phys = pred
            target_phys = data.y

            for node_idx in range(num_nodes):
                node_name = node_id_map.get(node_idx, f'LEAK_NODE_{sid}')
                row = {
                    'scenario_id': sid,
                    'timestep': data.timestep,
                    'node_idx': node_idx,
                    'node_id': node_name,
                    'observed': bool(mask[node_idx]),
                }
                for k, name in enumerate(TARGET_NAMES):
                    p = pred_phys[node_idx, k].item()
                    t = target_phys[node_idx, k].item()
                    row[f'pred_{name}'] = p
                    row[f'true_{name}'] = t
                    row[f'residual_{name}'] = p - t  # signed residual
                rows.append(row)

    df = pd.DataFrame(rows)
    out_path = os.path.join(ARTIFACT_DIR, 'predictions_residuals.parquet')
    df.to_parquet(out_path, index=False)
    print(f'Saved {len(df)} rows to {out_path}')
    return df


if __name__ == '__main__':
    run_inference()
