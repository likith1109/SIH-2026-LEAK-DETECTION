"""
Maps the integer node/edge indices used in P1's parquet files back to
real network IDs (J1, P5, R1, T1...) from simulation/data/network.json.

Why this exists: graph_structure_<scenario>.parquet only has integer
indices. For valve isolation output to be usable by P4 (alerts) or a
human engineer, we need real pipe/junction names, not "node 7" / "edge 12".

Node index order was verified empirically (see anomaly/NOTES.md) against
simulation/data/train/graph_structure_normal.parquet:
    indices 0-14  -> J1..J15  (junctions, in order)
    index   15    -> R1       (reservoir)
    index   16    -> T1       (tank)
    index   17    -> leak-split node (only present in leak_* scenarios,
                     name given in scenario_metadata.csv as leak_node_name)
"""
import json
import os

_DATA_DIR = os.path.join(os.path.dirname(__file__), '..', 'simulation', 'data')


def load_network_json():
    with open(os.path.join(_DATA_DIR, 'network.json')) as f:
        return json.load(f)


def base_node_index_to_id():
    """Index -> real node id, for the 17 base nodes shared by every scenario."""
    mapping = {}
    for i in range(15):
        mapping[i] = f'J{i + 1}'
    mapping[15] = 'R1'
    mapping[16] = 'T1'
    return mapping


def source_node_indices():
    """Indices that act as water sources (reservoir + tank)."""
    return {15: 'R1', 16: 'T1'}


def build_edge_id_map(edge_index_src, edge_index_dst, node_idx_to_id):
    """
    Map each edge (by position in edge_index arrays) to its real pipe id
    (P1..P23) by matching (start_name, end_name) against network.json links.
    Falls back to 'UNKNOWN_EDGE_i' if no match is found (should not happen
    for base-node edges; leak-node edges are handled separately since the
    leak node has no fixed id shared across scenarios).
    """
    net = load_network_json()
    link_by_pair = {}
    for link in net['links']:
        link_by_pair[(link['start'], link['end'])] = link['id']
        link_by_pair[(link['end'], link['start'])] = link['id']  # undirected match

    edge_id_map = {}
    for i, (s, d) in enumerate(zip(edge_index_src, edge_index_dst)):
        s_name = node_idx_to_id.get(int(s))
        d_name = node_idx_to_id.get(int(d))
        if s_name is not None and d_name is not None and (s_name, d_name) in link_by_pair:
            edge_id_map[i] = link_by_pair[(s_name, d_name)]
        else:
            # one endpoint is the leak-split node (index 17) -> not a fixed real id
            edge_id_map[i] = f'EDGE_{i}(involves_leak_node)'
    return edge_id_map
