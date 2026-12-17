"""
P5 Data Adapter
Reads simulation/data Parquet/CSV files and provides cleanly formatted JSON structures for the dashboard.
Includes clearly isolated demo-derived logic for P3 (anomaly detection) and P4 (isolation & alerts)
since upstream P3/P4 standalone modules are not yet in the repository.
"""

import os
import glob
import json
import pandas as pd
import numpy as np

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SIM_DATA_DIR = os.path.join(BASE_DIR, "simulation", "data")
TRAIN_DIR = os.path.join(SIM_DATA_DIR, "train")
TEST_DIR = os.path.join(SIM_DATA_DIR, "test")

# Paths to real P3 and P4 outputs
P3_ARTIFACT_PATH = os.path.join(BASE_DIR, "anomaly", "artifacts", "pipeline_output.json")
P4_ALERT_DIR = os.path.join(BASE_DIR, "agent", "output")


def _load_p3_data(scenario_id):
    """Load P3 pipeline output for a scenario if available."""
    if not os.path.exists(P3_ARTIFACT_PATH):
        return None
    with open(P3_ARTIFACT_PATH, "r") as f:
        data = json.load(f)
    for item in data:
        if item.get("scenario_id") == scenario_id:
            return item
    return None


def _load_p4_alert(scenario_id):
    """Load P4 generated alert for a scenario if available."""
    path = os.path.join(P4_ALERT_DIR, f"{scenario_id}_alert.json")
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return None

# Base 17 nodes in canonical EPANET order:
# R1, T1, J1..J15
BASE_NODE_NAMES = [
    "R1", "T1",
    "J1", "J2", "J3", "J4", "J5",
    "J6", "J7", "J8", "J9", "J10",
    "J11", "J12", "J13", "J14", "J15"
]

# Base 23 pipes in canonical EPANET order:
BASE_LINK_NAMES = [
    "P1", "P2", "P3", "P4", "P5", "P6", "P7", "P8", "P9", "P10",
    "P11", "P12", "P13", "P14", "P15", "P16", "P17", "P18", "P19", "P20",
    "P21", "P22", "P23"
]

# Standard fixed ~30% dominating sensor set (deterministic for demo consistency)
# Sensors: R1 (idx 0), T1 (idx 1), J2 (idx 3), J7 (idx 8), J11 (idx 12), J14 (idx 15)
DEFAULT_SENSOR_INDICES = {0, 1, 3, 8, 12, 15}

def get_scenario_metadata(scenario_id: str):
    """Load metadata row for a scenario from train or test CSV."""
    for split_dir in [TRAIN_DIR, TEST_DIR]:
        csv_path = os.path.join(split_dir, "scenario_metadata.csv")
        if os.path.exists(csv_path):
            df = pd.read_csv(csv_path)
            matches = df[df["scenario_id"] == scenario_id]
            if not matches.empty:
                row = matches.iloc[0].to_dict()
                # Clean NaNs
                for k, v in row.items():
                    if pd.isna(v):
                        row[k] = None
                return row
    return {
        "scenario_id": scenario_id,
        "leak_pipe_name": None,
        "leak_node_name": None,
        "leak_area_m2": 0.0,
        "leak_start_s": 0,
        "leak_end_s": 0,
        "split": "train" if scenario_id != "leak_4" else "test"
    }

def get_available_scenarios():
    """List all available scenarios with their basic metadata."""
    scenarios = []
    for split_dir in [TRAIN_DIR, TEST_DIR]:
        csv_path = os.path.join(split_dir, "scenario_metadata.csv")
        if os.path.exists(csv_path):
            df = pd.read_csv(csv_path)
            for _, row in df.iterrows():
                sc_id = str(row["scenario_id"])
                has_leak = pd.notna(row["leak_pipe_name"]) and str(row["leak_pipe_name"]).strip() != ""
                scenarios.append({
                    "scenario_id": sc_id,
                    "name": sc_id.replace("_", " ").upper(),
                    "has_leak": bool(has_leak),
                    "leak_pipe": row["leak_pipe_name"] if has_leak else None,
                    "leak_node": row["leak_node_name"] if has_leak else None,
                    "leak_start_s": int(row["leak_start_s"]) if pd.notna(row["leak_start_s"]) else 0,
                    "leak_end_s": int(row["leak_end_s"]) if pd.notna(row["leak_end_s"]) else 0,
                    "split": row.get("split", "train")
                })
    # Sort: normal first, then leak_1..leak_4
    scenarios.sort(key=lambda x: (x["has_leak"], x["scenario_id"]))
    return scenarios

