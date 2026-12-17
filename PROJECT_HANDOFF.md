# JalRakshak: AI-Based Pipeline Monitoring and Leak Localisation

Current scope: recorded-data mode provides water-consumption monitoring, anomaly flags, persistence review and source tracing using attributed IIIT Bangalore meter histories. Simulation mode provides hydraulic simulation and experimental leak-localisation evaluation on synthetic data. Controlled-persistence mode uses generated examples demonstrating event rules. Assigned alignment: **SDG 9 — Industry, Innovation and Infrastructure**.

## Working integration handoff

Prepared 12 November 2026; branding updated 17 December 2026. **Current project title: “JalRakshak: AI-Based Pipeline Monitoring and Leak Localisation”.** The new evidence is a **Bengaluru campus recorded-data pilot**, not evidence of rural deployment, verified pipeline leak localization or live sensor integration.

The new implementation is isolated in **`bengaluru_integration/`**. Original project source/data/weights were not changed. A runnable dashboard copy is preserved in `bengaluru_integration/fallback/`. The earlier, detailed inspection report is archived as `bengaluru_integration/docs/INSPECTION_HANDOFF_BEFORE.md`; its original synthetic-data/GNN findings remain relevant to the fallback, not to the new meter baseline.

### Open these dashboards now

| Purpose | Local URL | What was verified |
|---|---|---|
| **Integrated recorded-data demo — use this for evaluation** | **http://127.0.0.1:8765** | React UI + API, recorded playback, selectable meter graphs, eight held-out alert records, correct meter highlight, original CSV trace |
| Preserved original synthetic dashboard | http://127.0.0.1:8766 | Existing UI renders, graph and original endpoints load; original known defects retained |
| Smallest adapted IIITB offline dashboard | http://127.0.0.1:8503 | Streamlit historical graph, meter filter, supplied forecasts and inferred alert tables; no live connection |

All three were started and left running as local processes. They are not installed as system services and will stop if their process/session or the machine stops. Port **8000 was already in use**; that service was left untouched. The integrated production build needs only its Python server; a separate Vite process is not needed to view it.

## 1. Demo instructions

Open **http://127.0.0.1:8765**.

1. Read the **Bengaluru campus data pilot** subtitle and the recorded-data/schematic notice. The default cursor begins at the held-out period, 29 April 2025.
2. Click **Play recording**. Watch the source timestamp advance. Click **Pause**, then try **Next sample**, **Previous sample**, the timeline slider and **Speed**. Speed is recorded samples per second, not a claim that source samples are evenly spaced.
3. Click **Next held-out alert**. From the initial cursor it seeks **A1FD, 6 May 2025, 06:31**, frame index 5815 (displayed sample 5816/6604). A1FD turns orange and the advisory names **Block A – first floor – female toilet – domestic**, as documented in the mapping workbook. It does not identify a leaking pipe.
4. Inspect **Source trace** on the right. This event has source totalizer **2.50 L**, previous totalizer **2.31 L**, interval **120 min**, derived volume **0.19 L**, interval-average rate **0.095 L/h**. Both duplicate source exports point to **CSV row 184** (header counted as row 1). Download links open the original history CSVs. This is an unusual model-scored record, not a confirmed leak.
5. Select **A1FF** using its tile or the **Sensor meter** dropdown. The graph changes to that meter, with timestamps, retained gaps and derived interval-average rate. Click **Inspect selected source record** to trace its latest reading. Orange graph points can also open traces.
6. For a larger-rate graph example, click the alert-log entry **A1FF, 13 May 2025, 06:03**: **253.3 L/h**, frame index 6410. Its tile and source trace must both say A1FF. No manual location assignment is involved.
7. Click **Reset** to return to the first recorded timestamp. Early missing samples display “No fresh sample” or interval unavailable; they are not replaced by zero-valued measurements.
8. Expand **Provenance, units & baseline** for source, method and limitations. The **Open preserved synthetic demo** button switches to the old UI using old synthetic files only. It explicitly warns about the original mapping/timing defects. **Return to recorded Bengaluru data** returns to the meter pilot.

The standalone IIITB page at port 8503 has a **Select Building** meter-alias filter and historical graph. Its forecasts and alert CSVs are upstream generated outputs, not new integration results or confirmed leaks. The original fallback at port 8766 has its existing scenario selector and timeline. Prefer the integrated recorded-data mode for the new presentation.

