# JalRakshak: AI-Based Pipeline Monitoring and Leak Localisation

Current scope: recorded-data mode provides water-consumption monitoring, anomaly flags, persistence review and source tracing using attributed IIIT Bangalore meter histories. Simulation mode provides hydraulic simulation and experimental leak-localisation evaluation on synthetic data. Controlled-persistence mode uses generated examples demonstrating event rules. Assigned alignment: **SDG 9 — Industry, Innovation and Infrastructure**.

The upgraded recorded-data demo is preserved and remains the default view at **http://127.0.0.1:8765**. The repaired simulation study is now complete: a sensor-only baseline and a trained GraphSAGE localization head were evaluated on identical held-out scenarios. **The GNN did not improve localization over the baseline.** Both results, including failures, are shown in a separate simulated-network view. Controlled persistence examples are a third, explicitly generated mode.

## Launch, preserve and restore

From Bash or fish:

```sh
cd /home/likithshashidhar/Downloads/SIH-2026-BACKUP
bengaluru_integration/.venv/bin/python -m uvicorn bengaluru_integration.dashboard.backend.main:app --host 127.0.0.1 --port 8765
```

Keep the terminal open. Ctrl+C stops this server. If the URL already works, use it instead of starting a duplicate. Refresh previously open tabs. One lightweight FastAPI process serves the compiled React build and APIs; no Vite, WNTR, Torch, internet connection or training is needed for saved-result playback.

The version immediately before this simulation study is archived in `preserved_recorded_demo/upgraded-demo-before-simulation.tar.gz`, with its `.sha256` checksum file. The earlier pre-visual version is also preserved. Extract to a separate folder before selectively restoring files. The repository had extensive pre-existing modified/untracked files; no reset or cleanup was performed.

All four recorded dataset files match the archived bytes, including after controlled experiments. `audit_evidence/final/recorded_data_preserved.json` records hashes. Original simulation/model source, old checkpoint, old residual cache, fallback and pristine upstream inputs remain preserved. New GNN weights live only in `simulation_v2/results/`.

## 1. Reproducible repaired scenarios

`simulation_v2/study.py` generated **41 scenarios** from the bundled synthetic network, using seed **20261216**:

| Split | Normal scenarios | Leak scenarios | Total |
|---|---:|---:|---:|
| Training | 4 | 24 | 28 |
| Calibration | 2 | 3 | 5 |
| Held-out test | 2 | 6 | 8 |

Training leak pipes: P2, P3, P5, P6, P8, P9, P10, P12, P13, P15, P17, P23, with two parameterized scenarios each. Calibration: P4, P11, P20. Held-out: **P7, P14, P18, P19, P21, P22**. Whole scenarios and pipe identities are disjoint between splits; timesteps are not shuffled across splits. This is a single fixed network, not a held-out-network study.

Every scenario has 289 reports over 24 hours, at 300-second intervals. Per-scenario demand multipliers are drawn uniformly from 0.9–1.1; leak areas from 0.0015–0.0045 m²; starts from 4/6/8 hours and durations from 6/8/10 hours. Six simulated pressure sensors receive seeded independent Gaussian noise with standard deviation **0.15 m**. All parameters, seeds, observation hashes, network hash and solver versions are saved in `simulation_v2/study/manifest.json` and `results/scenario_inventory.csv`.

Solver: **WNTRSimulator 1.5.0, not EPANET**. Native timed leak controls replace the old constant emitter. Named telemetry selection prevents positional node misalignment. Every generated leak scenario passed assertions for **exactly zero discharge before start and at/after end**, and positive discharge during every active report. The leak interval is [start,end). The earlier five-scenario full export additionally passed named round trips and junction conservation checks; its detailed outputs remain under `simulation_v2/data/` and `saved_validation.json`.

The inference graph is always the original **17 base nodes and 23 pipes**. It never contains the added orifice node or split edges. The six pressure sensors are **J2, J5, J7, J9, J12, J14**. No campus readings are assigned to these synthetic nodes.

## 2. Inference boundary and leakage prevention

`simulation_v2/sensor_inference.py` accepts only:

- A fixed known base graph with coordinates, elevation, node types and connectivity.
- A packet with exactly `timestep`, `sensor_id`, `pressure_m` for the declared six sensors.
- Fitted training reference/statistics and, for GNN, saved model weights.

