#!/usr/bin/env python3
"""
Export WNTR simulation results to Parquet/CSV per data contract.
"""
import os
import pandas as pd
import numpy as np
from simulate import run_all_scenarios, LEAK_SCENARIOS

TRAIN_SCENARIOS = ['normal', 'leak_1', 'leak_2', 'leak_3']
TEST_SCENARIOS = ['leak_4']


def build_graph_structure(wn):
    node_names = wn.node_name_list
    link_names = wn.link_name_list
    node_to_idx = {name: i for i, name in enumerate(node_names)}
    link_to_idx = {name: i for i, name in enumerate(link_names)}
    n_nodes = len(node_names)
    n_links = len(link_names)

    edge_index = []
    edge_attr = []
    for link_name in link_names:
        link = wn.get_link(link_name)
        u = node_to_idx[link.start_node_name]
        v = node_to_idx[link.end_node_name]
        edge_index.append([u, v])
        diam = getattr(link, 'diameter', 0.0)
        length = getattr(link, 'length', 0.0)
        rough = getattr(link, 'roughness', 0.0)
        is_valve = 1 if link.__class__.__name__ in ['Valve','PRV','PSV','PBV','FCV','TCV','GPV'] else 0
        edge_attr.append([diam, length, rough, is_valve])

    edge_index = np.array(edge_index, dtype=np.int32).T
    edge_attr = np.array(edge_attr, dtype=np.float32)

    node_coords = np.zeros((n_nodes, 2), dtype=np.float32)
    node_type = np.zeros(n_nodes, dtype=np.int8)
    elevation = np.zeros(n_nodes, dtype=np.float32)
    for name, idx in node_to_idx.items():
        node = wn.get_node(name)
        if node.coordinates:
            node_coords[idx] = node.coordinates
        # Node type
        if name in wn.junction_name_list:
            node_type[idx] = 0
        elif name in wn.tank_name_list:
            node_type[idx] = 1
        elif name in wn.reservoir_name_list:
            node_type[idx] = 2
        # Elevation: junctions/tanks have elevation, reservoirs use head as elevation proxy
        elev = getattr(node, 'elevation', None)
        if elev is None:
            elev = getattr(node, 'base_head', 0.0)
        elevation[idx] = elev

    return {
        'edge_index': edge_index,
        'edge_attr': edge_attr,
        'node_coords': node_coords,
        'node_type': node_type,
        'elevation': elevation,
        'node_names': node_names,
        'link_names': link_names,
        'node_to_idx': node_to_idx,
        'link_to_idx': link_to_idx
    }


def build_node_timeseries(results, graph, scenario_id, leak_info):
    pressure_df = results.node['pressure']
    demand_df = results.node['demand']
    head_df = results.node['head']
    quality_df = results.node.get('quality', pd.DataFrame(0.0, index=pressure_df.index, columns=pressure_df.columns))
    leak_demand_df = results.node.get('leak_demand', pd.DataFrame(0.0, index=pressure_df.index, columns=pressure_df.columns))

    timesteps = pressure_df.index.values
    node_names = graph['node_names']
    node_to_idx = graph['node_to_idx']
    n_nodes = len(node_names)

    is_leak_node = np.zeros((len(timesteps), n_nodes), dtype=bool)
    for leak in leak_info:
        if leak['leak_node'] in node_to_idx:
            idx = node_to_idx[leak['leak_node']]
            start_t = leak['start'] // 300
            end_t = leak['end'] // 300
            is_leak_node[start_t:end_t+1, idx] = True

    rows = []
    for t_idx, t in enumerate(timesteps):
        for name in node_names:
            idx = node_to_idx[name]
            rows.append({
                'scenario_id': scenario_id,
                'timestep': int(t),
                'node_idx': idx,
                'pressure': max(0.0, float(pressure_df.iloc[t_idx, idx])),
                'demand': max(0.0, float(demand_df.iloc[t_idx, idx])),
                'head': float(head_df.iloc[t_idx, idx]),
                'quality': float(quality_df.iloc[t_idx, idx]),
                'leak_demand': max(0.0, float(leak_demand_df.iloc[t_idx, idx])),
                'is_leak_node': bool(is_leak_node[t_idx, idx])
            })
    return pd.DataFrame(rows)


