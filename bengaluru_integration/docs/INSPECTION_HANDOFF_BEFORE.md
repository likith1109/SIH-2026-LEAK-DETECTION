# PROJECT HANDOFF — Leak Localization Digital Twin

Inspection date: **12 November 2026**. Prepared for a separate ChatGPT conversation building Experiential Learning Phase 1 and Phase 2 presentations. Repository inspected: `SIH-2026-BACKUP`; local HEAD `3fba783` (“Add JAL TWIN P5 dashboard”). The working tree already contained numerous modifications; this report describes the files actually present, not only HEAD.

**Presentation-safe description:** A student MVP that simulates a small water distribution network, uses a GraphSAGE neural network to reconstruct hidden hydraulic values, ranks suspicious junctions from prediction residuals, and presents isolation suggestions and alerts through a replay dashboard. It has **no demonstrated field deployment or measured Indian leak-detection evaluation**. The inspection discovered data alignment and leak timing defects that must be corrected before hydraulic/model numbers are treated as reliable validation.

**Evidence conventions:** “Fresh” means executed during this inspection. “Recomputed from saved predictions” means arithmetic or downstream processing was repeated, but the GNN was not rerun. “Existing claim” means documentation or a saved file claims it; it is not independently verified. Paths and line numbers refer to the inspected source snapshot. All evidence paths below are relative to `PRESENTATION_EVIDENCE/`. The report itself is self-contained; the plots and logs provide supporting detail.

No project source code, included datasets, weights or original outputs were changed. Runs that write outputs used a copy under `/tmp/sih-inspection-snapshot`. Hashes of 71 original project files were compared after execution; none changed (`inspection_status.json`). Dependency/cache folders, credential-related directories and environment-variable values were excluded from the handoff. No external LLM calls or field messages were made.

## 1. PROJECT PURPOSE

### Name, problem and audience

The overarching name in `AGENTS.md` and the simulation README is **Leak Localization Digital Twin**. The dashboard brands itself **JAL TWIN — Rural Water Network Digital Twin** (`dashboard/frontend/src/App.jsx:86–89`); the alert module calls itself **JalRakshak** (`agent/main.py:96`, `agent/alert_formatter.py:26`). Use “JAL TWIN: Leak Localization Digital Twin” on the presentation cover and explain JalRakshak as the alert component. There is no single consistent branding manifest.

The intended problem is helping water operators narrow the search for a leak when pressure/demand measurements are available at only some network nodes, then understand possible service disruption before isolating an area. Intended users are municipal/rural water network operators, supervisors and maintenance crews, inferred from alert text and rule actions (`agent/rules.py:41–61`). There is no included user study, operator acceptance result or utility partnership record.

Plain-language explanation: “We create a small virtual pipe network and simulate its behavior. A neural network learns how readings at some locations relate to conditions elsewhere. We compare its estimates with reference values to rank unusual locations, prepare a shortlist for inspection, and show the network, timeline and suggested operator actions.” **In the present experiment, reference values come from the simulator, including values that a real sparse deployment would not know.**

### Actual implementation versus proposals and stale descriptions

| Capability | What exists | Presentation boundary |
|---|---|---|
| Hydraulic simulation | WNTR network builder, EPANET solver calls, five saved scenarios | Entirely synthetic network/telemetry; not a Bengaluru network |
| Sparse hydraulic reconstruction | Two GraphSAGE layers; predicts pressure, demand and head | Regression/reconstruction, not a trained leak classifier |
| Anomaly localization | Per-node normal residual baselines; pressure/head z-score ranking | Offline scenario ranking; no tested online detection threshold or delay |
| Isolation planning | NetworkX minimum edge cut; disruption calculation; 25% hold rule | Assumes valves on every pipe; no physical actuator integration |
| Alerts | Dataclasses, operational rules, English template, Hindi fallback, optional NVIDIA API text | Deterministic path runs; optional LLM success not reproduced; no SMS/WhatsApp dispatch |
| Dashboard | FastAPI adapter and React/Vite SVG network replay, controls and metrics | File-based replay; status uses known leak schedule; no live sensor ingestion |
| Physics-informed learning | None | Do not claim PINN, hydraulic physics loss or a physics-informed GNN |
| Real-data deployment | None included | Proposed adaptation only |

`simulation/README.md:25–27,94–97` and `simulation/setup.py:22` describe a custom solver without WNTR; current code instead imports WNTR and uses `EpanetSimulator` (`simulation/simulate.py:94–95`). README leak areas, reservoir head and base demands are also outdated. `dashboard/README.md:88–92` says upstream modules are absent, but `dashboard/backend/adapter.py:19–42,356–465` now reads their saved outputs. These documents are useful historical context, not authoritative results.

## 2. ARCHITECTURE AND CODE

### Concise directory tree

Dependencies, virtual environments, caches and EPANET temporary binaries omitted:

```text
SIH-2026-BACKUP/
├── AGENTS.md                         scope, data contract, historical metric claims
├── simulation/
│   ├── build_network.py              constructs synthetic WNTR network
│   ├── simulate.py                   scenario definitions, split-pipe emitters, EPANET
│   ├── export.py                     graph/node/link table export
│   ├── validate.py                   schema and basic consistency checks
│   ├── setup.py, requirements.txt, README.md
│   ├── data/network.inp              current hydraulic model
│   ├── data/network.json             older model description used for pipe IDs
│   ├── data/train/                   normal, leak_1, leak_2, leak_3: 12 Parquets + CSV
│   └── data/test/                    leak_4: 3 Parquets + CSV
├── model/
│   ├── dataset.py                    Parquet → PyG per-timestep graphs and masks
│   ├── model.py                      GraphSAGE network
│   ├── train.py                      normalization, 120-epoch training, evaluation
│   ├── collect_samples.py            five example pressure predictions
│   ├── best_model.pt                 existing checkpoint, 10,169 bytes
│   └── requirements.txt              pinned environment export
├── anomaly/
│   ├── inference.py                  checkpoint → predictions and residuals
│   ├── anomaly_detection.py          normal baselines, z-scores, junction ranking
│   ├── network_utils.py              hardcoded node mapping, JSON pipe mapping
│   ├── valve_isolation.py            graph cut and disruption gating
│   ├── pipeline.py                   structured scenario decisions
│   └── artifacts/
│       ├── predictions_residuals.parquet
│       └── pipeline_output.json
├── agent/
│   ├── schema.py, rules.py           incident parser and operational rules
│   ├── alert_formatter.py            deterministic and optional LLM text
│   ├── main.py, test_agent.py         CLI, four existing tests
│   └── output/leak_{1,2,3,4}_alert.json
└── dashboard/
    ├── README.md
    ├── backend/main.py, adapter.py, requirements.txt
    └── frontend/
        ├── package.json, package-lock.json, vite.config.js, index.html
        └── src/
            ├── main.jsx, App.jsx, index.css
            └── components/{NetworkGraph,TimelineBar,MetricsCard,
                            LeakAlertPanel,ScenarioSelector}.jsx
```

Also present: `simulation/temp.inp`, `temp.rpt`, `temp.bin` and `test.inp`. These are scratch/solver artifacts, not additional validated datasets. `test.inp` is a small test network with 1-hour hydraulic reporting configuration; no documented experimental result is attached to it.

### Important implementation details

