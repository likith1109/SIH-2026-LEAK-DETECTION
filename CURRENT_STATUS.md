# JalRakshak: AI-Based Pipeline Monitoring and Leak Localisation

Current scope: recorded-data mode provides water-consumption monitoring, anomaly flags, persistence review and source tracing using attributed IIIT Bangalore meter histories. Simulation mode provides hydraulic simulation and experimental leak-localisation evaluation on synthetic data. Controlled-persistence mode uses generated examples demonstrating event rules. Assigned alignment: **SDG 9 — Industry, Innovation and Infrastructure**.

Open **http://127.0.0.1:8765**. The default recorded-data monitoring dashboard is preserved, with separate simulated-network evaluation and generated persistence modes.

The simulation study generated 41 scenarios (28 training, 5 calibration, 8 test), trained the existing two-layer GraphSAGE architecture with a new localization head, and compared it against a sensor-only baseline. On six held-out leak pipes, both achieved adjacent-node top-1 2/6; top-three was baseline 5/6 versus GNN 3/6. The shared detector flagged 4/578 normal-control samples. These are synthetic adjacent-junction results, not exact-pipe or field accuracy.

All inference inputs are restricted to six pressure sensors, time and the fixed base graph. Injected truth is evaluator-only. Controlled persistence examples are generated and do not change recorded histories. The upgraded pre-study demo is archived and checksummed.

**Read [FINAL_HANDOFF.md](FINAL_HANDOFF.md)** for exact restart/demo commands, training details, limitations, test evidence, screenshots and complete results. Tables are in `simulation_v2/results/RESULT_TABLES.md` and the adjacent CSVs. Fresh screenshots are in `audit_evidence/final/`.

Validation: 15 integration tests and 5 study tests passed; production build, HTTP/Chrome checks, standalone inference parity and exact seeded GNN training reproducibility passed. GNN training completed, but did not improve localization over the baseline. Earlier status is preserved in `audit_evidence/final/STATUS_BEFORE_FINAL.md`.

Branding updated 17 December 2026. All four accessible modes use the current JalRakshak title. See [branding change report](BRANDING_UPDATE.md) for changed files, retained historical/internal references and fresh browser evidence. No model or dataset was changed and no training was run.
