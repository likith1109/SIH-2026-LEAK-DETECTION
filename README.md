# JalRakshak: AI-Based Pipeline Monitoring and Leak Localisation

A local research dashboard for recorded water-consumption monitoring, anomaly flags, persistence review and source tracing, with separate hydraulic simulation and experimental leak-localisation evaluation. Assigned alignment: **SDG 9 — Industry, Innovation and Infrastructure**.

## Prerequisites and quick start

Use Linux/macOS or Windows with WSL2, Bash, curl, **Python 3.11** with venv/pip support, **Node.js 20 or 22 with npm**, Git and internet access during setup. No GPU, API token or paid service is needed. Port 8765 must be available. Python 3.11 is required for the optional WNTR study; use it for the dashboard too.

```sh
git clone --branch jalrakshak https://github.com/likith1109/SIH-2026-LEAK-DETECTION.git
cd SIH-2026-LEAK-DETECTION
bash scripts/setup.sh
bash scripts/start.sh
```

Open **http://127.0.0.1:8765**. Keep the terminal open; Ctrl+C stops the server. To use a different port: `PORT=8770 bash scripts/start.sh`.

Setup creates `.venv`, installs the pinned lightweight dashboard dependencies, downloads checksum-verified source inputs directly from their publisher, derives local recorded-data tables, fits the deterministic recorded Isolation Forest baseline, and builds the React frontend using `npm ci`. It does **not** retrain the GNN or regenerate simulation predictions. Initial setup needs network access; subsequent dashboard playback works offline. Source data rights remain with the original authors; downloading from their public repository does not grant redistribution permission.

The equivalent explicit setup commands, from the repository root, are:

```sh
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements-dashboard.txt
.venv/bin/python scripts/download_campus_data.py
mkdir -p bengaluru_integration/evidence
.venv/bin/python bengaluru_integration/tools/audit_iiitb.py
.venv/bin/python bengaluru_integration/tools/evaluate_baseline.py
npm --prefix bengaluru_integration/dashboard/frontend ci --no-audit --no-fund
npm --prefix bengaluru_integration/dashboard/frontend run build
.venv/bin/python -m uvicorn bengaluru_integration.dashboard.backend.main:app --host 127.0.0.1 --port 8765
```

If installation fails, check Python/Node versions and network access. If a source URL disappears or a checksum changes, setup stops rather than silently substituting data. Obtain the pinned files from the publisher or an authorised holder; do not replace recorded readings with generated values.

## Use the three main tabs

1. **Recorded campus data** is the default. Play/pause the source timeline, use **Next held-out alert**, inspect the highlighted meter, choose **Sensor meter**, review the consumption graph and persistence rules, and inspect the exact source record. The campus meter-location view is schematic. Recorded totalizer differences yield interval-average rates in L/h; these are not instantaneous flow or pressure measurements.
2. **Simulated-network evaluation** replays saved hydraulic experiments. Select a held-out scenario and either the sensor-only baseline or GraphSAGE method. Use **First flagged sample**, **Play simulation** and **Reset simulation**. Amber candidates are predictions; the dashed magenta pipe and true injection window are evaluation-only overlays. The retrospective shortlist uses all flagged frames in the scenario.
3. **Controlled persistence** reveals generated samples demonstrating event rules. In “Sustained change”, reveal three samples to obtain a qualifying run. Isolated, gap and invalid-sample cases demonstrate why a flag need not establish persistence. These examples do not alter recorded histories.

**Open preserved synthetic demo** opens the original synthetic scenario dashboard, including graphs, playback and demo alerts. Its known node-mapping and leak-timing limitations remain disclosed; use the repaired simulation tab for the current study. Return using the navigation button.

## Data and model artifacts