| Module / entry point | Implementation evidence |
|---|---|
| Network generation | `simulation/build_network.py:20–85`: 24 h, 300 s, PDD, patterned reservoir, tank, 15 junctions and 23 pipes; `:89–99` writes INP |
| Simulation | `simulation/simulate.py:9–54` defines scenarios; `:59–84` splits selected pipe and sets emitter; `:87–111` copies base model and runs EPANET |
| Export | `simulation/export.py:14–68` builds integer graph; `:71–140` builds dynamic tables; `:184–219` runs simulation and writes split-specific files |
| Graph dataset | `model/dataset.py:7–29`: static features/edges; `:71–113`: one PyG graph per timestamp; `:115–149`: fixed test masks |
| Neural model | `model/model.py:5–14`: `SAGEConv(10,64)` → ReLU → `SAGEConv(64,3)` |
| Training | `model/train.py:8–26,40–55`: training-only feature normalization and inverse target variance weights; `:58–101`: CPU Adam, learning rate 0.001, 120 epochs, hidden-node loss and save final checkpoint |
| Evaluation | `model/train.py:105–168`: hidden-node arithmetic MAE/RMSE and error percentiles; naive comparator is training target mean (`:97–99`) |
| Inference export | `anomaly/inference.py:67–134`: training normalization recomputed, weights loaded, same base sensor mask across scenarios, predictions minus true values exported |
| Residual ranking | `anomaly/anomaly_detection.py:15–20,23–81`: pressure/head only, baseline residual mean/std, average absolute z-score, restrict ranking to J1–J15 |
| Decision pipeline | `anomaly/pipeline.py:26–62`: top three candidates, isolate primary, warn on J2/J6 reliability; `:66–85`: write four decisions |
| Isolation | `anomaly/valve_isolation.py:28–45,49–110`: undirected network, virtual source joined to reservoir/tank, edge cut, reachable-node disruption, recommendation hold above 25% |
| Alert logic | `agent/schema.py:37–74`: permissive parsing/defaults; `agent/rules.py:19–73`: severity, actions and cautions; `agent/main.py:79–87,90–152`: file or mock input and output JSON |
| Optional language model | `agent/alert_formatter.py:57–121,123–197`: NVIDIA NIM `nvidia/nemotron-3-nano-30b-a3b` requests using an environment-supplied key; fallback English/transliterated Hindi. Instructions ask the LLM to preserve identifiers; there is no demonstrated programmatic fact validation of its output |
| API | `dashboard/backend/main.py:25–85`: `/api/scenarios`, `/api/network`, `/api/timeseries`, `/api/anomaly-details`, `/api/health` |
| UI | `dashboard/frontend/src/App.jsx:21–75` fetches API responses; `:81–147` assembles panels. `NetworkGraph.jsx:18–57,69–100` renders coordinates/edges in SVG. Other components provide timeline replay, scenario selection, KPIs and alerts |

### Complete data flow

```text
Hardcoded network and diurnal pattern
  → WNTR WaterNetworkModel → network.inp
  → copied network per scenario → pipe split + emitter → EPANET 2.2
  → graph/node/link Parquet + metadata CSV
  → PyG graph for each timestamp
  → normalized static and observed dynamic node features + observation flag
  → GraphSAGE → reconstructed raw pressure, demand, head
  → prediction minus simulator target at each node
  → normal-scenario residual mean/std → per-node z-scores
  → mean pressure/head absolute z → ranked junction shortlist
  → NetworkX cut of base network → disruption threshold → pipeline JSON
  → rule engine → formatted alert JSON
  → dashboard adapter reads simulation tables + saved decisions + saved alerts
  → FastAPI JSON → React scenario/timeline/network/alert view
```

The dashboard also derives status directly from scenario metadata and estimates leak loss using known orifice area and stored pressure. It does **not** call the GNN on each UI frame. “Real P3/P4 output” labels mean output of repository modules, not real measured water data (`adapter.py:306–319,356–465,483–516`).

### Features, dependencies and algorithm boundaries

Each GNN node has ten input values: six static values (x, y, elevation, three one-hot node types), three dynamic values (pressure, demand, head) and one observed flag (`model/dataset.py:21–28`, `model/train.py:76–79`). Hidden dynamic features are zeroed **after normalization**. Outputs remain in physical units. There is no time window, recurrent layer, temporal convolution or direct leak-label target. Edge diameter/length/roughness/valve attributes are loaded but **never passed into this model**. Only one directed arc per physical pipe is exported; no reverse-edge augmentation is present, despite mask generation treating neighbors as undirected (`dataset.py:41–47`). Thus do not describe hydraulic pipe properties or bidirectional message passing as learned inputs.

Actual libraries: WNTR/EPANET, NumPy, pandas, PyArrow, SciPy indirectly through simulation; PyTorch/PyTorch Geometric GraphSAGE, Adam; NetworkX; standard-library dataclasses/unittest/urllib; FastAPI/Uvicorn; React 18, React DOM, Vite 5, React Vite plugin and declared Lucide React package. Matplotlib was used **only for this inspection's figures**, not by the original training pipeline. Exact fresh environment versions appear in §4.

### Original work and provenance

Detectable project-specific work includes the toy network/scenarios, Parquet contract, masking/training glue, residual calibration and ranking, isolation/alert integration, and dashboard adapter/UI. This is an assessment of code structure, **not a verified authorship claim**. No upstream application attribution or root project license was found. Git history shows local track integration and an agent-module merge, but cannot prove independent authorship or exclude copied/AI-assisted code. `anomaly/*` comments refer to `NOTES.md`, which is absent.

Reused algorithms/software are explicit imports: WNTR/EPANET hydraulic simulation, PyG `SAGEConv` and NetworkX graph cuts. Claiming a new hydraulic solver, new GraphSAGE algorithm or wholly original graph-cut algorithm would be inaccurate. External projects discussed in §6 are researched options, **not detected dependencies or copied upstream applications**.

## 3. DATA AND SIMULATION

### Included dataset inventory

All five scenario datasets are **simulated**, with labels derived from hardcoded schedules. No physically measured dataset, SCADA export, Indian utility leak log or sensor calibration file is included.

| Scenario | Directory | Exact file suffixes | Graph shape | Node table | Link table | Metadata |
|---|---|---|---|---|---|---|
| normal | `simulation/data/train/` | `graph_structure_normal.parquet`, `node_timeseries_normal.parquet`, `link_timeseries_normal.parquet` | 1 row, N=17, E=23 | 4,913 × 9 | 6,647 × 8 | row in train CSV |
| leak_1 | same | `graph_structure_leak_1.parquet`, `node_timeseries_leak_1.parquet`, `link_timeseries_leak_1.parquet` | 1 row, N=18, E=24 | 5,202 × 9 | 6,936 × 8 | row in train CSV |
| leak_2 | same | `graph_structure_leak_2.parquet`, `node_timeseries_leak_2.parquet`, `link_timeseries_leak_2.parquet` | 1 row, N=18, E=24 | 5,202 × 9 | 6,936 × 8 | row in train CSV |
| leak_3 | same | `graph_structure_leak_3.parquet`, `node_timeseries_leak_3.parquet`, `link_timeseries_leak_3.parquet` | 1 row, N=18, E=24 | 5,202 × 9 | 6,936 × 8 | row in train CSV |
| leak_4 | `simulation/data/test/` | `graph_structure_leak_4.parquet`, `node_timeseries_leak_4.parquet`, `link_timeseries_leak_4.parquet` | 1 row, N=18, E=24 | 5,202 × 9 | 6,936 × 8 | row in test CSV |

Each has **289** timestamps, 0 through 86,400 s inclusive at 300 s intervals. Total: 25,721 node rows, 34,391 link rows, 15 Parquets. Training comprises 1,156 graph snapshots; test 289. The edge arrays have E entries and node arrays N entries; they are not all the same length. A split adds one node **and one net additional pipe**, contradicting any claim of 23 pipes in every scenario.

`simulation/data/train/scenario_metadata.csv` is 4 × 7; test CSV 1 × 7. Columns: scenario ID, original leak pipe, inserted node name, area in m², start/end seconds, split. The normal row has blank name fields and zero numerical leak fields.