Extra columns such as hidden pressure, leak demand, injected-node flag, true pipe, scenario ID or leak timing are rejected. Unlisted sensor IDs, duplicate identities and incomplete/nonfinite packets are rejected. Hidden nodes receive **zero dynamic features and observation flag 0**. There are no hidden demand/head/pressure inputs.

Normal expected pressures and scales come exclusively from the four training-normal scenarios. The detection threshold comes exclusively from the two calibration-normal scenarios. Labels in `study/truth/` are read for supervised training/calibration targets and **after prediction** by the evaluator; they are not arguments to inference functions.

`predict_packet.py` provides standalone baseline/GNN prediction without reading the scenario manifest or evaluation labels. Its 289 predictions for each method matched saved replay predictions exactly. Tests verify packet rejection, hidden-feature masking, fixed graph identity, complete disjoint splits and identical held-out/gating conditions.

## 3. Methods and training

**Simple baseline:** compute positive standardized sensor pressure deficits relative to training-normal expected pressure at that clock time. A junction receives the sum of sensor deficits weighted by **1/(1 + shortest-path hop distance)** to each sensor. No leak labels train this baseline. It is a simple graph heuristic, not hydraulic inversion.

**GNN:** reuse the repository's `model/model.py` two-layer GraphSAGE architecture, adapted to a **one-output-per-node localization head**: SAGEConv(10,64), ReLU, SAGEConv(64,1). This is a new supervised localization objective and checkpoint, **not** the old three-target reconstruction checkpoint or the invalid hidden-truth residual method.

Ten node features comprise six normalized static features, three dynamic features present only at observed sensors (scaled measured pressure, standardized deficit, scaled expected pressure) and the observation flag. The fixed graph is bidirectional for message passing. Training uses soft-target cross entropy over 15 candidate base junctions, uniformly assigning target probability to the true pipe's junction endpoints. Targets are supervision, not inputs. Training/calibration use active labelled frames subsampled every third report; test evaluation uses all reports.

CPU run: seed 20261216; Adam, learning rate 0.003, weight decay 1e-4; batch size 64; maximum 120 epochs; patience 18; **25 epochs executed, best epoch 7**, selected by calibration-leak loss. **736 training graphs, 112 calibration graphs**. No test score selected the checkpoint or hyperparameters. `results/training.json` contains the complete history. A repeat run in a temporary output directory reproduced **exact checkpoint tensors and training history**, without overwriting canonical results.

Both methods use the same detection gate: maximum positive standardized sensor deficit strictly greater than the higher 99.5th percentile of calibration-normal scores, threshold **1.0948220951**. The GNN is a localizer behind this common gate, not an independently evaluated detector.

## 4. Held-out comparison and failures

A localization hit means that a predicted junction is adjacent to the injected pipe. **It does not mean exact pipe identification.** Scenario ranking averages per-frame candidate scores over all detector-flagged frames in the entire scenario, without using the true active window. No flags means no shortlist. This ranking is retrospective; the UI explicitly distinguishes it from current-sample candidates.

| Method | Held-out leak cases | Adjacent-node top-1 | Adjacent-node top-3 | Active-window detection | Normal cases with flags | Normal flagged samples |
|---|---:|---:|---:|---:|---:|---:|
| Sensor baseline | 6 | **2/6** | **5/6** | 6/6 | 1/2 | 4/578 |
| GraphSAGE head | 6 | **2/6** | **3/6** | 6/6 | 1/2 | 4/578 |

The two detection columns are identical by construction because the gate is shared. They are not evidence of GNN detection improvement. In simulated normal controls, four of 578 samples were falsely flagged (approximately 0.69%), concentrated in one of just two scenarios. This does not establish a field false-alarm rate.

| Held-out pipe | True adjacent junctions | Baseline top-3 | GNN top-3 | Baseline / GNN top-1 hit |
|---|---|---|---|---|
| P7 | J2, J7 | J9, J7, J12 | J2, J1, J3 | No / Yes |
| P14 | J7, J10 | J9, J12, J7 | J15, J12, J14 | No / No |
| P18 | J12, J9 | J9, J12, J7 | J2, J1, J3 | Yes / No |
| P19 | J10, J13 | J9, J12, J7 | J2, J8, J3 | No / No |
| P21 | J12, J15 | J12, J9, J7 | J15, J12, J14 | Yes / Yes |
| P22 | J13, J14 | J9, J12, J14 | J15, J14, J12 | No / No |

