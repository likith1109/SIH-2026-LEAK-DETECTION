"""
P4 Agent Entry Point & CLI Demo

Loads P3 structured pipeline outputs (or fallback mock payload matching exact P3 contract),
runs incident validation, rule evaluation, and alert generation.

Usage:
  python3 -m agent.main
  python3 agent/main.py [optional_path_to_p3_json]
  python3 -m agent.main --dry-run
"""

import os
import sys
import json
import argparse
from typing import List, Dict, Any

# Support both module execution and direct script execution
if __package__ is None or __package__ == "":
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
    from agent.schema import LeakIncident
    from agent.alert_formatter import AlertFormatter
else:
    from .schema import LeakIncident
    from .alert_formatter import AlertFormatter

DEFAULT_P3_ARTIFACT = os.path.join(
    os.path.dirname(__file__), "..", "anomaly", "artifacts", "pipeline_output.json"
)

# Standard mock dataset matching exact P3 data contract (used if artifact is missing)
MOCK_P3_PAYLOAD = [
    {
        "scenario_id": "leak_1",
        "leak_localization": {
            "primary_candidate": "J5",
            "alternate_candidates": ["J6", "J2"],
            "primary_anomaly_score_z": 1.484,
            "method": "per-node z-score vs normal-scenario baseline, mean pressure+head residual",
            "candidate_reliability_note": None,
        },
        "valve_isolation": {
            "status": "ok",
            "auto_recommended": True,
            "valves_to_close": ["P5"],
            "network_disruption_pct": 6.7,
            "message": "Localized, low-disruption isolation plan (6.7% of network affected).",
        },
        "assumptions": [
            "Valves assumed present at both ends of every pipe.",
            "Isolation plans disrupting >25% are NOT auto-recommended.",
        ],
    },
    {
        "scenario_id": "leak_2",
        "leak_localization": {
            "primary_candidate": "J2",
            "alternate_candidates": ["J6", "J8"],
            "primary_anomaly_score_z": 0.969,
            "method": "per-node z-score vs normal-scenario baseline, mean pressure+head residual",
            "candidate_reliability_note": "J2 is a node flagged as chronically hard-to-predict by this baseline model across multiple scenarios -- treat with extra caution.",
        },
        "valve_isolation": {
            "status": "high_disruption_flagged",
            "auto_recommended": False,
            "valves_to_close": [],
            "network_disruption_pct": 100.0,
            "message": "Isolating J2 would disrupt 100.0% of the network (threshold: 25.0%). NOT auto-recommending closure. Recommend manual verification before acting.",
        },
        "assumptions": [
            "Valves assumed present at both ends of every pipe.",
            "Isolation plans disrupting >25% are NOT auto-recommended.",
        ],
    },
]


def load_p3_data(filepath: str) -> List[Dict[str, Any]]:
    """Loads P3 pipeline output JSON, or returns mock data if file is absent."""
    if os.path.exists(filepath):
        print(f"[P4 Agent] Loading P3 structured output from: {filepath}")
        with open(filepath, "r") as f:
            return json.load(f)
    else:
        print(f"[P4 Agent] File not found ({filepath}). Using mock P3 contract data.")
        return MOCK_P3_PAYLOAD


def run_p4_agent_pipeline(p3_data: List[Dict[str, Any]], use_llm: bool = True) -> List[Dict[str, Any]]:
    """Runs the end-to-end P4 alert generation pipeline on a list of P3 incident dicts."""
    formatter = AlertFormatter(use_llm_if_available=use_llm)
    alert_outputs = []

    print("\n" + "=" * 60)
    print("  JALRAKSHAK P4 AGENT / ALERT FLOW PIPELINE  ")
    print("=" * 60 + "\n")

    for raw_item in p3_data:
        incident = LeakIncident.from_dict(raw_item)
        alert_res = formatter.generate_alert(incident)
        alert_outputs.append(alert_res)

        print(alert_res["alert_text"])

        if alert_res.get("regional_alert"):
            print("\n" + "=" * 60)
            print("  REGIONAL ALERT (HINDI)")
            print("=" * 60)
            print(alert_res["regional_alert"])

        if alert_res["llm_used"]:
            print("\n[LLM] LLM OPERATOR BRIEFING:")
            print(alert_res["llm_briefing"])
            print("-" * 60)
        else:
            print("\n[INFO] [LLM Status: Offline / No API Key provided - Standard Deterministic Alert Used]")
            print("-" * 60)

        # Save alert to file
        output_dir = os.path.join(os.path.dirname(__file__), "output")
        os.makedirs(output_dir, exist_ok=True)
        output_file = os.path.join(output_dir, f"{incident.scenario_id}_alert.json")
        
        output_data = {
            "scenario_id": incident.scenario_id,
            "evaluation": alert_res["evaluation"],
            "deterministic_alert": alert_res["alert_text"],
            "regional_alert": alert_res.get("regional_alert", ""),
            "llm_used": alert_res["llm_used"]
        }
        
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(output_data, f, indent=2, ensure_ascii=False)
        
        print(f"\n[SAVED] Alert saved to: {output_file}")
        print("\n")

    return alert_outputs


def main():
    parser = argparse.ArgumentParser(description="JalRakshak P4 Agent - Leak Alert Generator")
    parser.add_argument("p3_file", nargs="?", default=DEFAULT_P3_ARTIFACT,
                        help="Path to P3 pipeline output JSON (optional)")
    parser.add_argument("--dry-run", action="store_true",
                        help="Run pipeline without live LLM API calls (deterministic only)")
    args = parser.parse_args()

    p3_data = load_p3_data(args.p3_file)
    use_llm = not args.dry_run
    run_p4_agent_pipeline(p3_data, use_llm=use_llm)


if __name__ == "__main__":
    main()