# JAL TWIN — Rural Water Network Digital Twin Dashboard (P5 Track)

Welcome to **JAL TWIN**, the operational visualization and digital twin interface for the Rural Water Network Leak Localization project.

---

## 1. What This Dashboard Is

**JAL TWIN** is the P5 operator interface that integrates high-fidelity hydraulic simulation telemetry, Graph Neural Network (GNN) anomaly localization, and rule-based decision support into an interactive real-time digital twin.

It provides municipal water grid operators and field supervisors with:
* **Interactive Network Digital Twin**: Topological layout of pipes, junctions, tanks, reservoirs, and sparse pressure sensors (~30% dominating sensor set).
* **Hydraulic Telemetry & Physics**: Dynamic nodal pressure heads ($m$), link flow rates ($m^3/s$), and real-time volumetric water loss ($m^3/h$).
* **Real P3 Anomaly Localization**: Inferred leak candidate junctions, alternates, Z-score anomaly scores, and model reliability notices.
* **Real P4 Operational Decision Engine**: Safe valve isolation protocols, network disruption risk assessment, actionable field directives, and safety cautions.
* **Incident Alert Preview**: Formatted operational field notifications with optional offline/online LLM operator briefing status.
* **24-Hour Simulation Playback**: Comprehensive timeline scrubbing with playback speed controls and active leak window tracking.

---

## 2. Pipeline Architecture

```
P1: Simulation (EPANET / WNTR)
    │  • Physical graph structure & coordinates
    │  • Dynamic nodal telemetry (pressure, head, demand) & link flows
    │  • Ground-truth leak injection metadata
    ▼
P3: Anomaly Localization (GNN & Residual Z-Score)
    │  • Artifact: `anomaly/artifacts/pipeline_output.json`
    │  • Primary & alternate candidate junction localization
    │  • Anomaly score (Z), localization method, chronic reliability notes
    ▼
P4: Decision Support Agent (Rules Engine & Alert Formatter)
    │  • Python Engine: `agent.schema`, `agent.rules`, `agent.alert_formatter`
    │  • Disruption threshold safety checks (>25% holds automatic closure)
    │  • Ordered field directives, cautions, and formatted alert previews
    ▼
P5: JAL TWIN Dashboard
       • FastAPI backend (`dashboard/backend/adapter.py`)
       • Offline React + Vite frontend (`dashboard/frontend/`)
```

> **Note on Architecture**: P5 does **not** duplicate or mock P3/P4 algorithms when upstream pipeline data is present. It consumes real P3 artifacts and directly evaluates P4 agent rules at runtime.

---

## 3. How to Run It

### Prerequisites
* **Python 3.10+** with dependencies: `fastapi`, `uvicorn`, `pandas`, `pyarrow`, `numpy`
* **Node.js 18+** & `npm`