Failures retained:

- The baseline completely misses the adjacent endpoints of P19 in its top-three shortlist.
- GNN top-three misses P14, P18 and P19; it is worse than the baseline on this test set.
- P7's first within-window detection is **40 minutes after injection**; other leak cases flag at the first active report. Delay is measured by the evaluator after prediction. Several cases also have outside-window flags, recorded in the scenario table.
- A normal scenario produces a false candidate shortlist. The UI includes normal controls rather than hiding that result.
- J13 is not a positive training endpoint in this split; this limits the supervised head on held-out locations involving J13. No claim of broad unseen-location generalization is justified.

Complete raw tables: `simulation_v2/results/scenario_results.csv`, `comparison.csv`, `scenario_inventory.csv`. Readable table: `results/RESULT_TABLES.md`; figure: `results/heldout_comparison.png`. Predictions, reference, threshold, checkpoint, status and source hashes are alongside them. These figures supersede older synthetic checkpoint/cache claims for this study only; they say nothing about campus leak accuracy.

## 5. Separate simulation and controlled-persistence modes

Navigation now separates **Recorded campus data**, **Simulated-network evaluation**, **Controlled persistence** and the preserved legacy demo.

The simulation view replays saved sensor-only predictions and shows:

- Declared sensors in cyan and current candidate junctions in amber.
- True injected pipe and adjacent junctions as a distinct dashed magenta **evaluation-only** overlay.
- True injection window separately from detection score/threshold.
- Current-sample candidates separately from the retrospective scenario shortlist.
- Both methods, all eight held-out scenarios, normal controls and the comparison table.

No truth overlay changes inference. The FastAPI runtime reads saved results and does not import Torch/WNTR. The old legacy UI remains labelled with its original defects and is not presented as this repaired study.

Controlled persistence examples are **hand-specified generated rates**, not campus measurements, verified incidents or new model outputs. A declared demonstration threshold of rate >50 L/h creates controlled flags. The exact existing recorded-data `event_runs` rule then requires at least two consecutive valid flags spanning 60 minutes; invalid/unflagged samples and gaps over 120 minutes break a run.

| Controlled experiment | Generated samples | Final qualifying runs |
|---|---:|---:|
| Isolated transient | 3 | 0 |
| Sustained change | 5 | 1 |
| Long gap | 4 | 0 |
| Invalid sample | 4 | 0 |

Prefix-by-prefix results show qualification only after evidence is revealed. Data/results are saved in `audit_evidence/final/controlled_experiments.json` and `controlled_persistence_results.csv`. Original recorded data still has eight isolated statistical flags and zero qualifying persistent runs under this rule. No generated readings are written into recorded Parquets.

## 6. Exact demo clicks

1. Open **http://127.0.0.1:8765**. Default is recorded campus data. Click **Next held-out alert**: A1FD first-floor asset turns orange and the original CSV trace appears. This demonstrates preserved recorded behavior, not leak confirmation.
2. Click **Simulated-network evaluation**. Read the 28/5/8 split and comparison table, including the worse GNN result.
3. Default scenario is **test_P18_0**, method **Sensor-only baseline**. Click **First flagged sample**. Show current candidates J9/J12/J7 beside true P18, adjacent J12/J9. Magenta truth is evaluator-only.
4. Select **GraphSAGE** from **Method**, then **First flagged sample** again. Its J2/J1/J3 candidates are wrong for P18. This is a useful honest failure demonstration.
5. Select **test_P7_0** to compare a case where GNN top-1 succeeds and the baseline top-1 fails. Select **test_P19_0** for a case both methods miss. For **test_normal_1**, point out that a false flag can produce a candidate shortlist.
6. Use **Play simulation**, **Pause simulation**, the timeline slider and **Reset simulation** to inspect current samples. The retrospective shortlist uses all flagged frames and is labelled accordingly.
7. Click **Controlled persistence**. Default **Sustained change** starts with one generated normal sample. Click **Next controlled sample** once: one flag does not qualify. Click again: two valid flags, 60 minutes apart, yield **1 qualifying persistent run**.
8. Switch **Experiment** to isolated transient, long gap and invalid sample; reveal all samples. Each remains at zero qualifying runs. Explain the generated threshold and that recorded histories are unchanged.
9. Return with **Recorded campus data**. Its meter history, freshness, consumption reference, source trace and fixture checklist remain available.

