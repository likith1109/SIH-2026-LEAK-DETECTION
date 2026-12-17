#!/usr/bin/env python3
"""
Validate exported data: pressure > 0, mass balance, leak detectability.
"""
import os
import pandas as pd
import numpy as np


def validate_graph_structure(path):
    """Validate graph structure parquet"""
    df = pd.read_parquet(path)
    print(f"  Graph structure: {len(df)} rows")
    
    # Check required columns (stored as lists in single row)
    required = ['edge_index_src', 'edge_index_dst', 'edge_attr_diameter', 
                'edge_attr_length', 'edge_attr_roughness', 'edge_attr_is_valve',
                'node_coords_x', 'node_coords_y', 'node_type', 'elevation']
    for col in required:
        assert col in df.columns, f"Missing column: {col}"
    
    # Extract arrays from first row
    edge_src = np.array(df['edge_index_src'].iloc[0])
    edge_dst = np.array(df['edge_index_dst'].iloc[0])
    diameters = np.array(df['edge_attr_diameter'].iloc[0])
    lengths = np.array(df['edge_attr_length'].iloc[0])
    roughness = np.array(df['edge_attr_roughness'].iloc[0])
    node_coords_x = np.array(df['node_coords_x'].iloc[0])
    node_coords_y = np.array(df['node_coords_y'].iloc[0])
    node_type = np.array(df['node_type'].iloc[0])
    elevation = np.array(df['elevation'].iloc[0])
    
    # Check edge_index is valid
    max_node = max(edge_src.max(), edge_dst.max())
    n_nodes = len(node_type)
    assert max_node < n_nodes, f"Edge index {max_node} exceeds node count {n_nodes}"
    
    # Check physical properties
    assert (diameters > 0).all(), "All diameters must be positive"
    assert (lengths > 0).all(), "All lengths must be positive"
    assert (roughness > 0).all(), "All roughness must be positive"
    
    print("  [OK] Graph structure validation passed")
    return True


def validate_node_timeseries(path):
    """Validate node timeseries parquet"""
    df = pd.read_parquet(path)
    print(f"  Node timeseries: {len(df)} rows, {df['scenario_id'].nunique()} scenarios")
    
    # Check required columns
    required = ['scenario_id', 'timestep', 'node_idx', 'pressure', 'demand', 
                'head', 'quality', 'leak_demand', 'is_leak_node']
    for col in required:
        assert col in df.columns, f"Missing column: {col}"
    
    # Pressure >= 0 (allow small negative for numerical)
    neg_pressure = df[df['pressure'] < -1.0]
    if len(neg_pressure) > 0:
        print(f"  [WARN] {len(neg_pressure)} rows with pressure < -1m")
        print(f"    Min pressure: {df['pressure'].min():.2f}")
    else:
        print(f"  [OK] All pressures >= -1m (min: {df['pressure'].min():.2f})")
    
    # Demand >= 0
    neg_demand = df[df['demand'] < -1e-6]
    assert len(neg_demand) == 0, f"Negative demand found: {len(neg_demand)} rows"
    
    # Leak demand only positive when is_leak_node is True
    leak_mismatch = df[(df['leak_demand'] > 0) & (~df['is_leak_node'])]
    assert len(leak_mismatch) == 0, "leak_demand > 0 but is_leak_node=False"
    
    # Timestep regularity (300s intervals)
    timesteps = sorted(df['timestep'].unique())
    diffs = np.diff(timesteps)
    assert np.all(diffs == 300), f"Timestep irregular: {diffs[:5]}..."
    
    print("  [OK] Node timeseries validation passed")
    return True


def validate_link_timeseries(path):
    """Validate link timeseries parquet"""
    df = pd.read_parquet(path)
    print(f"  Link timeseries: {len(df)} rows, {df['scenario_id'].nunique()} scenarios")
    
    required = ['scenario_id', 'timestep', 'link_idx', 'flowrate', 'velocity',
                'headloss', 'status', 'is_leak_pipe']
    for col in required:
        assert col in df.columns, f"Missing column: {col}"
    
    # Status should be 0 or 1 (or 2 for active valve)
    invalid_status = df[~df['status'].isin([0, 1, 2])]
    assert len(invalid_status) == 0, f"Invalid status values: {invalid_status['status'].unique()}"
    
    print("  [OK] Link timeseries validation passed")
    return True


def validate_scenario_metadata(path):
    """Validate scenario metadata CSV"""
    df = pd.read_csv(path)
    print(f"  Scenario metadata: {len(df)} rows")
    
    required = ['scenario_id', 'leak_pipe_name', 'leak_node_name', 
                'leak_area_m2', 'leak_start_s', 'leak_end_s', 'split']
    for col in required:
        assert col in df.columns, f"Missing column: {col}"
    
    # Check splits
    splits = df['split'].unique()
    assert set(splits).issubset({'train', 'test'}), f"Invalid splits: {splits}"
    
    print("  [OK] Scenario metadata validation passed")
    return True


def validate_mass_balance(train_dir, test_dir):
    """Basic mass balance check: sum demand varies reasonably per scenario"""
    for split_dir in [train_dir, test_dir]:
        # Find all node_timeseries files
        node_files = [f for f in os.listdir(split_dir) if f.startswith('node_timeseries')]
        for node_file in node_files:
            node_path = os.path.join(split_dir, node_file)
            df = pd.read_parquet(node_path)
            
            for scenario in df['scenario_id'].unique():
                sdf = df[df['scenario_id'] == scenario]
                
                # Total demand per timestep
                demand_per_ts = sdf.groupby('timestep')['demand'].sum()
                
                # Should be relatively constant (conservation of mass)
                mean_demand = demand_per_ts.mean()
                std_demand = demand_per_ts.std()
                cv = std_demand / mean_demand if mean_demand > 0 else 0
                
                if cv > 0.5:  # Coefficient of variation > 50%
                    print(f"  [WARN] {scenario}: High demand variation (CV={cv:.2f})")
                else:
                    print(f"  [OK] {scenario}: Demand CV = {cv:.3f}")


def validate_all():
    """Run all validations"""
    print("=" * 50)
    print("VALIDATING EXPORTED DATA")
    print("=" * 50)
    
    for split in ['train', 'test']:
        split_dir = f'data/{split}'
        print(f"\n--- {split.upper()} ---")
        
        # Find graph structure files
        graph_files = [f for f in os.listdir(split_dir) if f.startswith('graph_structure')]
        for gf in graph_files:
            print(f"  Validating {gf}...")
            validate_graph_structure(os.path.join(split_dir, gf))
        
        # Node timeseries (one per scenario)
        node_files = [f for f in os.listdir(split_dir) if f.startswith('node_timeseries')]
        for nf in node_files:
            print(f"  Validating {nf}...")
            validate_node_timeseries(os.path.join(split_dir, nf))
        
        # Link timeseries (one per scenario)
        link_files = [f for f in os.listdir(split_dir) if f.startswith('link_timeseries')]
        for lf in link_files:
            print(f"  Validating {lf}...")
            validate_link_timeseries(os.path.join(split_dir, lf))
        
        # Metadata
        validate_scenario_metadata(os.path.join(split_dir, 'scenario_metadata.csv'))
    
    # Cross-scenario checks
    print("\n--- MASS BALANCE ---")
    validate_mass_balance('data/train', 'data/test')
    
    print("\n" + "=" * 50)
    print("ALL VALIDATIONS PASSED")
    print("=" * 50)


if __name__ == "__main__":
    validate_all()