| Scenario | Pipe / original endpoints | Area m² (cm²) | Advertised start/end | Active node-label rows |
|---|---|---|---|---|
| leak_1 | P5: J4–J5 | 0.003 (30) | 21,600–64,800 s, 06–18 h | 145 |
| leak_2 | P12: J7–J8 | 0.006 (60) | 14,400–72,000 s, 04–20 h | 193 |
| leak_3 | P2: J1–J2 | 0.009 (90) | 7,200–79,200 s, 02–22 h | 241 |
| leak_4 | P18: J12–J9 | 0.003 (30) | 28,800–57,600 s, 08–16 h | 97 |

These are current metadata/code values, not the README's older 1/5/10 cm² values (`simulate.py:14–52`). P18 connects into a loop; it is not itself a dead-end pipe, despite its scenario description.

### Schemas, units and derived artifacts

- **Graph table: 10 list columns.** `edge_index_src/dst`: int64 indices; `edge_attr_diameter`: m; `edge_attr_length`: m; `edge_attr_roughness`: Hazen–Williams coefficient; `edge_attr_is_valve`: 0/1; `node_coords_x/y`: synthetic layout coordinates described as m, not surveyed geographic coordinates; `node_type`: 0 junction, 1 tank, 2 reservoir; `elevation`: m, with reservoir base head used as a proxy. Actual Arrow types are int64 lists for indices/node type, double lists for other fields **including valve flag**. The supplied contract's int8 claims do not match storage. All included valve flags are zero. See `export.py:14–68,202–213` and `data_inventory.json`.
- **Node table: 9 columns.** String scenario; int64 timestep/node index; float64 pressure (m pressure head), demand (m³/s), head (m), quality, leak_demand (m³/s); boolean is_leak_node. Quality and leak_demand are **zero everywhere**. Pressure/demand are clipped at zero, removing signed source inflow and some conservation information (`export.py:75–76,95–104`). is_leak_node is a schedule label, not a detected event.
- **Link table: 8 columns.** String scenario; int64 timestep/link index/status; float64 flowrate (m³/s, signed in link orientation), velocity (m/s), headloss; boolean is_leak_pipe. Export takes WNTR headloss as supplied. For pipes, WNTR's EPANET reader converts head loss to SI head-loss gradient, not a guaranteed total drop in metres; do not label this column as total pipe head drop without checking/conversion. Source comment/contract unit claims are insufficient. All links here are pipes. Status reflects solver output, not a hardware valve command.
- **Residual artifact:** `anomaly/artifacts/predictions_residuals.parquet`, **25,721 × 14**. Keys scenario/timestep/node index/name, observed flag, and predicted/true/signed residual values for pressure/demand/head. Derived from a prior GNN inference run; generation identity/seeds not recorded. It is not measured telemetry.
- **Decision artifact:** `anomaly/artifacts/pipeline_output.json`, list of four leak decisions. Primary/alternate candidates, mean anomaly score, pipe-closure suggestions, disruption, warnings/assumptions. Derived, not labels.
- **Alerts:** `agent/output/leak_1_alert.json` through `leak_4_alert.json`: four derived alert records; text, rules evaluation, regional alert, `llm_used`. They contain no sensor measurements.
- **Models:** `simulation/data/network.inp` is the active EPANET topology/parameters; `network.json` is a **stale alternate description**, with reservoir head 120 m and larger demands, versus current INP/builder reservoir base head 220 m and junction base demands 0.002–0.00375 m³/s (`build_network.py:30,37–51`; `network.json:4–7,32–45`). JSON endpoint mapping is still used by the anomaly layer. There is no current script regenerating that JSON from the builder.

### How WNTR and EPANET are used

WNTR builds/reads the water-network model, demand pattern and options, copies scenarios, splits leak pipes and assigns emitters. It then invokes the **EPANET hydraulic solver**, not `WNTRSimulator` (`simulate.py:68–75,94–95`). Fresh report confirms **EPANET 2.2**, Hazen–Williams, pressure-dependent demand and 5-minute hydraulic timestep. The INP uses GPM/feet/inches serialization; WNTR converts imported hydraulic values to SI. Thus raw INP numerical values are not directly the same units as Parquet values.

The same hourly diurnal multiplier is used for junction demands **and reservoir head** (`build_network.py:9–17,30,54–55`). This produces large common pressure variation; it is a simplifying assumption, not calibrated utility behavior. Current geometry has 17 base nodes, 23 pipes, 7 independent graph cycles (23−17+1); README's “2 loops” is not the graph cycle count. No pumps or actual valves are included.

### Critical data defects verified during inspection

**A. Exporter misassigns three dynamic node columns in leak scenarios.** Graph node order ends `R1, T1, P18_leak_node`; EPANET results end `P18_leak_node, R1, T1`. `export.py:99–103` uses `.iloc[t_idx, idx]` rather than selecting the node by name. Therefore graph index 15 (R1) receives leak-node telemetry; index 16 (T1) receives reservoir telemetry; index 17 (leak node) receives tank telemetry. Normal ordering is aligned. Fresh normal pressures equal included pressures exactly. Fresh leak_4 results equal included pressures exactly **when read with the same erroneous positional assignment**, while correct name alignment differs by up to **172.257 m**. This isolates an export alignment defect, rather than evidence that the solver itself failed. Evidence: `simulation_reproduction.json`, `node_order_diagnostic.csv`. Existing leak_4 dashboard 10 m “leak node pressure” is tank pressure mislabelled as leak pressure; the resulting 113.46 m³/h loss estimate is consequently not a validated leak-flow result.

**B. Declared leak windows do not control the EPANET emitter as intended.** `inject_leaks` calls WNTR `add_leak` with timing, then sets a static emitter coefficient. Fresh leak_4 has **0.061604 m³/s at the correctly named injected node at t=0**, before the advertised 08:00 start. J9 pressure already differs from normal by **4.503 m at t=0**; at 10:00 the difference is 6.072 m. This demonstrates that the current hydraulic run does not honor the intended zero-leak pre-window. It does not establish a working onset detector. Evidence: `fresh_simulation_leak4.png`, `simulation_reproduction.json`. The underlying cause needs repair/test in the next pass; changing labels alone would not create a timed experiment.

**C. Leak ground-truth export is incomplete.** EPANET result objects in the reproduced runs have no `leak_demand` node key; exporter silently inserts zero (`export.py:76`). The validator only rejects positive leak demand outside labels; an all-zero column passes (`validate.py:70–72`). `is_leak_pipe` checks names starting `P18_`, so only new half-pipe P18_B (index 23) is tagged; original half still named P18 is omitted (`export.py:120–124`). This occurs in all included leak datasets.

**D. Label boundary differs across layers.** Export labels include the end sample (`export.py:87–89`); dashboard status/loss use `[start,end)` (`adapter.py:316–319`). The hydraulic timing defect is larger than this one-sample disagreement, but both need resolution.

**E. Dashboard labels are inconsistent with graph indices.** `adapter.py:44–62,143–165` names indices 0/1 as R1/T1, then J1–J15. Actual graph is J1–J15, R1, T1. Displayed physical names, pipe endpoint labels and sensor names are consequently wrong. Its six displayed sensor indices `{0,1,3,8,12,15}` also do not match cached inference sensors.

### Sensor placement, preprocessing and portability

Training randomly observes ~30% of nodes per batched graph, requiring at least one observation; it does **not** enforce a dominating set in training (`train.py:68–74`). Test masks start at 30% and add nodes until every node has an observed neighbor in an **undirected** adjacency (`dataset.py:32–69`). Final coverage can exceed 30%. Test seeding uses Python `hash(sid)` and only seeds Python `random`, while initial sampling uses `torch.randperm`; it is not stable across independent processes (`dataset.py:136–138`). `anomaly/inference.py:54–55` has the same torch-seed omission in its “deterministic” shared mask.

The saved inference artifact observes **9/17 base nodes (52.9%)**: J1, J2, J4, J9, J12, J13, J15, R1, T1; eight base nodes hidden, plus inserted leak node hidden. This is the mask present in the artifact, not a claim about all future executions.