## 2. What was inspected and preserved

### Original project

The existing project implements WNTR/EPANET synthetic hydraulics, a two-layer PyG GraphSAGE reconstruction model, residual-based junction ranking, NetworkX isolation recommendations, deterministic/optional LLM alerts and a FastAPI/React replay dashboard. There is no real Indian sensor feed in its original data.

The previous inspection found: positional export misalignment for reservoir/tank/leak-node telemetry in leak scenarios, ineffective emitter timing, zero exported leak-demand values, dashboard node-name/sensor inconsistencies, and hidden-node residuals requiring simulator truth. Original saved localization replay gives top-1 adjacent-node hit 1/4, top-3 hit 4/4 on three training scenarios plus one test scenario. These are **old synthetic results**. They were not fixed, retrained or presented as results of this integration.

`docs/original_project_hashes.json` records original source/data/artifact hashes. Tests compare them with both the original tree and preserved copies. Dependency folders and old Windows environments were excluded; the new Linux environment and compiled frontend make the fallback dashboard runnable. The old GNN/simulation code and checkpoint are retained, but their training/simulation environments were not recreated and no GNN training was performed.

### IIITB upstream project

Source: [mukund01001/Water-Management-System-IIITB](https://github.com/mukund01001/Water-Management-System-IIITB). Pinned commit **`cbc4b650dd343a06b25460386be2633f65994720`**. The repository describes a campus water-management internship at IIIT Bangalore. Author/upstream attribution is retained; no IIITB affiliation or endorsement of this integration is implied.

Selected source/data files are stored under `third_party/iiitb/`; their original hashes are recorded in `SOURCE_MANIFEST.json`. Personal certificates, office documents, machine configuration and credentials are not copied. Files under `third_party/iiitb/scripts/` are retained for provenance inspection, not run as an ingestion/actuator pipeline.

**Licence finding:** the README states MIT and links a LICENSE file, but the retrieved Git tree has **no LICENSE/COPYING file**, and no separate dataset licence was found. This is a documented uncertainty. The current result is a local research/development integration; do not interpret repository visibility as verified redistribution rights. Retain `third_party/iiitb/ATTRIBUTION.md` and clarify terms with the upstream owner before public redistribution. The original student project also has no detected root licence file.

Dependencies inspected: upstream has a large UTF-16 requirements export including Streamlit, Plotly, pandas, scikit-learn, Prophet, TensorFlow and PyTorch. Its smallest dashboard only needs a subset. Original source has Windows/remote absolute paths; no attempt was made to configure cloud credentials, MQTT, hardware, Google Sheets, SCP, scheduled processing or valve control. The new environment avoids Prophet/TensorFlow/PyTorch and runs entirely on included files.

## 3. Dataset provenance and verification

### Classification of available records

| Source | Included shape / scope | Status and integration use |
|---|---|---|
| Seven `data/Water_History_*.csv` files | **11,815 rows**, three fields each; five distinct meter aliases | **Publisher-described meter-history recordings**. Used for the new baseline after exact identity deduplication. Physical collection, calibration and units are not independently authenticated |
| `data/combined_water_data.csv` | **22,889 × 5** | Processed combination of history exports and packets. Used only by the adapted upstream offline dashboard; not the integrated detector |
| Upstream `dashboard/combined_water_data.csv` | **11,815 × 5** | Another variant; differs from main combined file. Not copied or used by the integrated detector |
| Upstream `scripts/combined_water_data.csv` | **20,603 × 5** | Third distinct variant; not copied or used by integrated detector |
| `data/Packet-2025-06-09-23-33.csv` | **30,557 × 6**, gateway payload JSON, signal fields and timestamps | Reported gateway records; includes dates in year **2000**. Raw `r` units and ID reconciliation not independently established. Excluded from integration scoring |
| `data/night_leak_alerts.csv` | **36 × 8** | Upstream algorithm-inferred alerts, **not measured leak labels** |
| `data/spike_alerts.csv` | **81 × 3** | Upstream derived alerts; schema differs from the smallest dashboard's original column expectations. Not ground truth |
| `data/demand_forecast.csv` | **72 × 3** | Generated forecasts; not measured future consumption |
| `mapping/IIIT B - Installed Sensors Mapping.xlsx` | Two sheets, **24 alias/location mappings** | Documents installed places and gateway association. Four hardware IDs are reused across alias pairs. Alias+time is the integration identity; hardware IDs alone are not assumed unique |
| `data/deployment_diagram.png` | Upstream schematic illustration | Retained as provenance context; not used to assert surveyed coordinates or hydraulic connectivity |
| Original project's scenario Parquets | Synthetic normal/leak scenarios | Kept only in fallback; never joined to meter records |

Exact hashes, columns, timestamps, year counts and inventory: `evidence/data_audit.json`, `evidence/upstream_variants.json`. The three combined-file variants differ in both row counts and checksums. The raw packet file and `scripts/Packets.csv` match, while the scripts' same-named packet file has differently formatted timestamps. None is silently merged into the selected historical series.

### Exact history files used

All are under `third_party/iiitb/data/`, original columns **`Date/Time`, `Totalizer (Liters)`, `Consumption (Liters)`**:

| Filename | Original rows | Alias / documented place |
|---|---:|---|
| `Water_History_A1FD_2025-05-16_06-58.csv` | 1,676 | A1FD: Block A, first floor, female toilet, domestic |
| `Water_History_A1FD_2025-05-16_07-00.csv` | 1,676 | Duplicate A1FD export |
| `Water_History_A1FF_2025-05-16_06-58.csv` | 1,608 | A1FF: Block A, first floor, female toilet, flush |
| `Water_History_A1MD_2025-05-16_06-59.csv` | 1,668 | A1MD: Block A, first floor, male toilet, domestic |
| `Water_History_A1MD_2025-05-16_07-00.csv` | 1,668 | Duplicate A1MD export |
| `Water_History_A2MFF_2025-05-16_07-00.csv` | 1,668 | A2MFF: Block A, second floor, male/female toilet, flush |
| `Water_History_BTTF_2025-05-16_07-01.csv` | 1,851 | BTTF: Block B, terrace tank, flush |

The audit retains **8,448 unique alias/timestamp records**, removing **3,367 repeated rows** across/within exports while retaining all source file/row references. Global range: **17 February 2025 08:29 through 16 May 2025 06:46**. There are **6,604 distinct playback timestamps**, not 6,604 equally spaced intervals. Original timestamps have no timezone/UTC offset: displayed unchanged as source clock times, with an explicit timezone-unknown notice. The application does not fabricate UTC conversion or uniformly resample gaps.

CSV headers document **litres** for cumulative totalizer and supplied consumption. This is the available unit evidence; no calibration certificate or hardware scale documentation was verified. The raw packet `r` field is not assumed to have the same unit. Source clocks and volumes are presented with attribution and uncertainty, not independently certified.

### Preprocessing and quality rules actually applied

`tools/audit_iiitb.py` reads each history file, derives the alias from its filename, parses the explicit `%Y-%m-%d %H:%M` format, retains 1-based original CSV line numbers, and groups repeated alias/time records. It sorts each meter chronologically and computes:

```text
interval volume (L) = current totalizer − preceding same-meter totalizer
elapsed hours       = timestamp difference / 3600
rate (L/h)          = interval volume / elapsed hours
```

The original supplied consumption column is retained for audit but **not differenced again**, not blindly summed and not used as the model target. A first totalizer value is not treated as new consumption. Invalid/first readings, nonpositive intervals, counter decreases, conflicting duplicates and intervals above 120 min are excluded from scoring. A value missing because of a quality issue remains unavailable, not zero-filled.

Actual quality counts: **7,316 usable intervals**, **1,127 gaps over 120 min**, **5 first readings**. No counter decreases or conflicting duplicate groups were found under these checks. This does not prove sensor calibration or absence of other faults. The 120-minute limit is an explicit engineering choice; no utility-approved sampling specification is supplied.

At each playback cursor, a tile uses its **latest recorded observation at or before that cursor**, with original timestamp and age. After 120 min it is grey/stale and cannot raise an active advisory. It is not interpolated into a synthetic node or described as a fresh instantaneous measurement. Graphs show interval-average rate through the cursor and break at excluded intervals.

### Spatial traceability

Meter alias → documented installed place comes from the workbook, not an arbitrary EPANET node. The measured view is a **schematic inventory of meter/monitored zones**. There are no pipe edges, invented geographic coordinates, inferred hydraulic pressure, pressure-drop predictions or leak-location arrows. Highlighting A1FF means **that meter's record was statistically unusual**, not that a pipe beneath the tile was proven to leak. Zone labels are source documentation; the tile arrangement is only a UI layout.

## 4. Completed implementation

```text
bengaluru_integration/
├── run.fish, setup.fish, requirements-lock.txt
├── dashboard/
│   ├── backend/main.py                original API extended; built UI served locally
│   ├── backend/meter_adapter.py       catalog, as-of frames, sensor series, source trace
│   ├── backend/adapter.py             preserved synthetic-mode adapter → fallback data
│   └── frontend/
│       ├── src/App.jsx                recorded/synthetic mode switch
│       ├── src/LegacyApp.jsx          preserved old React screen
│       ├── src/components/RecordedDashboard.jsx
│       ├── src/index.css              existing palette/card styles + recorded view
│       └── dist/                      compiled offline UI included
├── agent/alert_formatter.py           original module + deterministic meter advisory
├── data/
│   ├── records.parquet               normalized traceable history
│   ├── scored_records.parquet        observations plus split/score/threshold/flag
│   ├── provenance.json
│   └── evaluation.json
├── tools/
│   ├── audit_iiitb.py
│   ├── evaluate_baseline.py
│   ├── browser_verify.py
│   └── http_verify.py
├── tests/test_recorded_data.py
├── third_party/iiitb/                 selected pristine files, attribution, offline adaptation
├── fallback/                         copy of original source/data/weights/outputs + built UI
├── fallback_server.py                serves preserved UI and original backend together
├── docs/                             prior inspection, original integrity manifest
└── evidence/                         audit, metrics, tests, HTTP/browser checks, screenshots
```

New data flow:

```text
Pinned IIITB historical CSVs + meter workbook
 → source-row-preserving audit/deduplication
 → same-meter totalizer differences and elapsed-time rates
 → quality exclusions
 → chronological fit/calibration/test split
 → per-meter Isolation Forest + calibration threshold
 → cached scored records and evaluation manifest
 → FastAPI as-of-cursor meter adapter
 → existing React shell/styles extended with recorded mode
 → playback + sensor graph + corresponding meter/zone highlight
 → deterministic advisory + original/current/previous CSV trace
```

The two data modes stay separate. No GNN inputs/labels/topology are synthesized from IIITB records. Models are fitted by the evaluation script once; page reload/playback reads saved scores without training. No model weights are needed to replay the bundled result.

Important implementation references:

- `tools/audit_iiitb.py`: source inventory, workbook aliases, deduplication, source rows, interval quality and rates.
- `tools/evaluate_baseline.py:13–47`: chronological partition, Isolation Forest fitting, calibration threshold, held-out alerts and separately generated stress checks.
- `dashboard/backend/meter_adapter.py:9–28`: cached dataset and event catalog; `:35–46`: as-of frames, freshness, correct meter highlighting; `:48–61`: cursor-limited sensor histories and trace.
- `dashboard/backend/main.py`: `/api/recordings`, `/frame`, `/series`, `/trace`, allowlisted `/source/{filename}`, plus original synthetic routes. Static production frontend is served after API routes.
- `dashboard/frontend/src/components/RecordedDashboard.jsx`: timestamped playback, selected-meter graph, schematic meter tiles, alert log, source trace and provenance.
- `agent/alert_formatter.py::format_meter_alert`: new deterministic recorded-meter path. Reuses the existing alert module without fabricating the old pipe/leak incident schema or invoking an LLM.
- `fallback_server.py`: wraps unchanged copied backend with static UI serving; no edits to original fallback source are needed.

The local API is a demo service, not a hardened public deployment. No credentials are required, no external calls occur during playback, and no messages/actuator commands are dispatched. Built JavaScript/CSS are served locally; there is no CDN requirement for the integrated or preserved dashboard after setup.

## 5. Baseline and freshly reproduced results

### Method and split

Per-meter **Isolation Forest**, 100 trees, `random_state=42`, single CPU worker, features:

1. `log1p(derived L/h)`;
2. sine of source clock hour;
3. cosine of source clock hour.

Distinct calendar dates determine a **60% fit / 20% calibration / 20% test** chronological split. In this dataset:

- Fit: before **11 April 2025 00:00**.
- Calibration: **11 April through 28 April**.
- Held-out test: **29 April through 16 May**.

Each model fits only its meter's usable fit-period records. The threshold is the **99th percentile (`higher`) of negative score_samples on that meter's calibration period**; an alert requires strict `score > threshold`. No test records or upstream alert files fit the model or select its threshold. Fit samples are not emitted as anomalies. Calibration diagnostics are retained in the evaluation table; the UI's alert log/highlight uses test records only.

Playback is a retrospective replay using precomputed models/scores, not proof that a device operated online in February–May. The historical fit/calibration portion does not demonstrate an earlier production detector. Baseline source code, dates, scores and thresholds are reproducible from bundled inputs.

### Actual held-out outputs

| Meter | Usable test records | Flagged records | Flag fraction |
|---|---:|---:|---:|
| A1FD | 293 | 1 | 0.3413% |
| A1FF | 296 | 2 | 0.6757% |
| A1MD | 312 | 2 | 0.6410% |
| A2MFF | 312 | 1 | 0.3205% |
| BTTF | 352 | 2 | 0.5682% |
| **Total** | **1,565** | **8** | **0.5112%** |

These are **measured-record-derived anomaly counts**, not leak accuracy, false positive rates or verified incidents. An unusual normal usage pattern or faulty sensor can produce the same flag. No independent leak/repair labels are available, so precision, recall, F1, leak localization accuracy, detection delay and false-positive rate are **not computed**.

Exact flagged records:

| Source timestamp | Meter | Derived L/h |
|---|---|---:|
| 2025-05-06 06:31 | A1FD | 0.095 |
| 2025-05-09 01:30 | A1MD | 72.8 |
| 2025-05-09 20:03 | A1FF | 43.46 |
| 2025-05-11 02:16 | BTTF | 0.64 |
| 2025-05-12 02:00 | A1MD | 98.76 |
| 2025-05-12 11:16 | BTTF | 0.38 |
| 2025-05-13 02:30 | A2MFF | 10.6 |
| 2025-05-13 06:03 | A1FF | 253.3 |

Separate **generated sensitivity tests** replace rate on copies of held-out samples with a large value derived from fit-period maxima. Flag counts are A1FD 293/293, A1FF 296/296, A1MD 312/312, A2MFF 236/312 and BTTF 352/352. These copies are **not written into recorded Parquets or shown as measured events**, and these counts are not a benchmark accuracy claim. This limited stress test shows that the thresholded detector is not universally sensitive even to large artificial values, especially for A2MFF. It does not establish performance on subtle persistent leaks.

### What was executed successfully

- CSV audit and deduplication; selected history and workbook successfully parsed.
- Smallest upstream dashboard adaptation: Streamlit **AppTest zero exceptions**, then real server/browser rendering.
- Isolation Forest evaluation on actual selected records; scores/metrics/held-out alert CSV generated.
- Integrated and preserved frontend builds using Linux-native npm dependencies.
- **10/10 integration tests passed**, covering mapping identity, rates, temporal split, no future observations in frames/graphs, correct-meter alerts, exact current/previous CSV row trace, stale/invalid suppression, rejected invalid identifiers, and original/upstream file integrity.
- Real HTTP tests: health, recorded frame/series/trace, old synthetic graph endpoint, all three service URLs, plus 404/422 rejection checks.
- Real Chromium tests: play/pause time advancement, alert seek and correct A1FD highlight, trace identity, meter graph/trace switch, reset, mobile layout without horizontal overflow, IIITB chart rendering and preserved fallback graph rendering. No integrated page JavaScript errors were observed.
- Screenshots captured from actual running dashboards; listed below.
- Fish launcher/setup files passed `fish -n` syntax validation. The setup script was not redundantly reinstalled over the already working environment; equivalent setup/build commands and the actual server commands were executed.

Environment: Fedora host; Python **3.11.18**, Node **22.23.1**, npm **10.9.8**. Isolated packages include pandas **3.1.1**, NumPy **2.4.6**, PyArrow **26.0.1**, scikit-learn **1.9.1**, FastAPI **0.162.5**, Uvicorn **0.54.0**, Streamlit **1.67.0**, openpyxl **3.1.5**, Playwright **1.65.1**; frontend React **18.3.1** and Vite **5.4.21**. Exact Python environment is pinned in `requirements-lock.txt`; frontend lockfiles are retained.

### Failures diagnosed and resolved

- Restricted environment could not resolve GitHub/package/browser hosts: public repository and dependencies were downloaded with authorized network access.
- Original Windows virtual environments and bundled platform-specific node_modules were not runnable on Fedora: new Python environment and native frontend installations were made in the separate folder.
- Npm cache/log permissions and an esbuild installation check were blocked by the sandbox: used a `/tmp` cache and authorized installation. Two build commands issued from the repository root failed because no root package.json exists; the successful builds explicitly used the frontend directory/`--prefix`.
- The sandbox blocked listening sockets and Chromium process startup: servers/browser verification ran with authorized local execution.
- Port 8000 was occupied: selected **8765/8766**, leaving the existing service untouched.
- Original IIITB dashboard used a Windows data path and requested missing spike-table columns: adapted its file paths and displayed available columns. The pristine original remains alongside the adaptation. It is not falsely described as running unchanged.

No unresolved blocker prevents the bundled recorded-data demo from running now. Data rights, measurement calibration, timestamp uncertainty, topology and missing labels are substantive limitations, not setup errors.

## 6. Exact Fedora fish-shell restart commands

### Restart with the already installed environment and supplied build

From a fish terminal:

```fish
cd /home/likithshashidhar/Downloads/SIH-2026-BACKUP
fish bengaluru_integration/run.fish integrated
```

Open **http://127.0.0.1:8765**. Keep that terminal open. Ctrl+C stops this selected server.

For the preserved original dashboard, use another terminal:

```fish
cd /home/likithshashidhar/Downloads/SIH-2026-BACKUP
fish bengaluru_integration/run.fish fallback
```

Open **http://127.0.0.1:8766**.

For the IIITB offline comparison dashboard, use another terminal:

```fish
cd /home/likithshashidhar/Downloads/SIH-2026-BACKUP
fish bengaluru_integration/run.fish iiitb
```

Open **http://127.0.0.1:8503**.

These launchers use the virtual environment directly; you do not need to remember activation commands. If a port is already occupied because the service is still running, open the existing URL rather than starting another copy. Do not kill unrelated services. To change ports explicitly:

```fish
bengaluru_integration/.venv/bin/python -m uvicorn bengaluru_integration.dashboard.backend.main:app --host 127.0.0.1 --port 8775
```

Then open the selected port. Browser test scripts currently target the documented default ports.

### Recreate the environment if the folder has been moved or `.venv` is missing

Prerequisites, only if absent:

```fish
sudo dnf install python3.11 nodejs npm fish
cd /home/likithshashidhar/Downloads/SIH-2026-BACKUP
fish bengaluru_integration/setup.fish
fish bengaluru_integration/run.fish integrated
```

The setup script creates Python 3.11 `.venv`, installs `requirements-lock.txt` via existing `uv` or pip fallback, and uses the bundled generated data and frontend builds. It regenerates missing scored data and builds missing frontends. Internet access is needed to install dependencies; offline playback afterwards needs no network service. Do not copy a virtual environment between machines; recreate it from the lockfile. No API keys are needed.

### Reproduce audit, baseline and tests

```fish
cd /home/likithshashidhar/Downloads/SIH-2026-BACKUP
set -l py bengaluru_integration/.venv/bin/python
env PYTHONDONTWRITEBYTECODE=1 $py bengaluru_integration/tools/audit_iiitb.py
env PYTHONDONTWRITEBYTECODE=1 $py bengaluru_integration/tools/evaluate_baseline.py
env PYTHONDONTWRITEBYTECODE=1 $py -m pytest bengaluru_integration/tests -q
```

Restart the integrated server after regenerating data: its adapter caches the dataset for consistent playback. These commands touch only integration-generated data/evidence, not upstream inputs or the original project. Baseline evaluation is small CPU work; it does not run the GNN.

### Rebuild after UI source changes

```fish
cd /home/likithshashidhar/Downloads/SIH-2026-BACKUP
npm --prefix bengaluru_integration/dashboard/frontend ci --cache /tmp/iiitb-npm-cache --no-audit --no-fund
npm --prefix bengaluru_integration/dashboard/frontend run build
```

Reload the browser. For development, start Vite with the integrated API proxy already set to port 8765. Production replay uses the static build at port 8765, so no Vite server is needed.

### Browser verification, optional

With all three servers running:

```fish
cd /home/likithshashidhar/Downloads/SIH-2026-BACKUP
set -l py bengaluru_integration/.venv/bin/python
env PLAYWRIGHT_BROWSERS_PATH=/tmp/iiitb-browser $py -m playwright install chromium
env PLAYWRIGHT_BROWSERS_PATH=/tmp/iiitb-browser PYTHONDONTWRITEBYTECODE=1 $py bengaluru_integration/tools/browser_verify.py
$py bengaluru_integration/tools/http_verify.py
```

The installed Chromium used Playwright's Ubuntu fallback build on Fedora and worked on this host. On a different machine, any missing shared-library error must be addressed using its exact error; no system browser dependency installation was required here.

## 7. Evidence and presentation claims

Evidence folder: **`bengaluru_integration/evidence/`**. Its `EVIDENCE_INDEX.md` explains every artifact. Main images:

- `integrated_overview.png`: real initial recorded-data UI and sensor view.
- `integrated_alert_trace.png`: A1FD advisory, orange correct meter, graph and original-source trace.
- `integrated_sensor_graph.png`: A1FF graph/trace selection at the replay cursor.
- `integrated_mobile.png`: 390 px viewport layout.
- `iiitb_offline_dashboard.png`: adapted upstream comparison dashboard with recorded graph and upstream forecast.
- `preserved_fallback.png`: preserved original synthetic UI, **not a measurement result**.
- `baseline_alert_counts.png`: plotted held-out flag counts, **not leak counts**.

Safe presentation wording:

> “For JalRakshak: AI-Based Pipeline Monitoring and Leak Localisation, we added a documented Bengaluru campus meter-data pilot. We replay five mapped meter histories, derive interval-average rates, apply an unsupervised Isolation Forest baseline with chronological calibration, and highlight the exact meter and source evidence for each inferred anomaly. The study is offline and schematic; confirmed leak labels and rural deployment are not available.”

Completed: dataset audit, row-level provenance, runnable upstream comparison, current-dashboard adapter, baseline evaluation, timestamped playback, meter graphs, schematic zone highlights, deterministic evidence-linked advisories, fallback preservation and browser/HTTP verification.

**Do not claim:** measured leak accuracy; exact leak/pipe location; real-time sensors; pressure sensing from these volume CSVs; verified hydraulic campus topology; automatic valve closure; confirmed leak labels from upstream alert files; partnership with IIITB; completed rural deployment; completion of GNN adaptation/training.

Upload this report, `bengaluru_integration/evidence/EVIDENCE_INDEX.md`, the integrated overview/alert/graph PNGs and `baseline_metrics.csv` to the presentation conversation. Add `data_audit.json` and `heldout_alerts.csv` if detailed numeric slides are needed. A ZIP, Python environment and node_modules are unnecessary for slide drafting. Keep attribution and licensing uncertainty in speaker notes or an attribution slide.

## 8. Remaining limitations and next work

1. **Clarify upstream software/data reuse terms** and retain attribution. Public availability and a README MIT statement do not establish a complete dataset licence.
2. **Obtain authenticated collection/calibration information**, confirm litre scale and timestamp timezone, and resolve duplicated hardware IDs with the data owner. Current CSV unit and alias evidence is explicit but not independently certified.
3. **Obtain independent leak/repair labels and operating context** before claiming detection accuracy, false-alarm rates or maintenance benefit. The eight flags may be ordinary use or meter faults.
4. **Validate quality thresholds** (120-minute limit and freshness) against actual sampling practice. No interpolation, imputed labels or arbitrary zero filling was used here.
5. **Add verified topology only if supplied**. The present meter/zone schematic intentionally makes no pipe connectivity or hydraulic inference claim. Rural adaptation needs its own network, sensing/mapping and evaluation evidence.
6. **Improve/compare baselines** using independent dates and legitimate usage schedules; test sustained small changes, freezes, clock issues and drift. Current stress tests are intentionally limited generated diagnostics, not field validation.
7. **Repair the original simulation/GNN data pipeline separately** before new GNN studies. Current integration avoids its known defects and does not train a GNN.
8. **Operationalize only with review:** no actuator integration, deployment authentication, utility escalation workflow or external alert delivery is implemented. Current advisory asks an operator to inspect evidence rather than closing arbitrary valves.
