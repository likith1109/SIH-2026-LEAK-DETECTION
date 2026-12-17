# Project: JalRakshak: AI-Based Pipeline Monitoring and Leak Localisation — Internal Hackathon MVP

## Scope (2-day compressed)
Baseline GNN + anomaly flagging + mock dashboard. No physics-informed loss.

## Tracks in this repo
- /simulation — P1: EPANET/WNTR network + synthetic leak data
- /model — P2: PyTorch Geometric baseline GNN

## Data contract (P1 → P2)

All files are written per scenario under `simulation/data/train/` (scenarios `normal`, `leak_1`, `leak_2`, `leak_3`) and `simulation/data/test/` (scenario `leak_4`).  
File formats: **Parquet** for tensor tables, **CSV** for scenario metadata.

### 1. `graph_structure_<scenario>.parquet`  (static, one row)
| Field | Type | Description |
|-------|------|-------------|
| `edge_index_src` | list[int64] | Source node indices for each directed edge (length = E) |
| `edge_index_dst` | list[int64] | Destination node indices for each directed edge |
| `edge_attr_diameter` | list[float64] | Pipe diameter (m) per edge |
| `edge_attr_length` | list[float64] | Pipe length (m) per edge |
| `edge_attr_roughness` | list[float64] | Hazen‑Williams roughness coefficient per edge |
| `edge_attr_is_valve` | list[int8] | 1 if edge is a valve, else 0 |
| `node_coords_x` | list[float64] | X coordinate (m) per node |
| `node_coords_y` | list[float64] | Y coordinate (m) per node |
| `node_type` | list[int8] | 0 = junction, 1 = tank, 2 = reservoir |
| `elevation` | list[float64] | Node elevation (m) |

*All lists have the same length for a given scenario (E = 23, N = 17 or 18 when a leak node is added).*

### 2. `node_timeseries_<scenario>.parquet`  (dynamic, T × N rows)
| Field | Type | Description |
|-------|------|-------------|
| `scenario_id` | string | e.g. `leak_1` |
| `timestep` | int64 | Simulation time in seconds from start (0, 300, …, 86400) |
| `node_idx` | int64 | Index of node in this scenario’s graph |
| `pressure` | float64 | Pressure head (m) – clipped at 0 |
| `demand` | float64 | Total outflow at node (m³/s) |
| `head` | float64 | Hydraulic head (m) |
| `quality` | float64 | Water‑quality placeholder (always 0) |
| `leak_demand` | float64 | Leak outflow at this node (m³/s) – >0 only for leak node during leak window |
| `is_leak_node` | bool | True only for the split‑pipe leak node during its active window |

**Example row** (taken from `simulation/data/train/node_timeseries_leak_1.parquet`):

```csv
scenario_id,timestep,node_idx,pressure,demand,head,quality,leak_demand,is_leak_node
leak_1,0,0,59.623783111572266,0.0015000554267317057,119.62378692626953,0.0,0.0,False
```

### 3. `link_timeseries_<scenario>.parquet`  (dynamic, T × E rows)
| Field | Type | Description |
|-------|------|-------------|
| `scenario_id` | string | |
| `timestep` | int64 | |
| `link_idx` | int64 | Edge index in this scenario’s graph |
| `flowrate` | float64 | Flow (m³/s), positive in direction `src → dst` |
| `velocity` | float64 | Velocity (m/s) |
| `headloss` | float64 | Head loss across the pipe (m) |
| `status` | int64 | 1 = open, 0 = closed |
| `is_leak_pipe` | bool | True for the two half‑pipes created by the leak split |

### 4. `scenario_metadata.csv`  (one row per leak injection)
| Field | Type | Example |
|-------|------|---------|
| `scenario_id` | string | `leak_1` |
| `leak_pipe_name` | string | `P5` |
| `leak_node_name` | string | `P5_leak_node` |
| `leak_area_m2` | float64 | `0.003` |
| `leak_start_s` | int64 | `21600` (6 h) |
| `leak_end_s` | int64 | `64800` (18 h) |
| `split` | string | `train` / `test` |