The neural architecture has no explicit learned node-ID embedding and can in principle accept other graph sizes. The surrounding implementation is strongly network-specific: reshape assumes complete ordered N-node records; inference hardcodes 17/18 nodes and inserted index 17; anomaly ranking hardcodes J1–J15; source IDs are R1/T1; dashboard names and sensor indices are fixed. Absolute coordinates/elevation and one trained topology also limit transfer. A new network needs its own node/pipe/sensor mappings, calibrated features and retraining/evaluation. Simply renaming a Bengaluru CSV would be invalid.

## 4. EXECUTION AND RESULTS

### What was run and what succeeded

A fresh isolated **Python 3.11.18** environment was created at `/tmp/sih-handoff-venv`; original environments were Windows Python 3.11.9 environments with `Scripts/` launchers, unusable on Linux. Installed versions: WNTR 1.5.0, NumPy 2.4.6, pandas 3.1.1, PyArrow 26.0.1, SciPy 1.17.1, NetworkX 3.6.1, Matplotlib 3.11.2, FastAPI 0.162.5, HTTPX 0.28.1, Uvicorn 0.54.0, six 1.17.0, setuptools 80.10.2. Full versions in `environment.json`. Host Node 22.23.1, npm 10.9.8. These are inspection versions, not a recovered original training environment.

| Fresh operation | Outcome / limit | Evidence |
|---|---|---|
| Existing `simulation/validate.py` on copied data | Exit 0, all validations pass; checks miss defects above | `validation.txt` |
| Existing `anomaly/anomaly_detection.py` | Exit 0; replay of cached predictions | `localization_check.txt` |
| Existing `anomaly/pipeline.py` | Exit 0; decisions generated in temporary copy | `pipeline_replay.txt` |
| Existing `python -m unittest agent.test_agent -v` | **4/4 pass** | `agent_tests.txt` |
| Existing `python -m agent.main --dry-run` | Exit 0; four deterministic alerts generated in copy, no external API | `agent_dry_run.txt` |
| Five backend route functions, explicit arguments | Successful JSON outputs for health, scenarios, normal graph, leak_4 frame/action at 36,000 s | `api_smoke.json`; function-level checks, not network HTTP tests |
| `run_scenario` for normal and leak_4 using included INP | Both succeed, 289 timestamps each, EPANET 2.2; alignment/timing defects reproduced | `simulation_reproduction.json`, `fresh_epanet_report.txt` |
| Inventory and plotting | All 15 Parquets read; four evidence figures generated | `data_inventory.json`, PNGs |
| GNN training/checkpoint inference | **Not run**; avoided large torch downloads and training; metrics below derived from existing predictions | No fresh checkpoint-to-prediction claim |
| Frontend/browser | **Not built/rendered**; no browser screenshot or UI interaction validation | Capture requested in §7 |

Blockers encountered: initial package cache location was read-only; moved cache to `/tmp`. Restricted-network installation failed DNS, then succeeded with authorized network access. WNTR import initially failed on missing `six`; adding six and setuptools resolved it. An HTTP TestClient attempt did not finish and was interrupted; direct route-function calls were used instead. Do not describe these as successful end-to-end browser/API transport tests. No source workaround was applied.

The validator's “mass balance” check merely checks variation of summed nonnegative demand, not node-wise conservation with signed source flows (`validate.py:119–142`). Passing it establishes neither physical conservation nor timing/label correctness.

### Exact setup and execution commands

Run from the repository root in Bash. Commands below distinguish inspection from operations that regenerate project artifacts. `/tmp` environments do not persist indefinitely; recreate as needed.

**Reproduce this read-only inspection and evidence (writes only evidence plus temporary copy):**

```bash
UV_CACHE_DIR=/tmp/sih-uv-cache uv venv --python /usr/bin/python3.11 /tmp/sih-handoff-venv
UV_CACHE_DIR=/tmp/sih-uv-cache uv pip install --python /tmp/sih-handoff-venv/bin/python \
  wntr==1.5.0 pandas==3.1.1 numpy==2.4.6 pyarrow==26.0.1 scipy==1.17.1 \
  matplotlib==3.11.2 networkx==3.6.1 fastapi==0.162.5 httpx==0.28.1 \
  uvicorn==0.54.0 six==1.17.0 setuptools==80.10.2
PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR=/tmp/sih-mpl \
  /tmp/sih-handoff-venv/bin/python -u PRESENTATION_EVIDENCE/inspect_project.py \
  > PRESENTATION_EVIDENCE/inspection_run.txt 2>&1
```

`uv` is used for isolation/package installation, not by the application. The inspection script copies original project inputs, runs existing modules, checks named/positional hydraulic ordering and saves its findings. It never imports torch or contacts an LLM.

**Direct existing checks (from root; validation/localization are read-only):**

```bash
(cd simulation && PYTHONDONTWRITEBYTECODE=1 /tmp/sih-handoff-venv/bin/python validate.py)
(cd anomaly && PYTHONDONTWRITEBYTECODE=1 /tmp/sih-handoff-venv/bin/python anomaly_detection.py)
PYTHONDONTWRITEBYTECODE=1 /tmp/sih-handoff-venv/bin/python -m unittest agent.test_agent -v
```

**Application launch (correct package import; not launched as HTTP server during inspection):**

```bash
/tmp/sih-handoff-venv/bin/python -m uvicorn dashboard.backend.main:app --host 127.0.0.1 --port 8000
# Separate terminal, repository root:
cd dashboard/frontend
npm ci
npm run dev -- --host 127.0.0.1
```

Open `http://127.0.0.1:5173`; Vite proxies `/api` to port 8000 (`vite.config.js:7–14`). Reinstall node dependencies on the current OS; bundled Windows dependencies are not a portable installation. README's `cd dashboard/backend; uvicorn main:app` conflicts with `main.py:8` package-relative import; use the root package command above. `npm ci` and browser execution were not performed in this pass.

**Regeneration/training workflow — instructions only, NOT executed against this repository:**

```bash
# Use a disposable project copy until data defects are repaired.
python3.11 -m venv /tmp/sih-model-venv
/tmp/sih-model-venv/bin/python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
/tmp/sih-model-venv/bin/python -m pip install torch-geometric pandas pyarrow numpy networkx
# Simulation uses the separate inspection environment above:
(cd simulation && /tmp/sih-handoff-venv/bin/python build_network.py)
(cd simulation && /tmp/sih-handoff-venv/bin/python export.py)
(cd simulation && /tmp/sih-handoff-venv/bin/python validate.py)
(cd model && /tmp/sih-model-venv/bin/python train.py)
(cd model && /tmp/sih-model-venv/bin/python collect_samples.py)
(cd anomaly && /tmp/sih-model-venv/bin/python inference.py)
(cd anomaly && /tmp/sih-model-venv/bin/python pipeline.py)
/tmp/sih-model-venv/bin/python -m agent.main --dry-run
```

These commands overwrite generated data/checkpoint/decisions/alerts and may take longer. `export.py` reruns all simulations itself; running `simulate.py` first is redundant. `model/requirements.txt` is a broad pinned export including transitive packages, not a demonstrated portable setup; no fresh torch/PyG compatibility verification was performed. The current training save is final epoch, despite filename `best_model.pt`; no validation-best selection exists. Only weights are saved, without normalization, masks, seeds, optimizer state or run manifest.

### Freshly recomputed metrics versus historical claims

From **saved** residual predictions, held-out leak_4, hidden nodes only (2,601 rows = 289 × 9):

| Target | Recomputed MAE | Recomputed RMSE | Interpretation |
|---|---:|---:|---|
| pressure | 29.2305 m | 42.5566 m | Cached inference mask/run; not fresh inference |
| demand | 0.009067 m³/s | 0.015262 m³/s | Same restriction; no validated leak classifier result |
| head | 29.2503 m | 40.3849 m | Same restriction |