def build_link_timeseries(results, graph, scenario_id, leak_info):
    flowrate_df = results.link['flowrate']
    velocity_df = results.link['velocity']
    headloss_df = results.link.get('headloss', pd.DataFrame(0.0, index=flowrate_df.index, columns=flowrate_df.columns))
    status_df = results.link['status']

    timesteps = flowrate_df.index.values
    link_names = graph['link_names']
    link_to_idx = graph['link_to_idx']
    n_links = len(link_names)

    is_leak_pipe = np.zeros(n_links, dtype=bool)
    for leak in leak_info:
        for i, name in enumerate(link_names):
            if name.startswith(leak['pipe'] + '_'):
                is_leak_pipe[i] = True

    rows = []
    for t_idx, t in enumerate(timesteps):
        for name in link_names:
            idx = link_to_idx[name]
            rows.append({
                'scenario_id': scenario_id,
                'timestep': int(t),
                'link_idx': idx,
                'flowrate': float(flowrate_df.iloc[t_idx, idx]),
                'velocity': float(velocity_df.iloc[t_idx, idx]),
                'headloss': float(headloss_df.iloc[t_idx, idx]),
                'status': int(status_df.iloc[t_idx, idx]),
                'is_leak_pipe': bool(is_leak_pipe[idx])
            })
    return pd.DataFrame(rows)


def build_scenario_metadata(scenario_id, config, leak_info, split):
    rows = []
    for leak in leak_info:
        rows.append({
            'scenario_id': scenario_id,
            'leak_pipe_name': leak['pipe'],
            'leak_node_name': leak['leak_node'],
            'leak_area_m2': leak['area'],
            'leak_start_s': leak['start'],
            'leak_end_s': leak['end'],
            'split': split
        })
    if not leak_info:
        rows.append({
            'scenario_id': scenario_id,
            'leak_pipe_name': '',
            'leak_node_name': '',
            'leak_area_m2': 0.0,
            'leak_start_s': 0,
            'leak_end_s': 0,
            'split': split
        })
    return pd.DataFrame(rows)


def export_scenario_data(scenario_id, data, graph, output_dir):
    os.makedirs(output_dir, exist_ok=True)
    leak_info = data['leak_info']
    results = data['results']

    node_df = build_node_timeseries(results, graph, scenario_id, leak_info)
    node_path = os.path.join(output_dir, f'node_timeseries_{scenario_id}.parquet')
    node_df.to_parquet(node_path, index=False)

    link_df = build_link_timeseries(results, graph, scenario_id, leak_info)
    link_path = os.path.join(output_dir, f'link_timeseries_{scenario_id}.parquet')
    link_df.to_parquet(link_path, index=False)

    print(f"  Exported {scenario_id}: {len(node_df)} node rows, {len(link_df)} link rows")


def export_all():
    print("Running all scenarios...")
    all_results = run_all_scenarios()

    for split_name, scenarios in [('train', TRAIN_SCENARIOS), ('test', TEST_SCENARIOS)]:
        split_dir = f'data/{split_name}'
        os.makedirs(split_dir, exist_ok=True)

        all_meta = []
        for sid in scenarios:
            data = all_results[sid]
            split = 'train' if sid in TRAIN_SCENARIOS else 'test'
            meta = build_scenario_metadata(sid, data['config'], data['leak_info'], split)
            all_meta.append(meta)

            sim = data['network']
            graph = build_graph_structure(sim)

            graph_df = pd.DataFrame([{
                'edge_index_src': graph['edge_index'][0].tolist(),
                'edge_index_dst': graph['edge_index'][1].tolist(),
                'edge_attr_diameter': graph['edge_attr'][:,0].tolist(),
                'edge_attr_length': graph['edge_attr'][:,1].tolist(),
                'edge_attr_roughness': graph['edge_attr'][:,2].tolist(),
                'edge_attr_is_valve': graph['edge_attr'][:,3].tolist(),
                'node_coords_x': graph['node_coords'][:,0].tolist(),
                'node_coords_y': graph['node_coords'][:,1].tolist(),
                'node_type': graph['node_type'].tolist(),
                'elevation': graph['elevation'].tolist()
            }])
            graph_df.to_parquet(os.path.join(split_dir, f'graph_structure_{sid}.parquet'), index=False)

            export_scenario_data(sid, data, graph, split_dir)

        meta_df = pd.concat(all_meta, ignore_index=True)
        meta_df.to_csv(os.path.join(split_dir, 'scenario_metadata.csv'), index=False)
        print(f"  Exported {split_name} metadata: {len(meta_df)} rows")

    print("\nExport complete!")
    print(f"Train dir: data/train/")
    print(f"Test dir: data/test/")


if __name__ == "__main__":
    export_all()