## 7. Validation, screenshots and reproduction

Executed and passed:

- **15 integration tests**, including original/upstream integrity, recorded behavior, asset/reference/persistence logic and new mode separation/control cases.
- **5 simulation study tests**, covering strict input schema, hidden dynamic masking, input-order invariance, complete/disjoint scenario splits, valid injection timing and identical evaluation/gating conditions.
- Production React build; actual HTTP endpoint success and rejection tests.
- Actual Chrome checks of recorded asset/alert trace, baseline and GNN selectors/overlays, scenario switching, playback, all persistence controls and mobile layout without page overflow. No page JavaScript errors.
- Standalone baseline/GNN prediction parity, 289 reports per method.
- Exact seeded GNN training reproducibility in a separate temporary output directory; canonical results unchanged.

Fresh screenshots in `audit_evidence/final/`:

- `recorded_preserved.png`
- `simulation_baseline.png`
- `simulation_gnn.png` — includes the wrong GNN P18 candidates
- `simulation_difficult_case.png`
- `controlled_persistent.png`
- `controlled_invalid_break.png`
- `simulation_mobile.png`

Tests:

```sh
bengaluru_integration/.venv/bin/python -m pytest bengaluru_integration/tests -q
/tmp/sih-simulation-v2-venv/bin/python -m pytest simulation_v2/test_study.py -q
```

To reproduce generation/training/tables with the current isolated environment (these commands rewrite generated study/results; preserve them first):

```sh
env PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR=/tmp/sih-v2-matplotlib /tmp/sih-simulation-v2-venv/bin/python simulation_v2/study.py
env PYTHONDONTWRITEBYTECODE=1 /tmp/sih-simulation-v2-venv/bin/python simulation_v2/run_study.py
env MPLCONFIGDIR=/tmp/sih-v2-matplotlib /tmp/sih-simulation-v2-venv/bin/python simulation_v2/report_results.py
```

`study.py` resumes cached exact-spec scenarios. `run_study.py --baseline-only` can work without Torch/PyG but deliberately replaces combined artifacts with baseline-only results; it is not a launch command. The normal demo needs no regeneration.

Training environment is temporary under `/tmp`; recreate it from `simulation_v2/study-requirements-lock.txt` using the instructions in `simulation_v2/README.md` if needed. CPU Torch 2.15.0+cpu, PyG 2.8.1, Python 3.11.18 were used. Package-manager downloads stalled and unpinned tqdm/xxhash resolution failed; explicitly pinned checksum-verified direct PyPI wheels resolved setup. `pip check` subsequently found no broken requirements. Training/evaluation itself completed successfully. The baseline was saved before the GNN attempt and remains usable independently.

## Remaining limitations and presentation wording

This is a small synthetic study with six test leak scenarios, two test normals and one known network. Demand/sensor noise variation is modest and injections can be strong. No real deployment, subtle-leak sensitivity, calibrated uncertainty, exact-pipe localization, actuator operation or independently measured campus leak accuracy is established. GNN adaptation uses supervised synthetic endpoint labels and a shared baseline detector; it is not a new pressure/head/demand reconstruction benchmark. The qualitative persistent-rule controls do not establish detector sensitivity or real incident duration.

The campus view remains publisher-described recorded meter data with documented locations and CSV traceability. Units/calibration/timezone and data reuse terms retain their earlier uncertainties. Its asset layout is illustrative; its source diagram's dashed lines are wireless links, not verified pipes. The simulation graph is separate and is never used to invent campus connectivity.

Suggested explanation: “We preserve a traceable recorded-meter asset view and add a separate repaired hydraulic simulation study. Six simulated pressure sensors support a simple localization baseline and a GraphSAGE comparison on held-out pipes. The baseline performed better in top-three localization, and we show the failures. Separate generated examples demonstrate how persistence rules distinguish sustained evidence from isolated flags.”

Branding updated 17 December 2026. All four accessible modes use the current JalRakshak title. See [branding change report](BRANDING_UPDATE.md) for changed files, retained historical/internal references and fresh browser evidence. No model or dataset was changed and no training was run.