*Normal scenario has empty leak fields and `split=train`.*

## Known characteristics
- **Network size:** 17 base nodes (1 reservoir, 1 tank, 15 junctions) + 1 leak node per leak scenario → 17 or 18 nodes; 23 pipes (branched trunk + 2 loops).  
- **Simulation:** 24 h, 300 s hydraulic timestep → **289 timesteps** per scenario.  
- **Scenarios:** 5 total – `normal` + `leak_1…4`. Train set = `normal`, `leak_1`, `leak_2`, `leak_3`; Test set = `leak_4` (held out).  
- **Leak signal:** Pressure drop at/near leak node during active window tuned to **5–20 m** (see pressure‑drop table below).  
- **Solver:** EPANET 2.2 via **WNTR 1.5** running in a dedicated **Python 3.11 virtual environment** (`simulation/.venv311`). WNTR 1.5 does not import on Python 3.14 because of removed `pkg_resources`.  

### Pressure‑drop summary (mean over leak active window)

| Scenario | Leak pipe (ends) | Leak node | Normal‑mean pressure (m) | Leak‑active‑mean pressure (m) | Δ = Normal – Leak (m) |
|----------|------------------|-----------|--------------------------|------------------------------|----------------------|
| leak_1   | P5 → J4‑J5       | P5_leak_node | 140.928 | 131.794 | **9.14** |
| leak_2   | P12 → J7‑J8      | P12_leak_node| 134.823 | 119.128 | **15.69** |
| leak_3   | P2 → J1‑J2       | P2_leak_node | 127.120 | 109.476 | **17.64** |
| leak_4   | P18 → J12‑J9     | P18_leak_node| 136.752 | 130.132 | **6.62** |

All drops lie in the intended 5‑20 m window, providing a learnable but non‑trivial signal for sparse‑sensor GNN detection.

### Baseline GNN evaluation on held‑out leak_4 (masked nodes only)

| Target | **GNN MAE (mean)** | **GNN RMSE** | **Naïve baseline MAE (mean)** | **Naïve RMSE** |
|--------|-------------------|--------------|------------------------------|----------------|
| pressure | **21.17 m** | 28.93 m | **48.55 m** | 55.76 m |
| demand   | **0.0107 m³/s** | 0.01407 m³/s | **0.00845 m³/s** | 0.00848 m³/s |
| head     | **19.77 m** | 30.88 m | **47.19 m** | 54.11 m |
| **overall (average of three)** | **13.65** | **20.21** | **31.92** | 44.86 |

*Error distributions (GNN)* – overall MAE mean 13.65 m, median 6.53 m, 90‑th percentile 37.5 m, max 123 m.  
*Naïve baseline* – overall mean MAE 31.92 m, median 26.0 m, max 108.8 m.

**Metric bug fix:** earlier report mistakenly quoted the median (≈ 11 m) as “MAE”. The code now computes and prints the true arithmetic mean MAE and RMSE for both GNN and naïve baseline, together with full error‑distribution statistics (mean/median/min/max/percentiles).

### Demand‑prediction issue (partially resolved)
The original un‑weighted MSE let pressure and head (≈ 10⁵ larger magnitude) dominate gradients, leaving demand with almost no gradient signal; demand MAE was 0.0258 m³/s (worse than naïve). Fixed by applying per‑target inverse‑variance loss weighting (computed on training targets). After the fix, demand MAE improves to **0.0107 m³/s**, but this is still worse than the naïve baseline (0.00845 m³/s). Pressure and head errors increase only modestly (≈ +2 m) and remain far below the naïve baseline. **Demand prediction remains an unresolved weak point; pressure and head are the strong, reliable signals for leak detection.** The loss now uses inverse‑variance weights computed on training targets (≈ [2.99e‑4, 5.13e2, 3.43e‑4] for pressure, demand, head), so each target contributes proportionally to its variance.