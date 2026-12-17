# JalRakshak: AI-Based Pipeline Monitoring and Leak Localisation

Branding update completed 17 December 2026. Working application: **http://127.0.0.1:8765**.

Current UI, browser titles, metadata, API title/descriptions, alert wording, simulation graph labels, README, current status and handoff documents now describe the actual functions. The campus schematic is labelled “Campus meter-location view”; the synthetic graph is labelled “Simulated pipeline network”. The main title is exact. The preserved synthetic demo accessible from the navigation and its standalone fallback both have updated display labels.

Recorded-data mode provides water-consumption monitoring, anomaly flags, persistence review and source tracing. Simulation mode provides hydraulic simulation and experimental leak-localisation evaluation. Controlled-persistence mode uses generated examples demonstrating event rules. SDG 9 remains the assigned alignment. Original IIIT Bangalore dataset attribution and the separation between recorded readings and generated data are retained.

## Validation

- Production builds succeeded for the integrated frontend, root synthetic frontend and standalone fallback. The root frontend had pre-existing Windows-only Rollup dependencies; its build used the installed Linux Vite toolchain from the integrated frontend, with no dependency or lockfile changes.
- The existing local FastAPI app was restarted on port 8765. Browser and API metadata show the current title.
- All 15 integration tests and all 5 sensor-boundary/study tests passed. The source-preservation test now uses a separate, explicit branding-only hash overlay for authorised wording edits; the historical original manifest remains unchanged. Data, logic and checkpoint entries still use their original hashes.
- Chrome exercised recorded playback/pause/reset, meter selection, graphs, anomaly highlighting, persistence review and exact source tracing; simulated scenario/method switching, baseline/GNN candidates, evaluation overlays, playback and reset; all controlled examples; and the preserved synthetic demo's scenarios, graph, telemetry, alerts, playback and reset. All held-out predictions for both methods and all five original synthetic scenarios loaded over HTTP.
- Mobile recorded layout passed at 390px. All four modes had no old branding in visible text, no browser errors and no failed HTTP requests. Browser title is exact throughout.
- Existing hash evidence confirms recorded files, saved predictions, metrics, reference/calibration, training history and checkpoint are unchanged. No training was run.

Fresh screenshots and machine-readable browser/preservation checks: [audit_evidence/branding](audit_evidence/branding/). Re-run the browser checks with `bengaluru_integration/.venv/bin/python bengaluru_integration/tools/verify_branding.py` while the app is running.

## Retained references after repository search

The final case-insensitive search covered spaced, hyphenated and underscored forms, including hidden project files, while excluding Git internals, installed dependencies, virtual environments and Python caches. All three rebuilt distribution directories were checked separately and contain no old-branding matches.

- `bengaluru_integration/third_party/iiitb/`: original upstream dashboard title, script paths and source files remain verbatim to preserve attribution and source-manifest hashes. The original dashboard file is not the application served by the current launcher; the adapted offline comparison has its own title. Original publication/document titles, citations and attribution are untouched.
- `audit_evidence/current/`, `audit_evidence/visual_twin/`, `audit_evidence/final/`: dated inspections, copied upstream UI, browser scripts, build logs and screenshots retain their historical text. They are evidence of earlier versions, not current product descriptions.
- `bengaluru_integration/docs/INSPECTION_HANDOFF_BEFORE.md`: explicitly historical pre-change inspection, including the old commit title and presentation advice. Current handoffs use the new title.
- `bengaluru_integration/evidence/frontend_build.txt` and other dated captures retain their original output. The evidence index heading now uses the current title.
- The three frontend `package.json` and `package-lock.json` files retain their internal package name for compatibility. This identifier may appear in build-tool logs but is not displayed in the app. `AssetTwin.jsx` and existing CSS class names also remain internal identifiers; their displayed label has changed.
- `bengaluru_integration/tools/verify_branding.py` contains a negative assertion for the former campus label so it cannot reappear in visible UI. This is verification code, not displayed wording.
- `preserved_recorded_demo/` archives and checksums remain intact as historical restore points. Binary documents, original publication titles, snapshots and Git history were not rewritten.

No old-branding claims remain in current project-owned user-facing source, prose or rebuilt assets. Retained source occurrences are listed in `audit_evidence/branding/remaining_occurrences.txt`.

## Changed files

The files below are this task's changes, measured against the working tree at task start. Pre-existing working-tree edits were preserved.

- `AGENTS.md`
- `BRANDING_UPDATE.md`
- `CURRENT_STATUS.md`
- `FINAL_HANDOFF.md`
- `PROJECT_HANDOFF.md`
- `README.md`
- `agent/alert_formatter.py`
- `bengaluru_integration/PROJECT_HANDOFF.md`
- `bengaluru_integration/README.md`
- `bengaluru_integration/agent/alert_formatter.py`
- `bengaluru_integration/dashboard/README.md`
- `bengaluru_integration/dashboard/backend/main.py`
- `bengaluru_integration/dashboard/backend/meter_adapter.py`
- `bengaluru_integration/dashboard/frontend/index.html`
- `bengaluru_integration/dashboard/frontend/src/App.jsx`
- `bengaluru_integration/dashboard/frontend/src/LegacyApp.jsx`
- `bengaluru_integration/dashboard/frontend/src/components/AssetTwin.jsx`
- `bengaluru_integration/dashboard/frontend/src/components/NetworkGraph.jsx`
- `bengaluru_integration/dashboard/frontend/src/components/RecordedDashboard.jsx`
- `bengaluru_integration/docs/branding_source_hashes.json`
- `bengaluru_integration/evidence/EVIDENCE_INDEX.md`
- `bengaluru_integration/fallback/agent/alert_formatter.py`
- `bengaluru_integration/fallback/dashboard/README.md`
- `bengaluru_integration/fallback/dashboard/backend/main.py`
- `bengaluru_integration/fallback/dashboard/frontend/index.html`
- `bengaluru_integration/fallback/dashboard/frontend/src/App.jsx`
- `bengaluru_integration/fallback/dashboard/frontend/src/components/NetworkGraph.jsx`
- `bengaluru_integration/fallback/simulation/README.md`
- `bengaluru_integration/tests/test_recorded_data.py`
- `bengaluru_integration/tools/browser_verify.py`
- `bengaluru_integration/tools/verify_branding.py`
- `dashboard/README.md`
- `dashboard/backend/main.py`
- `dashboard/frontend/index.html`
- `dashboard/frontend/src/App.jsx`
- `dashboard/frontend/src/components/NetworkGraph.jsx`
- `simulation/README.md`

Generated frontend assets were rebuilt under each of the three `dashboard/frontend/dist/` directories. Fresh audit artifacts are under `audit_evidence/branding/`.
