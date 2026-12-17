import os
import pandas as pd
import torch
import random
from torch_geometric.data import Data

def _load_graph_structure(path):
    df = pd.read_parquet(path)
    row = df.iloc[0]
    src = torch.tensor(row['edge_index_src'], dtype=torch.long)
    dst = torch.tensor(row['edge_index_dst'], dtype=torch.long)
    edge_index = torch.stack([src, dst], dim=0)

    edge_attr = torch.stack([
        torch.tensor(row['edge_attr_diameter'], dtype=torch.float),
        torch.tensor(row['edge_attr_length'], dtype=torch.float),
        torch.tensor(row['edge_attr_roughness'], dtype=torch.float),
        torch.tensor(row['edge_attr_is_valve'], dtype=torch.float),
    ], dim=1)

    x = torch.tensor(row['node_coords_x'], dtype=torch.float)
    y = torch.tensor(row['node_coords_y'], dtype=torch.float)
    elev = torch.tensor(row['elevation'], dtype=torch.float)
    node_type = torch.tensor(row['node_type'], dtype=torch.long)
    node_type_oh = torch.nn.functional.one_hot(node_type, num_classes=3).float()

    x_static = torch.stack([x, y, elev], dim=1)
    x_static = torch.cat([x_static, node_type_oh], dim=1)  # [N,6]
    return edge_index, edge_attr, x_static


def generate_dominating_mask(num_nodes, edge_index, target_frac=0.3):
    """Return a boolean mask of length num_nodes with ~target_frac observed,
    guaranteeing every node has at least one observed neighbor (including itself)."""
    target = max(1, int(target_frac * num_nodes))
    # start with random set of size target
    observed = torch.zeros(num_nodes, dtype=torch.bool)
    idx = torch.randperm(num_nodes)[:target]
    observed[idx] = True

    # adjacency list
    adj = [[] for _ in range(num_nodes)]
    src = edge_index[0].tolist()
    dst = edge_index[1].tolist()
    for u, v in zip(src, dst):
        adj[u].append(v)
        adj[v].append(u)

    # ensure domination
    def has_observed_neighbor(i):
        if observed[i]:
            return True
        for nb in adj[i]:
            if observed[nb]:
                return True
        return False

    # iterate until all nodes dominated
    while True:
        undominated = [i for i in range(num_nodes) if not has_observed_neighbor(i)]
        if not undominated:
            break
        # pick a random undominated node and observe one of its neighbors (or itself)
        i = random.choice(undominated)
        candidates = adj[i] + [i]
        obs_node = random.choice(candidates)
        observed[obs_node] = True

    return observed

def _load_node_timeseries(path, num_nodes):
    df = pd.read_parquet(path)
    # sort by timestep then node_idx
    df = df.sort_values(['timestep', 'node_idx'])
    timesteps = df['timestep'].unique()
    T = len(timesteps)
    # assume node_idx 0..N-1 order matches static order
    pressure = df['pressure'].values.reshape(T, num_nodes)
    demand = df['demand'].values.reshape(T, num_nodes)
    head = df['head'].values.reshape(T, num_nodes)
    dyn = torch.stack([
        torch.tensor(pressure, dtype=torch.float),
        torch.tensor(demand, dtype=torch.float),
        torch.tensor(head, dtype=torch.float),
    ], dim=2)  # [T, N, 3]
    return dyn, timesteps

def load_scenario(data_root, scenario_id, split):
    """Return list of Data objects for all timesteps of a scenario."""
    split_dir = os.path.join(data_root, split)
    graph_path = os.path.join(split_dir, f'graph_structure_{scenario_id}.parquet')
    node_path = os.path.join(split_dir, f'node_timeseries_{scenario_id}.parquet')

    edge_index, edge_attr, x_static = _load_graph_structure(graph_path)
    dyn, timesteps = _load_node_timeseries(node_path, x_static.size(0))
    T = dyn.size(0)

    data_list = []
    for t in range(T):
        y = dyn[t]                     # [N,3] ground truth
        dyn_full = dyn[t]              # same as y
        data = Data(
            x_static=x_static,         # [N,6]
            y=y,                       # [N,3]
            dyn_full=dyn_full,         # [N,3]
            edge_index=edge_index,
            edge_attr=edge_attr,
            scenario_id=scenario_id,
            timestep=int(timesteps[t]),
            num_nodes=x_static.size(0),
        )
        data_list.append(data)
    return data_list

class WaterDataset(torch.utils.data.Dataset):
    def __init__(self, data_root, split, train=True):
        self.data_root = data_root
        self.split = split
        self.train = train
        self.scenarios = {
            'train': ['normal', 'leak_1', 'leak_2', 'leak_3'],
            'test': ['leak_4']
        }[split]

        self.all_data = []
        self.fixed_masks = {}  # scenario_id -> node mask (bool) for test

        for sid in self.scenarios:
            data_list = load_scenario(data_root, sid, split)
            self.all_data.extend(data_list)

            if not train:
                # generate fixed dominating mask per scenario (same for all timesteps)
                N = data_list[0].x_static.size(0)
                edge_index = data_list[0].edge_index
                # use deterministic seed per scenario
                random.seed(hash(sid) & 0xffffffff)
                mask = generate_dominating_mask(N, edge_index, target_frac=0.3)
                self.fixed_masks[sid] = mask

    def __len__(self):
        return len(self.all_data)

    def __getitem__(self, idx):
        data = self.all_data[idx]
        # attach fixed mask if test
        if not self.train:
            data.mask_fixed = self.fixed_masks[data.scenario_id]
        return data