**Campus data is intentionally not in this Git repository.** Neither raw upstream CSV/workbook/image files, derived recorded Parquets, row-level evidence, screenshots containing recorded readings nor restore archives are uploaded. Setup obtains upstream files locally from [mukund01001/Water-Management-System-IIITB](https://github.com/mukund01001/Water-Management-System-IIITB/tree/cbc4b650dd343a06b25460386be2633f65994720), pinned commit `cbc4b650dd343a06b25460386be2633f65994720`. The downloader checks every file against [SOURCE_MANIFEST.json](bengaluru_integration/third_party/iiitb/SOURCE_MANIFEST.json). Runtime inputs include `Water_History_*.csv`, the installed-sensors mapping workbook and deployment diagram. It also retrieves the pinned audit inputs required by the source-preservation tests. These remain Git-ignored. Derived outputs are rebuilt locally by our audit and baseline scripts.

**Project-generated synthetic data and saved model artifacts are included:** the legacy synthetic network/telemetry, the repaired simulation study's sensor observations and evaluator-only truth, scenario inventory, baseline/GNN prediction replays, comparison tables, calibration/reference statistics, training history and `simulation_v2/results/gnn_localizer.pt`. The original `model/best_model.pt` and fallback checkpoint are also included. Each checkpoint is roughly 9–10 KiB, so Git LFS and separate model downloads are unnecessary. [ARTIFACTS_SHA256.json](ARTIFACTS_SHA256.json) records hashes for included reproducibility inputs and results. Load only trusted checkpoint files.

The dashboard needs no Torch, PyG or WNTR because it replays saved results. Optional simulation generation/training commands and environment manifests are in [simulation_v2/README.md](simulation_v2/README.md). Rebuilding synthetic results is separate from launching the demonstration and may replace saved outputs; use a separate checkout for experiments.

## Current results and limitations

The repaired synthetic study uses 41 scenarios on one fixed 17-node/23-pipe network, with six pressure sensors: 28 training, five calibration and eight test scenarios. Leak-pipe identities are disjoint between splits. On six held-out leak cases, adjacent-node top-1 was **2/6 for both methods**; top-3 was **5/6 baseline versus 3/6 GNN**. The shared sensor-only detection gate flagged **4/578 normal-control samples**. The GNN did not improve localisation over this baseline. See [result tables](simulation_v2/results/RESULT_TABLES.md).

These are small synthetic adjacent-junction experiments, not exact-pipe or field accuracy. Injected truth is evaluator-only. Recorded campus data contains five unique meter histories and eight held-out statistical flags in the original baseline; no independently verified leak labels exist. A flag is not a confirmed leak or a field false-positive rate. There is no live sensing, verified campus hydraulic connectivity, automatic valve actuation, established rural deployment or IIITB partnership. Pressure/head reconstruction from the older model outperformed its naïve baseline, while demand prediction remained weaker; the current simulation tab uses the separate repaired localisation study.

## Attribution and rights

Campus source: **mukund01001**, [Water-Management-System-IIITB](https://github.com/mukund01001/Water-Management-System-IIITB), described by its author as an IIIT Bangalore campus water-management internship guided by Dr. Jyotsana Bapat, Dr. Sasirekha GVK and Dr. Vinod. This project is separate student work. See [attribution and rights notice](bengaluru_integration/third_party/iiitb/ATTRIBUTION.md). Upstream claims MIT in its README, but a corresponding licence file and separate dataset terms were not found; redistribution permission is **unconfirmed**. No licence grant over upstream material is made here.

## Verify the checkout

After setup, with the server in another terminal:

```sh
.venv/bin/python -m pytest bengaluru_integration/tests -q
(cd simulation_v2 && ../.venv/bin/python -m pytest -q)
.venv/bin/python scripts/verify_checkout.py
```

The final command checks included artifact hashes, all API modes, both prediction methods and all held-out scenarios. Browser verification is optional: install `playwright` into `.venv` and run `.venv/bin/python -m playwright install chromium`, then `.venv/bin/python bengaluru_integration/tools/verify_branding.py`. An installed Chrome/Chromium is used when found; `CHROME_PATH` can specify its executable. `JALRAKSHAK_URL` overrides the default URL for both verification scripts.

Historical local handoffs describe earlier environments and local audit archives; use this README for teammate setup. Campus evidence excluded from Git is recreated locally rather than fetched from this repository.
