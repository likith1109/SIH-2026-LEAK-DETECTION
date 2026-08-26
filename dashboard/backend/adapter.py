"""
P5 Data Adapter
Reads simulation/data Parquet/CSV files and provides cleanly formatted JSON structures for the dashboard.
Includes clearly isolated demo-derived logic for P3 (anomaly detection) and P4 (isolation & alerts)
since upstream P3/P4 standalone modules are not yet in the repository.
"""

import os
import glob
import json
import sys
import pandas as pd
import numpy as np

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SIM_DATA_DIR = os.path.join(BASE_DIR, "simulation", "data")
TRAIN_DIR = os.path.join(SIM_DATA_DIR, "train")
TEST_DIR = os.path.join(SIM_DATA_DIR, "test")
ANOMALY_ARTIFACT_PATH = os.path.join(BASE_DIR, "anomaly", "artifacts", "pipeline_output.json")

# Ensure agent module is importable
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

try:
    from agent.schema import LeakIncident
    from agent.alert_formatter import AlertFormatter
    from agent.rules import OperationalRuleEngine
    AGENT_AVAILABLE = True
except Exception:
    AGENT_AVAILABLE = False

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

def _load_p3_artifact_data():
    """Helper to load P3 pipeline output JSON."""
    if os.path.exists(ANOMALY_ARTIFACT_PATH):
        try:
            with open(ANOMALY_ARTIFACT_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    return {item.get("scenario_id"): item for item in data if isinstance(item, dict) and "scenario_id" in item}
        except Exception:
            return None
    return None

def get_anomaly_and_action_details(scenario_id: str, timestep: int = None):
    """
    Returns anomaly details, valve isolation recommendations, and operational alert preview.
    Uses real P3 (GNN anomaly localization) and P4 (operational agent rules & alert formatter)
    when available, and falls back to deterministic P5 demo derivations when missing or for normal scenarios.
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

    # Ground-truth simulation values
    leak_pipe = meta.get("leak_pipe_name")
    leak_node = meta.get("leak_node_name")
    leak_area = meta.get("leak_area_m2", 0.0) or 0.0

    simulation_truth = {
        "leak_pipe": leak_pipe,
        "leak_node": leak_node,
        "leak_area_m2": leak_area,
        "leak_start_s": leak_start,
        "leak_end_s": leak_end,
        "active_window_str": f"{leak_start//3600:02d}:00 - {leak_end//3600:02d}:00" if has_leak else "N/A"
    }

    # =========================================================================
    # 1. ATTEMPT REAL P3 + P4 INTEGRATION PATH
    # =========================================================================
    p3_scenarios = _load_p3_artifact_data()
    if p3_scenarios and scenario_id in p3_scenarios and AGENT_AVAILABLE:
        try:
            raw_p3_item = p3_scenarios[scenario_id]
            incident = LeakIncident.from_dict(raw_p3_item)
            formatter = AlertFormatter(use_llm_if_available=False) # offline deterministic formatting
            alert_res = formatter.generate_alert(incident)
            eval_res = alert_res["evaluation"]

            p3_loc = incident.leak_localization
            p4_iso = incident.valve_isolation

            return {
                "scenario_id": scenario_id,
                "has_leak": has_leak,
                "is_leak_active": is_active,
                "source": "P3_P4_PIPELINE",
                "is_p3_p4_live": True,
                "simulation_truth": simulation_truth,
                "p3_localization": {
                    "primary_candidate": p3_loc.primary_candidate,
                    "alternate_candidates": p3_loc.alternate_candidates,
                    "anomaly_score_z": p3_loc.primary_anomaly_score_z,
                    "method": p3_loc.method,
                    "reliability_note": p3_loc.candidate_reliability_note
                },
                "p4_isolation": {
                    "status": p4_iso.status,
                    "auto_recommended": eval_res["auto_recommended"],
                    "valves_to_close": eval_res["valves_to_close"],
                    "disruption_pct": eval_res["disruption_pct"],
                    "message": p4_iso.message,
                    "actions": eval_res["actions"],
                    "cautions": eval_res["cautions"]
                },
                "p4_alert": {
                    "alert_text": alert_res["alert_text"],
                    "llm_briefing": alert_res.get("llm_briefing"),
                    "llm_used": alert_res.get("llm_used", False),
                    "severity": eval_res["severity"],
                    "severity_code": eval_res["severity_code"]
                },
                # Backward-compatibility wrappers so older consumer keys continue resolving
                "p5_demo_derived_anomaly": {
                    "status": "ANOMALY_DETECTED" if is_active else ("SCHEDULED_LEAK_INACTIVE" if has_leak else "NORMAL"),
                    "severity": eval_res["severity_code"],
                    "severity_basis": f"P3 Z-Score = {p3_loc.primary_anomaly_score_z:.3f} on {p3_loc.primary_candidate}",
                    "note": "Real P3 Anomaly & Localization Output."
                },
                "p5_demo_recommendation": {
                    "label": "P4 Operational Recommendation",
                    "target_pipe": eval_res["valves_to_close"][0] if eval_res["valves_to_close"] else None,
                    "isolated_segment": f"Candidate Node: {p3_loc.primary_candidate}",
                    "action_steps": eval_res["actions"],
                    "note": f"P4 Isolation Plan (Disruption: {eval_res['disruption_pct']}%)"
                },
                "p5_demo_alert_preview": {
                    "label": "P4 Live Alert Preview",
                    "text": alert_res["alert_text"],
                    "note": "Generated by P4 Alert Engine (Deterministic Standard)."
                }
            }
        except Exception as err:
            # On any parsing or formatting exception, cleanly fall through to fallback path
            pass

    # =========================================================================
    # 2. FALLBACK PATH (P5 Demo-Derived logic for NORMAL or missing P3/P4)
    # =========================================================================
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

    # Determine severity based on actual leak orifice area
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

    # Deterministic alert text (clearly marked as Demo Alert Preview)
    if has_leak:
        start_h = leak_start // 3600
        end_h = leak_end // 3600
        alert_preview = (
            f"[DEMO ALERT PREVIEW]\n"
            f"Event: Anomaly detected on pipe {leak_pipe} (Node {leak_node})\n"
            f"Active Window: {start_h:02d}:00 to {end_h:02d}:00 (Timestep {leak_start}s-{leak_end}s)\n"
            f"Orifice Size: {leak_area*10000:.1f} cm2 | Severity: {severity}\n"
            f"Recommended Protocol: Isolate pipe {leak_pipe} between junctions {endpoints[0]} and {endpoints[1]}."
        )
    else:
        alert_preview = "[DEMO ALERT PREVIEW] System operating within normal hydraulic tolerances. No anomalies detected."

    return {
        "scenario_id": scenario_id,
        "has_leak": has_leak,
        "is_leak_active": is_active,
        "source": "P5_FALLBACK",
        "is_p3_p4_live": False,
        "simulation_truth": simulation_truth,
        "p5_demo_derived_anomaly": {
            "status": "ANOMALY_DETECTED" if is_active else ("SCHEDULED_LEAK_INACTIVE" if has_leak else "NORMAL"),
            "severity": severity,
            "severity_basis": severity_justification,
            "note": "P5-derived demo state based on ground-truth active window & pressure characteristics. Upstream P3 module not yet plugged in."
        },
        "p5_demo_recommendation": {
            "label": "P5 Demo Recommendation",
            "target_pipe": leak_pipe,
            "isolated_segment": f"{endpoints[0]} <-> {endpoints[1]}" if endpoints else None,
            "action_steps": isolation_steps,
            "note": "Derived from static network graph connectivity. Upstream P4 decision support module not yet plugged in."
        },
        "p5_demo_alert_preview": {
            "label": "Demo Alert Preview",
            "text": alert_preview,
            "note": "Deterministic template preview from simulation metadata. Not generated by external LLM."
        }
    }