def _get_scenario_dir(scenario_id: str):
    """Find directory containing the scenario data."""
    if os.path.exists(os.path.join(TEST_DIR, f"graph_structure_{scenario_id}.parquet")):
        return TEST_DIR
    return TRAIN_DIR

def load_graph_structure(scenario_id: str):
    """Load network nodes, links, coordinates, and sensor placement."""
    s_dir = _get_scenario_dir(scenario_id)
    path = os.path.join(s_dir, f"graph_structure_{scenario_id}.parquet")
    if not os.path.exists(path):
        raise FileNotFoundError(f"Graph structure not found: {path}")

    df = pd.read_parquet(path)
    row = df.iloc[0]

    src_list = list(row["edge_index_src"])
    dst_list = list(row["edge_index_dst"])
    diam_list = list(row["edge_attr_diameter"])
    len_list = list(row["edge_attr_length"])
    rough_list = list(row["edge_attr_roughness"])
    valve_list = list(row["edge_attr_is_valve"])

    coords_x = list(row["node_coords_x"])
    coords_y = list(row["node_coords_y"])
    node_types = list(row["node_type"])  # 0=junction, 1=tank, 2=reservoir
    elevations = list(row["elevation"])

    meta = get_scenario_metadata(scenario_id)
    leak_node_name = meta.get("leak_node_name")

    nodes = []
    for idx in range(len(coords_x)):
        n_type_code = int(node_types[idx])
        if idx < len(BASE_NODE_NAMES):
            name = BASE_NODE_NAMES[idx]
        elif leak_node_name:
            name = leak_node_name
        else:
            name = f"LeakNode_{idx}"

        type_str = "reservoir" if n_type_code == 2 else ("tank" if n_type_code == 1 else "junction")
        is_leak_node_type = (idx >= len(BASE_NODE_NAMES))

        nodes.append({
            "idx": idx,
            "id": name,
            "label": name,
            "type": "leak_node" if is_leak_node_type else type_str,
            "x": float(coords_x[idx]),
            "y": float(coords_y[idx]),
            "elevation": float(elevations[idx]),
            "is_sensor": (idx in DEFAULT_SENSOR_INDICES),
            "is_leak_candidate": is_leak_node_type
        })

    links = []
    for e_idx in range(len(src_list)):
        u = int(src_list[e_idx])
        v = int(dst_list[e_idx])
        is_valve = bool(valve_list[e_idx] == 1)

        # Name link
        if e_idx < len(BASE_LINK_NAMES):
            link_name = BASE_LINK_NAMES[e_idx]
        else:
            link_name = f"Link_{e_idx}"

        links.append({
            "idx": e_idx,
            "id": link_name,
            "source": u,
            "target": v,
            "source_id": nodes[u]["id"] if u < len(nodes) else f"N{u}",
            "target_id": nodes[v]["id"] if v < len(nodes) else f"N{v}",
            "diameter": float(diam_list[e_idx]),
            "length": float(len_list[e_idx]),
            "roughness": float(rough_list[e_idx]),
            "is_valve": is_valve
        })

    return {
        "scenario_id": scenario_id,
        "metadata": meta,
        "nodes": nodes,
        "links": links
    }

