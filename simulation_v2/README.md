# Repaired synthetic simulation study

See repository-root `FINAL_HANDOFF.md` for completed results and demonstration steps. This directory is isolated from recorded campus inputs, the old checkpoint and legacy synthetic data.

- `repair_and_validate.py`, `data/`, `check_saved.py`: original five-scenario repair demonstration; named exports and native WNTR timed leak controls.
- `study.py`, `study/`: seed 20261216, 41 whole scenarios (28 training, 5 calibration, 8 test), fixed base graph, six sensor observations. Evaluation-only truth is in a separate directory. Leak-pipe IDs are disjoint between splits.
- `sensor_inference.py`: strict sensor-pressure packet input boundary, reference/feature transform, graph-distance baseline and GNN inference.
- `run_study.py`: baseline first; supervised localization adaptation of the existing two-layer `model/model.py` GraphSAGE network. New head/objective, not the original reconstruction checkpoint.
- `results/`: trained checkpoint, training history, train-only reference, calibration threshold, predictions, tables, comparison figure, hashes and status.
- `predict_packet.py`: standalone inference without reading scenario manifests or evaluation labels.
- `test_study.py`: input boundary, complete split, timing, same-test/gate and hidden-feature checks.

The successful GNN run used CPU PyTorch and PyG in `.venv-simulation`. The dashboard does not need these packages: it replays saved JSON using its existing lightweight environment. Portable pinned versions are in `study-requirements-lock.txt`; local wheel-file references have been converted to package/version pins. This optional environment is separate from the lightweight dashboard environment.

## Reproduce in a separate experiment checkout

Run from repository root. These commands regenerate study artifacts; preserve `results/` first if you want to retain the current run.

```sh
env PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR=/tmp/sih-v2-matplotlib .venv-simulation/bin/python simulation_v2/study.py
env PYTHONDONTWRITEBYTECODE=1 .venv-simulation/bin/python simulation_v2/run_study.py
env MPLCONFIGDIR=/tmp/sih-v2-matplotlib .venv-simulation/bin/python simulation_v2/report_results.py
.venv-simulation/bin/python -m pytest simulation_v2/test_study.py -q
```

`study.py` resumes exact-spec cached scenarios and records observation hashes. Removing its generated `study/` directory requires deliberate archival first; there is no need to regenerate to demonstrate the app.

`run_study.py --baseline-only` retains a functional baseline without Torch/PyG, but overwrites current combined result/status files with a baseline-only study. Do not use it just to launch the app.

Standalone prediction (no truth or split labels read):

```sh
.venv-simulation/bin/python simulation_v2/predict_packet.py --input simulation_v2/study/observations/test_P18_0.parquet --method baseline --output /tmp/sih-baseline-predictions.csv
.venv-simulation/bin/python simulation_v2/predict_packet.py --input simulation_v2/study/observations/test_P18_0.parquet --method gnn --output /tmp/sih-gnn-predictions.csv
```

## Recreate training environment if missing

```sh
python3.11 -m venv .venv-simulation
.venv-simulation/bin/python -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.15.0+cpu
.venv-simulation/bin/python -m pip install --extra-index-url https://download.pytorch.org/whl/cpu -r simulation_v2/study-requirements-lock.txt
```

Network/package availability is required. Unpinned tqdm/xxhash resolution and uv downloads failed on this host; verified direct PyPI wheels and explicit pins completed setup. `audit_evidence/final/dependency_wheel_manifest.json` records the fallback dependency wheel URLs/hashes. No dependency setup is needed for the saved dashboard demo.

This is **WNTRSimulator 1.5.0**, not an EPANET timed-emitter repair. Small negative raw pressure from solver tolerance is preserved in initial repair exports. No campus hydraulic graph, field accuracy, valve actuation or confirmed leak labels are asserted.