### Step 1: Start the FastAPI Backend
```bash
cd dashboard/backend
python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```
* **Backend API URL**: [http://127.0.0.1:8000](http://127.0.0.1:8000)
* **Interactive Swagger UI**: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

### Step 2: Start the React + Vite Frontend
```bash
cd dashboard/frontend
npm run dev
```
* **Interactive Dashboard UI**: [http://localhost:5173/](http://localhost:5173/)

---

## 4. What Is on the Dashboard

* **Header / Branding**: Product branding (**💧 JAL TWIN**) and Scenario Selector (`NORMAL`, `LEAK 1`..`LEAK 4`).
* **System Status Card**: Indicates real-time network state (`✓ NORMAL HYDRAULICS` or `🚨 LEAK ACTIVE`).
* **Average Network Pressure Card**: Mean hydraulic head ($m$) across all junctions for the selected timestep.
* **Total Network Outflow Card**: Aggregate system demand and outflow in $m^3/h$ and $m^3/s$.
* **Selected Element Card**: Displays inspected node pressure, demand, elevation, and sensor status on click.
* **Network Topology Digital Twin**: Canvas displaying Reservoirs ($R1$), Tanks ($T1$), Junctions ($J1..J15$), Sparse Sensors ($~30\%$ dominating set), Pipe Links ($P1..P23$), and pulsating Injected Leak Nodes during active windows.
* **Timeline & Scrubber**: 24-hour simulation slider ($00:00$ to $24:00$ at 300s intervals) with Play/Pause, Reset, and Speed controls ($1\times, 2\times, 5\times, 10\times$). A distinct band highlights the active leak window.
* **Leak Telemetry Details (Ground Truth)**: Target pipe, physical injected leak node, active window, orifice area, and physics-derived water loss rates.
* **P3 Anomaly Localization**: Real primary suspected junction, alternate candidates, anomaly Z-score, localization method, and model reliability warnings.
  > **Important**: The *physically injected simulation leak node* (e.g. `P18_leak_node` on link `P18`) is ground-truth simulation geometry, whereas *P3 localization* (e.g. `J6`) represents the model's inferred candidate junction derived from sparse hydraulic telemetry residuals. They represent ground truth vs. model inference.
* **P4 Valve Isolation Plan**: Automated safety recommendation status, valves to close, network disruption risk %, ordered operator action steps, and safety cautions.
* **P4 Alert Preview**: Live formatted operational alert text with clear indication of deterministic standard formatting vs. live LLM briefing.

---

## 5. Scenarios

The dashboard supports 5 hydraulic scenarios from the simulation dataset:

| Scenario | Pipe | Injected Leak Node | Leak Active Window | Split | Description |
|:---|:---:|:---:|:---:|:---:|:---|
| **NORMAL** | — | — | — | `train` | Baseline operation with zero leaks (no anomalies) |
| **LEAK 1** | `P5` | `P5_leak_node` | 06:00 – 18:00 (21600s – 64800s) | `train` | Small leak on branch `P5` ($0.003\text{ m}^2$) |
| **LEAK 2** | `P12` | `P12_leak_node`| 04:00 – 20:00 (14400s – 72000s) | `train` | Large rupture near tank on `P12` ($0.008\text{ m}^2$) |
| **LEAK 3** | `P2` | `P2_leak_node` | 02:00 – 22:00 (7200s – 79200s) | `train` | Major rupture near reservoir on `P2` ($0.010\text{ m}^2$) |
| **LEAK 4** | `P18` | `P18_leak_node`| 08:00 – 16:00 (28800s – 57600s) | `test` | Held-out test leak on loop link `P18` ($0.003\text{ m}^2$) |

---

## 6. Data Provenance: Real Pipeline vs. Fallback

| Component | Source / Engine | Provenance Type |
|:---|:---|:---|
| **Network Topology & Geometry** | `simulation/data/*` (Parquet/CSV) | Ground-truth simulation |
| **Pressure, Head, Link Flows, Demand** | EPANET 2.2 / WNTR solver | Ground-truth simulation |
| **Leak Metadata (Window, Pipe, Area)** | `scenario_metadata.csv` | Ground-truth simulation |
| **Leak Flow & Water Loss Rate** | Torricelli physics formula ($Q = C_d A \sqrt{2gP}$) | Physics-derived calculation |
| **Anomaly Candidate & Alternates** | `anomaly/artifacts/pipeline_output.json` | **Real P3 GNN Pipeline** |
| **Anomaly Score (Z) & Reliability Note** | `anomaly/artifacts/pipeline_output.json` | **Real P3 GNN Pipeline** |
| **Severity & Safety Evaluation** | `agent.rules.OperationalRuleEngine` | **Real P4 Agent Engine** |
| **Valve Closures & Disruption %** | `agent.schema.LeakIncident` & `agent.rules` | **Real P4 Agent Engine** |
| **Field Directives & Safety Cautions** | `agent.rules.OperationalRuleEngine` | **Real P4 Agent Engine** |
| **Operational Alert Message** | `agent.alert_formatter.AlertFormatter` | **Real P4 Agent Engine** |
| **Baseline `NORMAL` / Missing P3 Fallback** | `dashboard/backend/adapter.py` | P5 Deterministic Fallback |

### Fallback Mode Explained
If the P3 artifact file is absent or the selected scenario is not present in P3's output (such as `NORMAL`), P5 automatically and cleanly activates its built-in fallback branch:
* Clearly badged in the UI as **`P5 DEMO DERIVED`**, **`P5 Demo Recommendation`**, and **`Demo Alert Preview`**.
* Ensures the dashboard remains completely crash-resilient while preserving total transparency regarding data origin.

---

## 7. P3 / P4 Integration Details

1. **P3 Artifact Consumption**:
   * File path: `anomaly/artifacts/pipeline_output.json`
   * Scenarios indexed: `leak_1`, `leak_2`, `leak_3`, `leak_4`.
   * Matched directly by `scenario_id` at runtime.
2. **P4 Runtime Invocation**:
   * P4 does not require a static pre-rendered text artifact.
   * `dashboard/backend/adapter.py` directly executes `LeakIncident.from_dict()`, `OperationalRuleEngine.evaluate_incident()`, and `AlertFormatter.generate_alert()`.
   * Evaluates safety disruption thresholds (e.g. holding closure when disruption exceeds 25%, as observed in `LEAK 2` and `LEAK 3`).

---

## 8. Recommended Demo Flow (2-Minute Walkthrough)

1. **Launch Services**: Start backend on port `8000` and frontend on port `5173`.
2. **Open Application**: Navigate to [http://localhost:5173/](http://localhost:5173/).
3. **Select Held-out Test Scenario (`LEAK 4`)**:
   * Choose **`LEAK 4`** from the scenario dropdown.
4. **Scrub to Active Leak Window ($t = \text{10:00}$ / 36,000s)**:
   * **System Status**: Switches to `🚨 LEAK ACTIVE`.
   * **Ground-Truth Physical Leak**: Pulsing red leak node `P18_leak_node` on pipe `P18`.
   * **Physics Water Loss**: Leak Flow $\approx 0.03152\text{ m}^3/\text{s}$ ($113.46\text{ m}^3/\text{h}$).
   * **P3 Localization Panel**: Displays real P3 candidate `J6` with Anomaly Score $Z = 1.177$ and candidate reliability notice.
   * **P4 Valve Isolation Panel**: Shows auto-recommended isolation plan with valves `P11, P6` ($6.7\%$ network disruption).
   * **P4 Alert Preview**: Shows full formatted field alert directive.
5. **Scrub to Inactive Window ($t = \text{16:00}$ / 57,600s)**:
   * Observe leak window close (half-open interval $[08:00, 16:00)$).
   * System status returns to `✓ NORMAL HYDRAULICS`, with water loss dropping to $0.00\text{ m}^3/\text{h}$.
6. **Inspect Safety-Gated Incident (`LEAK 2`)**:
   * Switch to **`LEAK 2`**.
   * Observe P4 decision engine flag: Auto-recommendation is **held (`NO (Manual Hold)`)** because isolating `J2` would disrupt $100\%$ of downstream network junctions.
7. **Inspect Baseline Scenario (`NORMAL`)**:
   * Switch to **`NORMAL`** $\rightarrow$ Clean baseline hydraulics with zero anomalies across the full 24 hours.

---

## 9. Important Verified Benchmarks

For **`LEAK 4`** at **10:00 (timestep 36000s)**:
* **Target Pipe**: `P18`
* **Injected Leak Node**: `P18_leak_node` (Node Index 17)
* **Simulated Pressure at Leak Node**: $10.0\text{ m}$
* **Physics-Derived Leak Flow ($Q$)**: $\approx 0.03152\text{ m}^3/\text{s}$
* **Estimated Hourly Water Loss**: $\approx 113.46\text{ m}^3/\text{h}$
* **Active Leak Interval**: $[28800\text{ s}, 57600\text{ s})$ ($08:00$ to $16:00$)
* **At 16:00 ($t = 57600\text{ s}$)**: Leak becomes inactive; flow and water loss return to $0.00$.

---

## 10. Offline / Deployment Notes

* **Zero External Font CDN Dependencies**: Google Fonts links have been completely removed from `index.html`.
* **System UI Font Stacks**: The UI uses fast, native offline system typography (`-apple-system`, `BlinkMacSystemFont`, `Segoe UI`, `Roboto`, `ui-monospace`, `SFMono-Regular`, `Consolas`).
* **Offline Operation**: Once `npm` and `pip` packages are installed locally, the dashboard runs entirely offline without requiring internet access.

---

## 11. Troubleshooting

* **Backend Changes Not Reflected**:
  Ensure the backend is started with `--reload`:
  ```bash
  python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
  ```
* **Port Conflicts**:
  If port 8000 or 5173 is occupied, specify alternative ports via `--port <PORT>` for uvicorn or `--port <PORT>` in Vite.
* **Missing Upstream Artifact**:
  If `anomaly/artifacts/pipeline_output.json` is missing, the backend will automatically use its internal P5 fallback without crashing.

---

## 12. Scope & Technical Integrity

This dashboard is a **hackathon digital twin MVP**:
* Genuinely integrates **P1 hydraulic simulation data**, **P3 GNN anomaly localization**, and **P4 agent decision logic**.
* Transparently distinguishes ground-truth simulation physics from inferred ML candidate localization.
* Clearly distinguishes live P3/P4 pipeline execution from deterministic fallback modes.
* Does not simulate or claim unbuilt external services (e.g. real SMS/telephony gateways).

