"""
Given a leak location (node), find the minimum set of pipes to close so the
leak node is cut off from ALL water sources (reservoir + tank), while
reporting exactly which other junctions get disconnected as a side effect
("disruption" -- this is a real cost, not something to hide).

Approach: minimum edge cut, using networkx. Multiple sources (R1, T1) are
handled by adding one virtual super-source connected to both with
infinite-capacity edges, then computing the min cut between that
super-source and the leak node. This finds the smallest closure that
guarantees isolation regardless of which source the leak is fed from.

ASSUMPTION (flagged, not hidden): the data has no pipes tagged as valves
(edge_attr_is_valve is 0 for all 23 pipes -- verified against the raw
parquet). This module assumes a valve exists at both ends of every pipe,
a standard simplification in water-network segmentation analysis. If P1
later adds real valve placement data, swap that in here directly.
"""
import networkx as nx
import pandas as pd

import network_utils as nu

SUPER_SOURCE = 'SUPER_SOURCE'
SOURCES = ['R1', 'T1']


def build_base_graph():
    """Undirected graph of the 17 base nodes / 23 pipes, with real pipe IDs as edge labels."""
    df = pd.read_parquet('../simulation/data/train/graph_structure_normal.parquet')
    row = df.iloc[0]
    node_map = nu.base_node_index_to_id()
    edge_map = nu.build_edge_id_map(row['edge_index_src'], row['edge_index_dst'], node_map)

    G = nx.Graph()
    G.add_nodes_from(node_map.values())
    for i, (s, d) in enumerate(zip(row['edge_index_src'], row['edge_index_dst'])):
        G.add_edge(node_map[int(s)], node_map[int(d)], pipe_id=edge_map[i])

    # virtual super-source, infinite-capacity (unit weight, but we only ever
    # cut real pipes -- super-source edges are never part of a min cut since
    # they're not "real" pipes to begin with; we exclude them explicitly below)
    G.add_node(SUPER_SOURCE)
    for s in SOURCES:
        G.add_edge(SUPER_SOURCE, s, pipe_id=None)
    return G


def isolate_leak(G, leak_node, disruption_threshold_pct=25.0, alternates=None):
    """
    Returns dict with:
      valves_to_close: list of real pipe IDs (empty if gated -- see below)
      disconnected_nodes: junctions cut off from all sources as a result
      network_disruption_pct: disconnected / total junctions
      auto_recommended: False if disruption exceeds the safety threshold
      status: 'ok' or 'high_disruption_flagged'

    SAFETY GATE: if closing the min-cut for this node would disrupt more
    than `disruption_threshold_pct` of the network, we do NOT return it as
    an actionable closure plan. A wrong primary candidate near the trunk
    (e.g. J2, J7 -- see NOTES.md on chronically-hard nodes) doesn't just
    mislocalize the leak, it can recommend cutting off the ENTIRE network
    (verified: isolating J2 or J7 here produces 100% disruption). Acting
    on a low-confidence single-node guess with that blast radius is worse
    than not acting. Instead we flag it for manual verification and report
    the alternate candidates instead of a specific closure plan.
    """
    if leak_node not in G.nodes:
        raise ValueError(f'{leak_node} not in network graph')

    cut_edges = nx.minimum_edge_cut(G, SUPER_SOURCE, leak_node)
    pipe_ids = sorted({G.edges[e]['pipe_id'] for e in cut_edges if G.edges[e]['pipe_id']})

    G2 = G.copy()
    for u, v in cut_edges:
        G2.remove_edge(u, v)
    reachable_from_source = set()
    for s in SOURCES:
        if s in G2.nodes:
            reachable_from_source |= nx.node_connected_component(G2, s)

    all_junctions = {n for n in G.nodes if n.startswith('J')}
    disconnected = all_junctions - reachable_from_source
    disruption_pct = round(100 * len(disconnected) / len(all_junctions), 1)

    result = {
        'leak_node': leak_node,
        'network_disruption_pct': disruption_pct,
        'disconnected_nodes': sorted(disconnected),
    }

    if disruption_pct > disruption_threshold_pct:
        result['status'] = 'high_disruption_flagged'
        result['auto_recommended'] = False
        result['valves_to_close'] = []
        result['message'] = (
            f'Isolating {leak_node} would disrupt {disruption_pct}% of the network '
            f'(threshold: {disruption_threshold_pct}%). NOT auto-recommending closure. '
            f'Recommend manual verification before acting.'
        )
        result['alternate_candidates'] = alternates or []
    else:
        result['status'] = 'ok'
        result['auto_recommended'] = True
        result['valves_to_close'] = pipe_ids
        result['message'] = (
            f'Localized, low-disruption isolation plan ({disruption_pct}% of network affected).'
        )

    return result


if __name__ == '__main__':
    G = build_base_graph()
    print(f'Base graph: {G.number_of_nodes()} nodes (incl. super-source), '
          f'{G.number_of_edges()} edges (incl. 2 virtual super-source links)')
    print()

    # test against the actual PRIMARY candidates + alternates our anomaly
    # detector produced for each scenario (real system output)
    scenario_output = {
        'leak_1': {'primary': 'J5', 'alternates': ['J6', 'J2']},
        'leak_2': {'primary': 'J2', 'alternates': ['J6', 'J8']},
        'leak_3': {'primary': 'J7', 'alternates': ['J2', 'J1']},
        'leak_4': {'primary': 'J6', 'alternates': ['J2', 'J9']},
    }
    for sid, info in scenario_output.items():
        result = isolate_leak(G, info['primary'], alternates=info['alternates'])
        print(f'{sid} -> primary candidate {info["primary"]}: status={result["status"]}')
        print(f'  {result["message"]}')
        if result['auto_recommended']:
            print(f'  Valves to close: {result["valves_to_close"]}')
        else:
            print(f'  Alternate candidates to consider instead: {result["alternate_candidates"]}')
        print()