def load_timeseries_frame(scenario_id: str, timestep: int):
    """Load telemetry for a specific timestep and scenario."""
    s_dir = _get_scenario_dir(scenario_id)
    node_pq = os.path.join(s_dir, f"node_timeseries_{scenario_id}.parquet")
    link_pq = os.path.join(s_dir, f"link_timeseries_{scenario_id}.parquet")

    if not os.path.exists(node_pq):
        raise FileNotFoundError(f"Node timeseries not found: {node_pq}")

    df_node = pd.read_parquet(node_pq)
    # Available timesteps
    all_timesteps = sorted(df_node["timestep"].unique().tolist())
    if timestep not in all_timesteps:
        # Snap to closest
        closest_t = min(all_timesteps, key=lambda x: abs(x - timestep))
        timestep = int(closest_t)

    node_step = df_node[df_node["timestep"] == timestep]

    link_data = []
    if os.path.exists(link_pq):
        df_link = pd.read_parquet(link_pq)
        link_step = df_link[df_link["timestep"] == timestep]
        for _, r in link_step.iterrows():
            link_data.append({
                "link_idx": int(r["link_idx"]),
                "flowrate": float(r["flowrate"]),
                "velocity": float(r["velocity"]),
                "headloss": float(r.get("headloss", 0.0)),
                "status": int(r.get("status", 1)),
                "is_leak_pipe": bool(r.get("is_leak_pipe", False))
            })

    meta = get_scenario_metadata(scenario_id)
    leak_start = meta.get("leak_start_s", 0)
    leak_end = meta.get("leak_end_s", 0)
    leak_area = meta.get("leak_area_m2", 0.0) or 0.0
    has_leak = bool(meta.get("leak_pipe_name"))
    # Half-open interval [leak_start, leak_end)
    in_leak_window = bool(has_leak and (leak_start <= timestep < leak_end))

    # Physics-derived leak estimation:
    # Emitter coefficient: C = Cd * A * sqrt(2 * g), with Cd=0.75, g=9.81
    cd = 0.75
    g = 9.81
    emitter_coeff = cd * leak_area * np.sqrt(2.0 * g) if has_leak else 0.0

    nodes_telemetry = []
    total_demand = 0.0
    pressure_sum = 0.0
    leak_flow_m3s = 0.0

    for _, r in node_step.iterrows():
        n_idx = int(r["node_idx"])
        p = float(r["pressure"])
        d = float(r["demand"])
        h = float(r["head"])
        is_leak = bool(r.get("is_leak_node", False))

        # Dynamic leak discharge at leak node during active window
        node_leak_loss = 0.0
        if is_leak and in_leak_window and p > 0:
            node_leak_loss = float(emitter_coeff * np.sqrt(p))
            leak_flow_m3s = node_leak_loss

        total_demand += d
        pressure_sum += p

        nodes_telemetry.append({
            "node_idx": n_idx,
            "pressure": round(p, 3),
            "demand": round(d, 5),
            "head": round(h, 3),
            "leak_flow_m3s": round(node_leak_loss, 5),
            "is_leak_node": is_leak,
            "is_sensor": (n_idx in DEFAULT_SENSOR_INDICES)
        })

    estimated_loss_m3h = leak_flow_m3s * 3600.0
    avg_pressure = (pressure_sum / len(nodes_telemetry)) if nodes_telemetry else 0.0

    # Format human time HH:MM
    hours = timestep // 3600
    minutes = (timestep % 3600) // 60
    time_str = f"{hours:02d}:{minutes:02d}"

    return {
        "scenario_id": scenario_id,
        "timestep": timestep,
        "time_str": time_str,
        "all_timesteps": all_timesteps,
        "in_leak_window": in_leak_window,
        "metrics": {
            "avg_pressure_m": round(avg_pressure, 2),
            "total_demand_m3_s": round(total_demand, 5),
            "total_demand_m3_h": round(total_demand * 3600, 2),
            "leak_flow_m3s": round(leak_flow_m3s, 5),
            "estimated_loss_m3h": round(estimated_loss_m3h, 2),
            "leak_loss_basis": "Physics-derived leak estimate (C = Cd * A * sqrt(2g), Q = C * sqrt(P_leak))",
            "node_count": len(nodes_telemetry),
            "link_count": len(link_data)
        },
        "nodes": nodes_telemetry,
        "links": link_data
    }