Source: `cached_prediction_metrics.csv`; calculations are mean absolute error and square root of mean squared error. **Do not average demand and head/pressure into a quantity labelled metres**: they have different units. `train.py:135–138` numerically aggregates all outputs but this has no single physical unit.

`AGENTS.md` claims earlier leak_4 pressure/demand/head MAE **21.17 / 0.0107 / 19.77**, versus naive **48.55 / 0.00845 / 47.19**; RMSE **28.93 / 0.01407 / 30.88**, versus naive **55.76 / 0.00848 / 54.11**. These are **existing unverified training-run claims**, not the metrics recovered from the saved residual artifact. Masks differ between training evaluation and anomaly inference; the run identity is not recorded. Demand is documented as worse than naive. Do not combine the historical table with the cached table as if they came from one experiment. Historical pressure-drop claims 9.14/15.69/17.64/6.62 m are also documentation claims, not a validated event-window study after the discovered timing/alignment issues.

Fresh replay of localization on the saved residual table:

| Scenario | Primary pick | Top three | True pipe endpoints | Full-scenario top-1 correct? |
|---|---|---|---|---|
| leak_1 | J5 | J5, J6, J2 | J4, J5 | Yes |
| leak_2 | J2 | J2, J6, J8 | J7, J8 | No |
| leak_3 | J7 | J7, J2, J1 | J1, J2 | No |
| leak_4 | J6 | J6, J2, J9 | J9, J12 | No |

Full-scenario **top-1 1/4; top-3 endpoint hit 4/4**. Restricting to known windows gives **top-1 0/4; top-3 4/4** (`localization_check.txt`). This metric means “at least one true adjacent junction appears in the shortlist”; it is not exact-pipe detection accuracy. Three cases are training scenarios. The one held-out scenario's primary pick is wrong. No confidence interval, detection precision/recall/F1, false-alarm rate, detection delay or measured leak-location error is available.

Fresh pipeline replay reproduces low-disruption proposals P5 for J5 and P6/P11 for J6 (6.7% junction disruption), and holds J2/J7 proposals at 100%. **Low disruption does not imply correct location:** leak_4 would isolate J6, while ground truth is P18. `isolation_check.json` verifies returned permitted pipe closures disconnect the chosen candidate for the tested J5/J6 cases, not that those candidates are the real leaks. Source attachments are unweighted in code; docstring's “infinite-capacity” claim is not implemented (`valve_isolation.py:40–45,71`). A cut may include virtual edges in other graphs. No post-closure hydraulic simulation or supplied-demand-weighted service analysis is performed.

API route-function replay at leak_4 10:00 returns average stored pressure 130.09 m, total stored demand 0.15638 m³/s and estimated loss 113.46 m³/h. These reproduce the adapter, **not a correct physical leak estimate**, due to the node-order defect. Dashboard still uses metadata to decide active state even when saved P3 ranking is loaded; area-based dashboard severity can disagree with P4 operational severity. Original alerts 1–3 have `llm_used=true`, alert 4 false; no original API transcript or generated briefing field is saved, so those flags cannot independently verify successful LLM generation. Fresh dry-run results are deterministic only.

### Evaluation leakage and deployment limitations

- Scenario split is explicit: normal and leaks 1–3 train, leak_4 test. Normalization and inverse-variance weights use training targets only. No direct test-target fitting was found in the training loop.
- All scenarios share one base topology, demand pattern and day. Held-out pipe testing is much narrower than new-network, new-day or real-sensor generalization. No separate validation set or early stopping exists.
- Test masks are not reproducible as currently seeded; anomaly inference uses another mask. This prevents assuming historical and cached numbers are directly comparable.
- Split-pipe topology itself reveals a synthetic extra node; anomaly ranking excludes that node but the model still sees the changed graph. A real system does not announce a new leak node on the map.
- Most seriously for sparse deployment, `inference.py:123–128` computes residuals using **true pressure/head at every node**, and anomaly scoring deliberately includes observed and hidden base nodes (`anomaly_detection.py:23–34`). Actual uninstrumented nodes do not supply those true targets. The current offline residual ranking is not directly deployable with sparse measured sensors.
- Baseline residual calibration is on the same normal scenario used in training; no independent leak-free calibration period is held out. Scenario-wide aggregation uses future data and does not demonstrate online onset detection.
- Known event windows are used for the window-restricted diagnostic. Dashboard active state uses ground-truth metadata; this is oracle information, not a model detection result. Hardcoded chronic-node warnings and development checks across all four cases mean anomaly-pipeline tuning cannot be assumed independent of leak_4.
- Data alignment/timing defects undermine physical interpretation and require regenerated data, retraining and reevaluation; neither current metric set should be presented as final validated performance.

### Existing artifact inventory

There were **no project-authored PNG/JPG figures, screenshots, notebooks, saved training-loss logs or browser recordings** outside dependency/cache folders. Saved checkpoint: `model/best_model.pt`; no associated run metadata. Saved model results: residual Parquet, four-decision JSON and four alert JSONs described above. `simulation/temp.rpt` is an existing EPANET 2.2 run report (18 nodes, 24 pipes, zero valves); it is not a GNN evaluation log. Inspection-generated figures and logs are indexed separately. No expected future accuracy value is supplied.

## 5. PRESENTATION CONTENT

Use the following exact rubric sections. Every slide below has three concise points plus evidence and a visual suggestion. “Objective” describes intent; it does not assert completion. “Missing” means supporting evidence was not found. Existing visuals refer to evidence files now provided, not hypothetical screenshots. Avoid filling missing evidence with invented charts or success rates.

### Phase 1

#### Problem Definition

**P1-PD1 — Finding a Leak with Incomplete Network Visibility**

- Operators need a shortlist of locations to inspect.
- Sparse sensors leave some node conditions unknown.
- Our experiment models this through observation masks on a pipe graph.

Evidence: `model/train.py:68–85`, `anomaly/anomaly_detection.py:64–81`; audience inferred from `agent/rules.py:41–52`. Visual: `network_topology.png`. Missing: field interviews and measured operational response times.

**P1-PD2 — Detection and Localization Are Different Problems**

- Reconstructing pressure is a regression task.
- Ranking junctions is a separate residual-analysis step.
- A candidate shortlist does not confirm an exact leaking pipe.

Evidence: `model/model.py:5–14`, `anomaly/anomaly_detection.py:64–81`; `localization_check.txt`. Visual: `cached_leak4_ranking.png`, explicitly captioned as saved-prediction replay.

**P1-PD3 — Service Disruption Constrains Isolation**

- Cutting off a suspected location can also disconnect other junctions.
- The prototype calculates the affected junction percentage.
- Plans above 25% disruption are held for manual verification.

Evidence: `anomaly/valve_isolation.py:71–107`, `agent/rules.py:27–39`; `isolation_check.json`. Visual: `network_topology.png`, annotate from actual P5 versus P1/P10 cut results. Missing: real valve positions and population/demand-weighted disruption.

**P1-PD4 — Synthetic Experiments Leave a Validation Gap**

- Included hydraulics and event labels are generated by simulation.
- No measured Bengaluru leak dataset is bundled.
- Data alignment and event timing must be corrected before performance claims.

Evidence: `simulation/simulate.py:9–95`, `simulation_reproduction.json`, §6 research. Visual: `fresh_simulation_leak4.png`. Missing: utility sensor data and verified repair labels.

#### Objectives

**P1-O1 — Build a Reproducible Hydraulic Testbed**

- Objective: represent sources, junctions and pipes as a network.
- Implemented: 17-node base network and five saved scenarios.
- Remaining: fix export alignment and make leak timing physically effective.

Evidence: `build_network.py:20–85`, `scenario_summary.csv`, `simulation_reproduction.json`. Visual: `network_topology.png`.

**P1-O2 — Estimate Hidden Hydraulic Conditions**

