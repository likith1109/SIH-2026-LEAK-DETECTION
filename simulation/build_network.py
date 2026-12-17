#!/usr/bin/env python3
"""
Build synthetic rural water network using WNTR and save as EPANET INP.
"""
import wntr
import os


def create_diurnal_pattern(wn):
    """Create a single diurnal demand pattern for all junctions"""
    multipliers = [
        0.6, 0.5, 0.45, 0.4, 0.4, 0.5,
        0.7, 1.0, 1.2, 1.1, 1.0, 0.9,
        0.85, 0.8, 0.85, 0.9, 1.0, 1.15,
        1.2, 1.1, 0.9, 0.75, 0.65, 0.6
    ]
    wn.add_pattern('diurnal', multipliers)


def build_network():
    wn = wntr.network.WaterNetworkModel()
    wn.options.time.duration = 24 * 3600
    wn.options.time.hydraulic_timestep = 300
    wn.options.time.report_timestep = 300
    wn.options.hydraulic.demand_model = 'PDD'

    create_diurnal_pattern(wn)

    # Reservoir
    wn.add_reservoir('R1', base_head=220.0, head_pattern='diurnal', coordinates=(0, 0))
    # Tank
    wn.add_tank('T1', elevation=85.0, init_level=5.0, min_level=0.0, max_level=10.0,
                diameter=8.0, coordinates=(500, 500))

    # Junctions
    junctions = [
        ('J1',  0.0025, 60.0,  (200, 100)),
        ('J2',  0.002, 62.0,  (400, 100)),
        ('J3',  0.003, 65.0,  (600, 100)),
        ('J4',  0.0025, 68.0,  (800, 100)),
        ('J5',  0.002, 70.0,  (1000, 100)),
        ('J6',  0.00375, 63.0,  (200, 300)),
        ('J7',  0.003, 65.0,  (400, 300)),
        ('J8',  0.0025, 67.0,  (600, 300)),
        ('J9',  0.002, 69.0,  (800, 300)),
        ('J10', 0.0025, 72.0,  (300, 500)),
        ('J11', 0.003, 70.0,  (700, 500)),
        ('J12', 0.002, 75.0,  (900, 500)),
        ('J13', 0.0025, 68.0,  (400, 700)),
        ('J14', 0.003, 72.0,  (600, 700)),
        ('J15', 0.002, 78.0,  (800, 700)),
    ]
    for name, demand, elev, coords in junctions:
        wn.add_junction(name, base_demand=demand, demand_pattern='diurnal',
                       elevation=elev, coordinates=coords)

    # Pipes
    pipes = [
        ('P1', 'R1', 'J1', 300, 0.35, 110),
        ('P2', 'J1', 'J2', 200, 0.30, 110),
        ('P3', 'J2', 'J3', 200, 0.30, 110),
        ('P4', 'J3', 'J4', 200, 0.25, 120),
        ('P5', 'J4', 'J5', 200, 0.25, 120),
        ('P6', 'J1', 'J6', 250, 0.25, 120),
        ('P7', 'J2', 'J7', 250, 0.25, 120),
        ('P8', 'J3', 'J8', 250, 0.25, 120),
        ('P9', 'J4', 'J9', 250, 0.25, 120),
        ('P10', 'J2', 'T1', 400, 0.30, 110),
        ('P11', 'J6', 'J7', 200, 0.25, 120),
        ('P12', 'J7', 'J8', 200, 0.25, 120),
        ('P13', 'J8', 'J9', 200, 0.25, 120),
        ('P14', 'J7', 'J10', 250, 0.25, 120),
        ('P15', 'J10', 'J11', 400, 0.25, 120),
        ('P16', 'J11', 'J8', 250, 0.25, 120),
        ('P17', 'J11', 'J12', 250, 0.25, 120),
        ('P18', 'J12', 'J9', 250, 0.25, 120),
        ('P19', 'J10', 'J13', 250, 0.25, 120),
        ('P20', 'J11', 'J14', 250, 0.25, 120),
        ('P21', 'J12', 'J15', 250, 0.25, 120),
        ('P22', 'J13', 'J14', 200, 0.25, 120),
        ('P23', 'J14', 'J15', 200, 0.25, 120),
    ]
    for name, start, end, length, diam, rough in pipes:
        wn.add_pipe(name, start, end, length=length, diameter=diam,
                   roughness=rough, minor_loss=0.0, initial_status='OPEN')
    return wn


def save_inp(wn, path='data/network.inp'):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    inp = wntr.epanet.io.InpFile()
    inp.write(path, wn)
    print(f"Network saved to {path}")
    print(f"Nodes: {wn.num_nodes}, Links: {wn.num_links}")


if __name__ == "__main__":
    wn = build_network()
    save_inp(wn)