def get_anomaly_and_action_details(scenario_id: str, timestep: int = None):
    """
    Returns anomaly details and isolation recommendations.
    Uses real P3/P4 outputs when available, falls back to demo-derived logic.
    """
    meta = get_scenario_metadata(scenario_id)
    has_leak = bool(meta.get("leak_pipe_name"))
    leak_start = meta.get("leak_start_s", 0)
    leak_end = meta.get("leak_end_s", 0)

    is_active = False
    if has_leak and timestep is not None:
        # Half-open interval [leak_start, leak_end)
        is_active = (leak_start <= timestep < leak_end)
    elif has_leak:
        is_active = True

    # Derive connected junctions for isolation plan (fallback topology)
    leak_pipe = meta.get("leak_pipe_name")
    leak_node = meta.get("leak_node_name")

    # Mapping of pipes to endpoints from simulation network topology
    pipe_endpoints = {
        "P1": ("R1", "J1"),
        "P2": ("J1", "J2"),
        "P3": ("J2", "J3"),
        "P4": ("J3", "J4"),
        "P5": ("J4", "J5"),
        "P6": ("J1", "J6"),
        "P7": ("J2", "J7"),
        "P8": ("J3", "J8"),
        "P9": ("J4", "J9"),
        "P10": ("J2", "T1"),
        "P11": ("J6", "J7"),
        "P12": ("J7", "J8"),
        "P13": ("J8", "J9"),
        "P14": ("J7", "J10"),
        "P15": ("J10", "J11"),
        "P16": ("J11", "J8"),
        "P17": ("J11", "J12"),
        "P18": ("J12", "J9"),
        "P19": ("J10", "J13"),
        "P20": ("J11", "J14"),
        "P21": ("J12", "J15"),
        "P22": ("J13", "J14"),
        "P23": ("J14", "J15"),
    }

    endpoints = pipe_endpoints.get(leak_pipe, ("Unknown_A", "Unknown_B")) if leak_pipe else None

    # --- Try to load real P3 data ---
    p3_data = _load_p3_data(scenario_id)
    if p3_data:
        # Use real P3 anomaly detection results
        loc = p3_data.get("leak_localization", {})
        iso = p3_data.get("valve_isolation", {})
        anomaly_data_source = "p3_real"

        primary_candidate = loc.get("primary_candidate", "UNKNOWN")
        alternate_candidates = loc.get("alternate_candidates", [])
        primary_anomaly_score_z = loc.get("primary_anomaly_score_z", 0.0)
        candidate_reliability_note = loc.get("candidate_reliability_note")

        # Real valve isolation results
        auto_recommended = iso.get("auto_recommended", False)
        valves_to_close = iso.get("valves_to_close", [])
        network_disruption_pct = iso.get("network_disruption_pct", 0.0)
        isolation_message = iso.get("message", "")

        # Build anomaly status from real data
        if is_active:
            status = "ANOMALY_DETECTED"
        elif has_leak:
            status = "SCHEDULED_LEAK_INACTIVE"
        else:
            status = "NORMAL"

        # Severity from P3 (or fallback to area-based)
        # We'll keep the area-based severity as a fallback, but P3 doesn't provide severity directly.
        # Use the same area-based logic for consistency.
        leak_area = meta.get("leak_area_m2", 0.0)
        if leak_area >= 0.008:
            severity = "HIGH"
            severity_justification = f"Derived from simulated leak area {leak_area*10000:.1f} cm² (large rupture near trunk)"
        elif leak_area >= 0.004:
            severity = "MEDIUM"
            severity_justification = f"Derived from simulated leak area {leak_area*10000:.1f} cm² (moderate rupture)"
        elif leak_area > 0:
            severity = "LOW"
            severity_justification = f"Derived from simulated leak area {leak_area*10000:.1f} cm² (small branch orifice)"
        else:
            severity = "NORMAL"
            severity_justification = "Baseline scenario - no anomaly"

        # Isolation steps from real P4 valves_to_close
        isolation_steps = []
        if auto_recommended and valves_to_close:
            isolation_steps = [
                f"Close isolation valve(s): {', '.join(valves_to_close)}",
                f"Inspect primary candidate junction node {primary_candidate} and connecting pipe segments.",
                f"Dispatch field repair crew to verify local physical pressure drops."
            ]
        else:
            isolation_steps = [
                "HOLD AUTOMATIC VALVE CLOSURE - Disruption safety threshold exceeded.",
                f"Perform immediate manual verification at primary node {primary_candidate}."
            ]
            if alternate_candidates:
                isolation_steps.append(f"Cross-check secondary candidate nodes: {', '.join(alternate_candidates)}.")
            isolation_steps.append("Dispatch rapid-response sensor team prior to initiating major main shutdown.")

    else:
        # Fallback to demo-derived logic
        anomaly_data_source = "p5_demo_derived"

        # Determine severity based on actual leak orifice area
        leak_area = meta.get("leak_area_m2", 0.0)
        if leak_area >= 0.008:
            severity = "HIGH"
            severity_justification = f"Derived from simulated leak area {leak_area*10000:.1f} cm² (large rupture near trunk)"
        elif leak_area >= 0.004:
            severity = "MEDIUM"
            severity_justification = f"Derived from simulated leak area {leak_area*10000:.1f} cm² (moderate rupture)"
        elif leak_area > 0:
            severity = "LOW"
            severity_justification = f"Derived from simulated leak area {leak_area*10000:.1f} cm² (small branch orifice)"
        else:
            severity = "NORMAL"
            severity_justification = "Baseline scenario - no anomaly"

        # Isolation plan (P5 Demo Recommendation based on network graph topology)
        isolation_steps = []
        if has_leak and endpoints:
            isolation_steps = [
                f"Close upstream isolation valve near {endpoints[0]} on pipe {leak_pipe}",
                f"Close downstream isolation boundary valve near {endpoints[1]}",
                f"Monitor tank T1 and junction pressure stability across bypass branches",
                f"Dispatch maintenance crew to pipe segment {leak_pipe} ({endpoints[0]} -> {endpoints[1]})"
            ]

        # For fallback, we don't have primary_candidate etc.
        primary_candidate = "UNKNOWN"
        alternate_candidates = []
        primary_anomaly_score_z = 0.0
        candidate_reliability_note = None
        auto_recommended = False
        valves_to_close = []
        network_disruption_pct = 0.0
        isolation_message = ""

    # --- Try to load real P4 alert ---
    p4_alert = _load_p4_alert(scenario_id)
    if p4_alert:
        # Use real P4 alert text
        if p4_alert.get("llm_used"):
            alert_text = p4_alert.get("llm_briefing") or p4_alert.get("deterministic_alert", "")
        else:
            alert_text = p4_alert.get("deterministic_alert", "")
        alert_data_source = "p4_real"
        alert_note = "Generated by P4 agent (LLM-enhanced)" if p4_alert.get("llm_used") else "Generated by P4 agent (deterministic)"
    else:
        # Fallback deterministic alert preview
        if has_leak:
            start_h = leak_start // 3600
            end_h = leak_end // 3600
            alert_text = (
                f"[DEMO ALERT PREVIEW]\n"
                f"Event: Anomaly detected on pipe {leak_pipe} (Node {leak_node})\n"
                f"Active Window: {start_h:02d}:00 to {end_h:02d}:00 (Timestep {leak_start}s-{leak_end}s)\n"
                f"Orifice Size: {leak_area*10000:.1f} cm2 | Severity: {severity}\n"
                f"Recommended Protocol: Isolate pipe {leak_pipe} between junctions {endpoints[0]} and {endpoints[1]}."
            )
        else:
            alert_text = "[DEMO ALERT PREVIEW] System operating within normal hydraulic tolerances. No anomalies detected."
        alert_data_source = "p5_demo_derived"
        alert_note = "Deterministic template preview from simulation metadata. Not generated by external LLM."

    return {
        "scenario_id": scenario_id,
        "has_leak": has_leak,
        "is_leak_active": is_active,
        "anomaly_data_source": anomaly_data_source,
        "alert_data_source": alert_data_source,
        "simulation_truth": {
            "leak_pipe": leak_pipe,
            "leak_node": leak_node,
            "leak_area_m2": meta.get("leak_area_m2", 0.0),
            "leak_start_s": leak_start,
            "leak_end_s": leak_end,
            "active_window_str": f"{leak_start//3600:02d}:00 - {leak_end//3600:02d}:00" if has_leak else "N/A"
        },
        "anomaly": {
            "status": "ANOMALY_DETECTED" if is_active else ("SCHEDULED_LEAK_INACTIVE" if has_leak else "NORMAL"),
            "severity": severity,
            "severity_basis": severity_justification,
            "primary_candidate": primary_candidate,
            "alternate_candidates": alternate_candidates,
            "primary_anomaly_score_z": primary_anomaly_score_z,
            "candidate_reliability_note": candidate_reliability_note,
            "note": "Real P3 anomaly detection output" if anomaly_data_source == "p3_real" else "P5-derived demo state based on ground-truth active window & pressure characteristics."
        },
        "recommendation": {
            "label": "P4 Isolation Recommendation" if anomaly_data_source == "p3_real" else "P5 Demo Recommendation",
            "target_pipe": leak_pipe,
            "isolated_segment": f"{endpoints[0]} <-> {endpoints[1]}" if endpoints else None,
            "auto_recommended": auto_recommended,
            "valves_to_close": valves_to_close,
            "network_disruption_pct": network_disruption_pct,
            "isolation_message": isolation_message,
            "action_steps": isolation_steps,
            "note": "Real P4 valve isolation output" if anomaly_data_source == "p3_real" else "Derived from static network graph connectivity. Upstream P4 decision support module not yet plugged in."
        },
        "alert_preview": {
            "label": "P4 Alert Preview" if alert_data_source == "p4_real" else "Demo Alert Preview",
            "text": alert_text,
            "note": alert_note
        }
    }