- Objective: infer pressure, demand and head from partial observations.
- Implemented: two-layer GraphSAGE with masked-node regression.
- Remaining: stable masks, corrected targets and reproducible checkpoint evaluation.

Evidence: `model/model.py:5–14`, `model/train.py:51–101`, `dataset.py:132–138`. Visual: table from `cached_prediction_metrics.csv`; state no fresh GNN inference.

**P1-O3 — Produce an Honest Inspection Shortlist**

- Objective: rank suspicious existing junctions against normal behavior.
- Implemented: pressure/head residual z-scores and top-three candidates.
- Remaining: measured-sensor-compatible residuals and independent false-alarm testing.

Evidence: `anomaly/anomaly_detection.py:15–81`, `anomaly/inference.py:123–128`. Visual: `cached_leak4_ranking.png`.

**P1-O4 — Support Operators with Reviewable Actions**

- Objective: connect candidate location, disruption and an operator message.
- Implemented: graph-cut suggestions, deterministic alerts and dashboard replay.
- Remaining: correct map identities, actual valve inventory and field validation.

Evidence: `anomaly/pipeline.py:26–62`, `agent/rules.py:41–61`, `App.jsx:81–147`. Visual: selected text from `agent_dry_run.txt` alongside `network_topology.png`. Missing: verified browser screenshot and operator usability assessment.

#### Methodology

**P1-M1 — From Network Simulation to Graph Samples**

- Build/read the network with WNTR and solve hydraulics with EPANET.
- Export topology, telemetry and scenario metadata to Parquet/CSV.
- Normalize training features and mask observed versus hidden nodes.

Evidence: `simulate.py:87–111`, `export.py:184–219`, `model/train.py:40–46,68–79`. Visual: `network_topology.png`; build a clearly labelled process diagram from §2, not a fabricated result image.

**P1-M2 — From Reconstruction to Decision Support**

- GraphSAGE predicts pressure, demand and head at graph nodes.
- Normal residual baselines produce candidate junction rankings.
- Graph cuts and rules turn the primary candidate into an alert or manual hold.

Evidence: `model.py:5–14`, `anomaly_detection.py:23–81`, `pipeline.py:26–62`, `agent/rules.py:27–61`. Visual: `cached_leak4_ranking.png` and an excerpt from `existing_leak4_alert.json`. Limitation: hidden-node true residuals are simulator-only references.

### Phase 2

#### Project Execution

**P2-PE1 — Methodology Adherence: The Five Implemented Tracks**

- Simulation, reconstruction, anomaly analysis, alerting and replay UI exist.
- Data contracts connect files across these tracks.
- Integration is offline; current UI status still depends on scenario truth.

Evidence: directory/module table in §2; `adapter.py:19–42,311–319`. Visual: §2 data-flow diagram recreated as an architecture graphic. Missing: live ingestion demonstration.

**P2-PE2 — Progress Demonstrated by Inspection Runs**

- Normal and leak_4 hydraulic examples execute through EPANET 2.2.
- Existing validator and all four alert tests pass.
- Cached decisions and deterministic alerts replay successfully.

Evidence: `simulation_reproduction.json`, `validation.txt`, `agent_tests.txt`, `pipeline_replay.txt`. Visual: short real terminal excerpts; do not use a “model successfully reproduced” caption.

**P2-PE3 — Schedule: Compressed MVP and Remaining Gates**

- Repository scope specifies a two-day MVP.
- Current artifacts demonstrate implementation across all five tracks.
- Proposed next blocks: data repair, reevaluation, then evidence capture and measured-data pilot.

Evidence: `AGENTS.md` scope and current artifact inventory; proposed order in §7. Visual: create a schedule labelled **proposed**, using these blocks. Missing: approved original Gantt chart, actual task durations, team ownership and verified phase completion dates; do not invent them.

**P2-PE4 — Implementation Quality: What Passed and What Failed**

- Four alert tests verify parsing, rules and deterministic formatting.
- Existing validation misses node-order and ineffective leak-window defects.
- Correctness checks must precede retraining and performance claims.

Evidence: `agent/test_agent.py:55–92`, `validation.txt`, `simulation_reproduction.json`. Visual: `node_order_diagnostic.csv` as a three-row before/correct table and `fresh_simulation_leak4.png`.

#### Tools & Techniques

**P2-TT1 — WNTR and EPANET: Hydraulic Generation**

- WNTR provides model construction, INP I/O and scenario manipulation.
- EPANET 2.2 solves pressure-dependent hydraulics with Hazen–Williams.
- Solver telemetry is synthetic; source timing controls need correction.

Evidence: `build_network.py:20–30,89–92`, `simulate.py:68–95`, `fresh_epanet_report.txt`. Visual: `network_topology.png` plus a small solver report excerpt. Selection rationale: convenient hydraulic-model API and established solver, an engineering interpretation rather than a documented team selection study.

**P2-TT2 — Parquet and PyG: The Data Bridge**

- One static topology table accompanies each scenario's dynamic tables.
- Each timestamp becomes one PyG graph.
- Index/name alignment is essential when joining solver results to graph nodes.

Evidence: `export.py:14–68,95–104`, `model/dataset.py:88–113`; `data_inventory.json`. Visual: `scenario_summary.csv` and `node_order_diagnostic.csv`. Selection rationale: tabular storage and graph batching fit the implemented interfaces; no benchmark against alternate formats exists.

**P2-TT3 — GraphSAGE and Weighted Regression**

- Two neighborhood-aggregation layers map ten inputs to three outputs.
- Training uses Adam and loss on hidden nodes.
- Inverse target variance balances different numerical scales; pipe attributes are unused.

Evidence: `model/model.py:5–14`, `model/train.py:51–86`. Visual: model schematic “10 → 64 → 3” derived from code; metrics table from `cached_prediction_metrics.csv`. Missing: saved loss curve and controlled ablation proving improvement.

**P2-TT4 — Z-Scores, Graph Cuts and Web Integration**

- Normal residual distributions calibrate per-node rankings.
- NetworkX edge cuts estimate a candidate isolation boundary.
- FastAPI serves saved results to React; rules format operator actions.

Evidence: `anomaly_detection.py:23–81`, `valve_isolation.py:28–107`, `main.py:25–85`, `App.jsx:21–75`. Visual: `cached_leak4_ranking.png`, plus a deterministic alert excerpt. Missing: tested HTTP/browser integration and real actuator data.

#### Partial Results

**P2-PR1 — Reconstruction Results Available in Saved Predictions**

- Held-out leak_4 hidden-node pressure MAE: 29.23 m.
- Demand MAE: 0.00907 m³/s; head MAE: 29.25 m.
- Arithmetic was reproduced from saved predictions; GNN inference was not rerun.

Evidence: `cached_prediction_metrics.csv`, §4. Visual: three-row metrics table, with units kept separate. Caveat: current targets contain identified alignment defects; historical AGENTS.md numbers are another unverified run.

**P2-PR2 — Localization Shortlists Help, but Primary Picks Are Weak**

- Across four saved leak cases, the primary endpoint hit is 1/4.
- Top-three shortlist contains an adjacent true junction in 4/4 cases.
- Held-out leak_4 chooses J6 incorrectly; manual verification remains necessary.

Evidence: `localization_check.txt`, `existing_pipeline_output.json`. Visual: `cached_leak4_ranking.png`. Explain denominator: three training cases plus one held-out case, offline and synthetic; this is not 100% field detection accuracy.

## 6. REAL-DATA ADAPTATION

### What compatible measured data must contain for this implementation

A directly compatible hydraulic reconstruction dataset needs an identified **network graph** (stable node/pipe IDs, endpoints, coordinates in a known coordinate system, elevations and node types) and aligned timestamped node pressure, demand/outflow and head in consistent SI units. Head can be derived from measured pressure head plus known elevation for junctions; it is not an independent measurement in that case. Pipe diameter/length/roughness/valve placement remain useful for simulation/isolation, though the current GNN ignores edge attributes. Sources and boundary operating conditions must be known.

