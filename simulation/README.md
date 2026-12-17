# Simulation Track (P1) — JalRakshak: AI-Based Pipeline Monitoring and Leak Localisation

## Overview
Generates synthetic hydraulic data for a rural water network with injected leak scenarios.
Outputs Parquet/CSV files per the P1→P2 data contract for the GNN model track.

## Network Topology
- **1 Reservoir** (R1): Head = 120m, source
- **1 Tank** (T1): Elevation = 85m, diameter = 8m
- **15 Junctions** (J1–J15): Elevations 60–78m, base demands 0.008–0.015 m³/s
- **23 Pipes**: Lengths 200–400m, diameters 0.15–0.25m, Hazen-Williams C = 110–120
- **Topology**: Branched main trunk + 2 loops (rural typical)

## Scenarios (5 total)
| Scenario | Description | Leak Pipe | Leak Area | Start | End | Split |
|----------|-------------|-----------|-----------|-------|-----|-------|
| `normal` | Baseline, no leaks | — | — | — | — | train |
| `leak_1` | Small leak mid-network | P5 | 1 cm² | 6h | 18h | train |
| `leak_2` | Medium leak near tank | P12 | 5 cm² | 4h | 20h | train |
| `leak_3` | Large leak near reservoir | P2 | 10 cm² | 2h | 22h | train |
| `leak_4` | Small leak at dead-end | P18 | 1 cm² | 8h | 16h | test |

## Simulation Parameters
- Duration: 24 hours
- Timestep: 300 seconds (5 min) → 288 timesteps
- Demand pattern: Single diurnal (24h) applied to all junctions
- Solver: Custom Hazen-Williams Newton-Raphson (pure Python, no external DLLs)

## Output Files (per scenario)

### `data/{train,test}/graph_structure_{scenario}.parquet`
Static graph tensors (single row with list columns):
- `edge_index_src`, `edge_index_dst`: COO format [2, E]
- `edge_attr_diameter`, `edge_attr_length`, `edge_attr_roughness`, `edge_attr_is_valve`: [E, 4]
- `node_coords_x`, `node_coords_y`: [N, 2] in meters
- `node_type`: 0=junction, 1=tank, 2=reservoir
- `elevation`: [N] in meters

### `data/{train,test}/node_timeseries_{scenario}.parquet`
Dynamic node data (T×N rows):
| Column | Type | Description |
|--------|------|-------------|
| `scenario_id` | string | Scenario identifier |
| `timestep` | int32 | Seconds from start (0, 300, ..., 86400) |
| `node_idx` | int32 | Node index (0..N-1) |
| `pressure` | float32 | Pressure head (m) |
| `demand` | float32 | Total outflow (m³/s) |
| `head` | float32 | Hydraulic head (m) |
| `quality` | float32 | Placeholder (0.0) |
| `leak_demand` | float32 | Leak outflow (m³/s) — **label** |
| `is_leak_node` | bool | True if active leak at this node — **label** |

### `data/{train,test}/link_timeseries_{scenario}.parquet`
Dynamic link data (T×E rows):
| Column | Type | Description |
|--------|------|-------------|
| `scenario_id` | string | |
| `timestep` | int32 | |
| `link_idx` | int32 | Link index (0..E-1) |
| `flowrate` | float32 | Flow (m³/s) |
| `velocity` | float32 | Velocity (m/s) |
| `headloss` | float32 | Placeholder (0.0) |
| `status` | int8 | 1=open |
| `is_leak_pipe` | bool | True if leak injected on this pipe — **label** |

### `data/{train,test}/scenario_metadata.csv`
One row per leak injection:
| Column | Type | Example |
|--------|------|---------|
| `scenario_id` | string | `leak_1` |
| `leak_pipe_name` | string | `P5` |
| `leak_node_name` | string | `P5_leak_node` |
| `leak_area_m2` | float32 | `0.001` |
| `leak_start_s` | int32 | `21600` |
| `leak_end_s` | int32 | `64800` |
| `split` | string | `train` |

## Row Example (node_timeseries_leak_1.parquet)
```csv
scenario_id,timestep,node_idx,pressure,demand,head,quality,leak_demand,is_leak_node
leak_1,21600,17,0.0,0.000841,0.0,0.0,0.000841,True
leak_1,21900,17,0.0,0.000841,0.0,0.0,0.000841,True
```

## Running the Pipeline
```bash
cd simulation
python build_network.py      # Creates data/network.json
python simulate.py           # Runs 5 scenarios
python export.py             # Exports Parquet/CSV to data/train/, data/test/
python validate.py           # Validates all outputs
```

## Dependencies
- Python 3.10+
- pandas, numpy, pyarrow, scipy
- **No WNTR/EPANET required** — uses pure Python hydraulic solver

## Data Contract Notes for P2 (Model Track)
- Graph structure varies per scenario (leak nodes add 1 node + 1 link)
- P2 should load `graph_structure_{scenario}.parquet` matching each timeseries file
- Node/link indices are consistent within a scenario
- Ground truth labels: `is_leak_node`, `leak_demand`, `is_leak_pipe`
- Train scenarios: normal, leak_1, leak_2, leak_3
- Test scenario: leak_4 (held out)