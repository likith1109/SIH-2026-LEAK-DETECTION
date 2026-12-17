# JalRakshak: AI-Based Pipeline Monitoring and Leak Localisation

Current scope: recorded-data mode provides water-consumption monitoring, anomaly flags, persistence review and source tracing using attributed IIIT Bangalore meter histories. Simulation mode provides hydraulic simulation and experimental leak-localisation evaluation on synthetic data. Controlled-persistence mode uses generated examples demonstrating event rules. Assigned alignment: **SDG 9 — Industry, Innovation and Infrastructure**.

Working recorded-data extension, separate from the original repository. Default mode replays documented IIIT Bangalore meter-history files with traceable source rows, a chronological Isolation Forest baseline and schematic meter/zone highlights. No live connection, verified leak labels, hydraulic campus topology or rural deployment is claimed.

Read [the root handoff](../PROJECT_HANDOFF.md) for provenance, results, limitations and full Fedora fish-shell commands.

From the repository root:

```fish
fish bengaluru_integration/run.fish integrated
# http://127.0.0.1:8765
```

Optional, separate terminals:

```fish
fish bengaluru_integration/run.fish fallback
# http://127.0.0.1:8766 — original synthetic dashboard
fish bengaluru_integration/run.fish iiitb
# http://127.0.0.1:8503 — adapted upstream offline comparison
```

If `.venv` is missing: `fish bengaluru_integration/setup.fish`.

Demo: Play recording → Pause → Next held-out alert → inspect highlighted meter and source trace → change Sensor meter → inspect graph → Reset. Screenshots, audit and test results are under `evidence/`.

Third-party source: https://github.com/mukund01001/Water-Management-System-IIITB at `cbc4b650dd343a06b25460386be2633f65994720`. Keep [attribution](third_party/iiitb/ATTRIBUTION.md). README claims MIT, but referenced licence file and separate dataset terms were not found; clarify before public redistribution.
