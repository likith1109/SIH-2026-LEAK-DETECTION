#!/usr/bin/env python3
"""
Run hydraulic simulations using WNTR EpanetSimulator for normal + 4 leak scenarios.
"""
import wntr
import copy
import math

LEAK_SCENARIOS = {
    'normal': {
        'description': 'Baseline normal operation, no leaks',
        'leaks': []
    },
    'leak_1': {
        'description': 'Small leak on mid-network pipe P5',
        'leaks': [{
            'pipe': 'P5',
            'leak_node': 'P5_leak_node',
            'area': 0.003,
            'start': 6 * 3600,
            'end': 18 * 3600,
        }]
    },
    'leak_2': {
        'description': 'Medium leak near tank on pipe P12',
        'leaks': [{
            'pipe': 'P12',
            'leak_node': 'P12_leak_node',
            'area': 0.006,
            'start': 4 * 3600,
            'end': 20 * 3600,
        }]
    },
    'leak_3': {
        'description': 'Large leak near reservoir on pipe P2',
        'leaks': [{
            'pipe': 'P2',
            'leak_node': 'P2_leak_node',
            'area': 0.009,
            'start': 2 * 3600,
            'end': 22 * 3600,
        }]
    },
    'leak_4': {
        'description': 'Small leak at dead-end on pipe P18',
        'leaks': [{
            'pipe': 'P18',
            'leak_node': 'P18_leak_node',
            'area': 0.003,
            'start': 8 * 3600,
            'end': 16 * 3600,
        }]
    }
}


import math

def inject_leaks(wn, leaks):
    leak_info = []
    for leak in leaks:
        pipe_name = leak['pipe']
        leak_node_name = leak['leak_node']
        area = leak['area']
        start_time = leak['start']
        end_time = leak['end']

        wn = wntr.morph.split_pipe(wn, pipe_name, f'{pipe_name}_B', leak_node_name)
        leak_node = wn.get_node(leak_node_name)
        leak_node.add_leak(wn, area=area, start_time=start_time, end_time=end_time)
        # Manually set emitter coefficient (EPANET expects flow at 1 psi ~ sqrt(m))
        # emitter = Cd * A * sqrt(2*g)  (m^3/s per sqrt(m))
        cd = 0.75
        emitter = cd * area * math.sqrt(2.0 * 9.81)
        leak_node.emitter_coefficient = emitter

        leak_info.append({
            'pipe': pipe_name,
            'leak_node': leak_node_name,
            'area': area,
            'start': start_time,
            'end': end_time,
        })
    return wn, leak_info


def run_scenario(scenario_id, scenario_config, base_wn):
    print(f"\nRunning scenario: {scenario_id} - {scenario_config['description']}")
    wn = copy.deepcopy(base_wn)
    leak_info = []
    if scenario_config['leaks']:
        wn, leak_info = inject_leaks(wn, scenario_config['leaks'])

    sim = wntr.sim.EpanetSimulator(wn)
    results = sim.run_sim()
    print(f"  Simulation complete. Timesteps: {len(results.node['pressure'])}")
    return results, wn, leak_info


def run_all_scenarios():
    base_wn = wntr.network.WaterNetworkModel('data/network.inp')
    all_results = {}
    for sid, config in LEAK_SCENARIOS.items():
        results, wn, leak_info = run_scenario(sid, config, base_wn)
        all_results[sid] = {
            'results': results,
            'network': wn,
            'leak_info': leak_info,
            'config': config
        }
    return all_results


if __name__ == "__main__":
    all_results = run_all_scenarios()
    print("\nAll scenarios completed!")
    for sid, data in all_results.items():
        print(f"  {sid}: {len(data['leak_info'])} leak(s)")