Every record needs a reliable sensor-to-node/link mapping, timestamps/timezone, sampling interval, calibration/quality/missing flags and provenance. Fixed sensor measurements should be aligned/resampled to 300 s if using the current pipeline. Real sparse data will not contain complete true values at hidden nodes: training/evaluation need availability masks and an explicitly limited supervised target set, or a new objective. Do not fill missing demand/head/pressure with invented measurements. Current node reshaping cannot safely ingest incomplete rows as-is.

Actual leak evaluation additionally needs verified pipe/location and event/repair times, known normal reference periods, uncertainty about onset, and event-disjoint or chronologically separated train/calibration/test periods. Repair time does not automatically reveal leak onset. For real isolation suggestions, obtain actual valve positions/operability and service consequences. Utility totals, water-quality readings or geospatial pipe maps alone cannot supply these labels.

### Verified research findings and access limits

Research was performed online during this inspection. No external dataset was downloaded or used for results. **No compatible publicly downloadable Indian/Bengaluru leak-labelled hydraulic sensor dataset was verified in this search.** This is a search finding, not proof none exists.

| Candidate and exact URL | Classification / compatibility | Access, licensing and uncertainty |
|---|---|---|
| [OpenCity BWSSB Water Supply Lines Map of Bengaluru](https://data.opencity.in/dataset/bwssb-water-supply-lines-map-of-bengaluru) | **Infrastructure/context**: catalog describes PDF/KML water lines and diameters. Potential basis for a local map, not a calibrated hydraulic graph or leak-labelled telemetry | Catalog search result and a publisher's release announcement identify this URL; direct dataset page returned **403** during inspection. Individual resource access and license were **not verified**. Do not assume public-domain rights or complete engineering attributes |
| [ARTPARK data catalogue](https://health.artpark.ai/data/) | Lists Bengaluru City water-supply KML geometry with pipelines/valves, owned/sourced to OpenCity; corroborates a mapping lead, not measurements | Catalogue is accessible; underlying OpenCity resource permissions and actual valve coverage still require checking |
| [OpenCity BWSSB Data](https://data.opencity.in/dataset/bwssb-data) | **Local context**: consumption categories, supply coverage, population/supply requirements and utility summary CSVs | Search-indexed catalog lists **No License Provided**; direct page returned 403. No node pressure/flow leak labels identified; unsuitable as leak-detection ground truth |
| [JICA BWSSB field survey appendix](https://openjicareport.jica.go.jp/pdf/1000057105_02.pdf) | **Evidence measurements exist internally**, not a public measurement dataset: describes DMA flow/pressure monitoring and SCADA storage | Public report describes utility monitoring, but does not provide a downloadable aligned leak-labelled sensor table. Data access would require utility collaboration; no reuse license for raw telemetry established |
| [National Water Data Portal catalog](https://nwdp.nwic.gov.in/dataset/) | **Hydrology/context**, not compatible municipal pipe-leak labels: includes reservoir, groundwater and weather observations | Portal access does not imply a relevant leak dataset. No hydraulic node mapping/repair-label bundle was verified. Check the license of any chosen resource individually |
| [KIOS Leakage Repairs Dataset](https://github.com/KIOS-Research/Leakage-Repairs-Dataset) and [data tree](https://github.com/KIOS-Research/Leakage-Repairs-Dataset/tree/main/data) | **Actual operational measured data, non-Indian**: repository describes Cyprus DMA 5-minute inlet flows paired with verified repair logs; closer to real leakage evidence than simulated benchmarks | Public repository; README explicitly states **CC BY 4.0 for dataset**. Data tree has `raw_flow_data`, `processed_flow_data`, `processed_reports_data`; no bundle was downloaded/parsed. Exact file schemas, event coverage and a matching full hydraulic topology remain unverified. Reuse rights for code should be checked separately; no separate software-license file was visible |
| [Aghashahi–Sela–Banks experimental testbed data](https://data.mendeley.com/datasets/tbrnp6vrnj/1), DOI 10.17632/tbrnp6vrnj.1 | **Physically measured controlled experiments**, non-Indian: 47 m PVC testbed; 280 signals; induced leak/no-leak conditions; dynamic pressure, vibration and hydrophone signals | Publisher states **CC BY 4.0**, CSV for accelerometer/dynamic-pressure data and RAW hydrophone data. Public download listing, not downloaded here. High-frequency signals and testbed layout do not match the current graph/regression input; useful for a separate real-measurement demonstration, not immediate GNN transfer |
| [BattLeDIM dataset](https://zenodo.org/records/4017659), [dataset README](https://zenodo.org/records/4017659/files/README.txt?download=1), [generator/scoring project](https://github.com/KIOS-Research/BattLeDIM) | **Synthetic hydraulic benchmark** with SCADA-like files, L-Town model, sensor mappings and leak configuration. `_Real.inp` means generator/reference parameters, not proof of physically measured telemetry | Public Zenodo files, including a 22.6 MB pressure CSV and INP; archive total about 550 MB. Generator/scoring code **EUPL-1.2**. Zenodo rendered license field was blank in inspection, so verify dataset license from record metadata before reuse. Useful larger benchmark, **does not satisfy a measured-data requirement** |
| [LeakDB project](https://github.com/KIOS-Research/LeakDB) and [benchmark description](https://waterfutures.github.io/WaterBenchmarkHub/benchmarks/KIOS-LeakDB.html) | **Synthetic benchmark**: generated leak scenarios on Net1/Hanoi, with pressures, demands, flows and event labels | Public project **EUPL-1.2**; dataset linked from project separately, dataset license not independently verified here. Better synthetic diversity, not Indian measurements. Indian researchers using LeakDB does not make it Indian measured utility data |

The OpenCity map release is documented by its contributor in the [DataMeet release announcement](https://www.mail-archive.com/datameet%40googlegroups.com/msg08275.html); this establishes the link and conversion context, not sensor data or a verified license. Relevant Indian research also uses synthetic benchmarks: the [BITS Pilani study](https://doi.org/10.1080/09715010.2022.2134742) explicitly evaluates LeakDB/Net1/Hanoi. Do not borrow its accuracy figures for this project.

### Smallest useful extension in a few hours

**Recommended measured-data pilot: one Cyprus DMA flow series with its corresponding repair log, as a separately labelled real-data evidence panel.** This keeps the domain relevant while avoiding a false claim that the existing 17-node GNN transfers without changes. The publisher supplies operational inlet flows and repair records under CC BY 4.0; the actual schemas/files must first be checked. This is a recommendation inferred from the repository description, not an already completed import. [Publisher repository](https://github.com/KIOS-Research/Leakage-Repairs-Dataset).

Proposed 2–4-hour scope, conditional on accessible usable files:

1. Spend 30–45 minutes verifying one DMA's data files, license attribution, flow units, timezone, repair timestamps and missingness. Record exact source URLs/hashes. Stop making evaluation claims if a matching repair record cannot be established.
2. Spend 45–75 minutes parsing one series with pandas, plotting flow around one repair and an appropriate reference period. Preserve original samples and clearly mark gaps. A repair-associated change is observational evidence, not a measured leak-onset time.
3. Spend 45–75 minutes implementing a simple time-of-day/rolling baseline calibrated on an earlier period, then reporting an anomaly trace and event timing uncertainty. Do not train the current GNN on invented demand/head/topology.
4. Use remaining time for one truthful slide or optional separate dashboard tab: **“Measured operational flow pilot — Cyprus, external data; existing GNN not evaluated.”** If no held-out labelled event is available, present a data-quality/integration demonstration without accuracy.

Dependencies: a small public data download, pandas/Matplotlib already available, column/unit inspection, matching area IDs, usable normal reference, correct attribution. Uncertainty: repair logs can include multiple jobs or uncertain event onset; without topology/pressure this validates DMA flow exploration, not pipe localization or valve recommendations. A larger multi-month event evaluation is beyond the minimum pilot.

**If Indian locality is mandatory immediately:** add one attributed Bengaluru infrastructure map/context slide after verifying OpenCity access and rights, with the explicit caption **“Real mapped infrastructure; no measured leak validation.”** A surveyed map plus newly simulated telemetry remains a simulation experiment. Converting a small map section to a hydraulic model requires node snapping, elevations, demand/boundary assumptions, lengths/diameters and calibration; a few hours may support a clearly provisional geometry import, not a validated BWSSB twin.

**Best local measured-data route, with uncertain access:** request an authorized anonymized DMA dataset from BWSSB or a campus utility containing pressure/flow, sensor map, operating schedule and repair records. An existing calibrated campus rig with supervised valve-opening experiments could provide measured leak/no-leak data, but only if equipment, permission and calibration already exist. Do not promise hardware collection within hours without them.

### Specific code changes recommended — not implemented

1. In `simulation/export.py`, reindex every results table by graph node/link **names** before reading values; persist canonical `node_id`/`link_id` mappings in the graph export. Add round-trip checks for reservoir, tank and inserted node at multiple times.
2. In `simulation/simulate.py`, choose one supported timed-leak method: verify WNTRSimulator leak controls or implement EPANET-compatible time-dependent emitter control through a supported approach. Prove zero pre/post-window discharge, positive active discharge and pressure response before regenerating all scenarios.
3. Export actual leak discharge and tag **both** split halves by explicit link IDs. Agree on one interval convention. Preserve raw signed hydraulic values separately from display clipping. Replace the “mass balance” variation check with actual conservation checks.
4. Introduce a dataset manifest containing source type, units, stable mappings, timezone, sensor availability, labels/uncertainty and license. Add measured-data readers with missing-feature masks; stop assuming complete T×N rows or 17/18 nodes.
5. Save normalization, feature schema, random/PyTorch seeds, observation masks, training version and metrics beside the checkpoint. Make test/calibration masks stable and share them with the dashboard. Reevaluate only after regenerated data and retraining.
6. Redesign the anomaly signal for deployment: observed sensor residuals against an independently calibrated normal model, or another signal computable without hidden truth. Use separate leak-free calibration and chronological/event-held-out evaluation, including normal false-alarm checks and detection delays.
7. Replace hardcoded source/junction IDs and dashboard sensor/name arrays with manifest mappings. Show simulation truth, algorithm candidates and measured observations as explicit separate data sources; do not infer detected status from metadata.
8. Use actual valve placement/costs and protected weighted source attachments in isolation analysis; verify physical-source disconnection after proposed closures. Require localization verification independently of low disruption. Run hydraulic service checks before interpreting recommendations operationally.
9. If adding the suggested real-flow pilot, implement a **separate** DMA-series reader/baseline/view; do not silently feed DMA inlet flow into node demand or substitute acoustic waveforms for static hydraulic pressure.

## 7. IMMEDIATE NEXT STEPS

Ranked before Phase 2 evaluation:

1. **Correct the presentation now.** Use the MVP/simulation description; distinguish historical metrics, cached replays and fresh checks. Remove claims of live leak detection, field accuracy, physics-informed training, real valve control or completed Indian-data integration. Use the actual shortlist outcome and known defects as partial results.
2. **Repair the data foundation in the next implementation pass.** Named-column export, timed physical discharge, real leak-demand export and both half-pipe labels are prerequisites to trusting subsequent plots or training results. Preserve the inspected data as an archived baseline and regenerate into a new version.
3. **Align identities and sensors.** One canonical mapping for simulation, GNN, residuals, alerts and dashboard. Fix display R1/T1/J indices before showing named nodes to evaluators. Recheck loss estimates using the correctly named leak node.
4. **Reproduce one coherent model/evaluation run.** Stable seed/masks and run metadata; corrected training data; training-only stats; independent validation/calibration. Report per-target MAE/RMSE against naive baselines on the same hidden mask, plus held-out-event localization and false alarms. Do not mix the historical and cached metric tables.
5. **Complete a modest measured-data extension.** Prefer the conditional DMA flow/repair pilot above; add Bengaluru context separately with verified access/attribution. Ask for authorized local telemetry in parallel, without promising delivery.
6. **Capture a browser demo and verify transport integration.** Launch backend with the package command in §4, install platform-native frontend dependencies, inspect `/docs`, then scenario/timeline/alert interactions. Record known truth overlays distinctly from inferred candidates.
7. **Document project management and provenance.** Confirm title, team roles, actual dates, task completion evidence, reused code/license obligations and phase rubrics. Avoid inventing a retrospective schedule.

### Most useful evidence to capture

Already available in this evidence bundle:

- `network_topology.png`: correct base-node identities from the graph mapping; synthetic network overview.
- `fresh_simulation_leak4.png`: genuine EPANET rerun showing pre-window hydraulic differences; use as a defect/validation finding.
- `node_order_diagnostic.csv`: three-row alignment diagnostic; useful as an implementation-quality table.
- `cached_leak4_ranking.png`: honest shortlist with false primary; saved predictions, not fresh GNN output.
- `included_leak4_timeseries.png`: included-table values and zero leak-demand export; label node_idx 17 carefully because it actually contains tank telemetry in leak scenarios.
- `agent_tests.txt` and `agent_dry_run.txt`: real passing tests and deterministic alert behavior.

Capture later, after fixes, and label the new dataset/run version:

- Dashboard normal scenario, corrected source/junction labels and shared sensor set.
- Leak_4 at 10:00 with simulation truth P18 shown separately from inferred candidates.
- High-disruption J2/J7 manual-hold example, and explicit reliability warning.
- True leak-node pressure/discharge before, during and after the event.
- Corrected prediction-versus-target curves and target-specific error distributions under a saved fixed mask.
- Real-data pilot flow/repair plot with source, units and event uncertainty in the caption.

No existing browser screenshot is supplied; this handoff deliberately does not fabricate one.

### Questions the repository cannot answer

- What final project title and team-member ownership should the institution use?
- What were the actual Phase 1/2 dates, approved objectives and completed task schedule?
- Which exact run produced `best_model.pt`, the cached residuals and historical AGENTS.md metrics? Were they generated from the same data/code revision?
- Which seeds, masks and normalization values were used for the original checkpoint?
- What is the provenance of the old `network.json` and the absent `anomaly/NOTES.md`?
- Was any earlier simulator version intentionally responsible for the emitter/label behavior?
- Which external code was reused, under which permissions, and what license applies to this project?
- Were the `llm_used=true` outputs actually generated successfully, and where are the missing briefing/API records? No credentials are needed in the presentation.
- Is there utility/campus permission, calibrated equipment or access to measured Indian telemetry and repair labels?
- Are physical valve positions known, and who would review operational recommendations?

### Upload guidance for the next ChatGPT conversation

Upload **this `PROJECT_HANDOFF.md` first**, then `PRESENTATION_EVIDENCE/EVIDENCE_INDEX.md` and the four PNG figures. For detailed result slides, also upload `scenario_summary.csv`, `cached_prediction_metrics.csv`, `node_order_diagnostic.csv`, `localization_check.txt`, `simulation_reproduction.json`, `agent_tests.txt` and `existing_leak4_alert.json`. The report contains the needed code and research interpretation; another conversation does not need the whole repository, virtual environments, node_modules, credential directories or checkpoint to draft accurate slides.

Suggested instruction to that conversation: “Build Phase 1 and Phase 2 slides using the exact rubric sections in §5. Treat this inspection as authoritative over earlier provisional slides. Separate implementation, verified execution, cached results, historical claims, known defects and proposed work. Preserve the caveats on synthetic data, sparse hidden truth, wrong primary localization, data alignment and leak timing. Do not invent screenshots, accuracy or completed real-data integration.”
