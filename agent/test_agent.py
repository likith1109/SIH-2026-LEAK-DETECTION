"""
P4 Agent Unit & Integration Tests

Validates P4 schema parsing, rules evaluation, deterministic alert formatting,
candidate shortlist disclaimers, regional guidance, output JSON export,
and safety constraints across benchmark scenarios.
"""

import os
import json
import unittest
from .schema import LeakIncident
from .rules import OperationalRuleEngine
from .alert_formatter import AlertFormatter
from .main import run_p4_agent_pipeline, DEFAULT_OUTPUT_DIR


class TestP4AgentFlow(unittest.TestCase):

    def setUp(self):
        self.mock_leak_1 = {
            "scenario_id": "leak_1",
            "leak_localization": {
                "primary_candidate": "J5",
                "alternate_candidates": ["J6", "J2"],
                "primary_anomaly_score_z": 1.484,
                "method": "per-node z-score vs normal-scenario baseline",
                "candidate_reliability_note": None,
            },
            "valve_isolation": {
                "status": "ok",
                "auto_recommended": True,
                "valves_to_close": ["P5"],
                "network_disruption_pct": 6.7,
                "message": "Localized, low-disruption isolation plan (6.7% of network affected).",
            },
            "assumptions": ["Valves assumed present."],
        }

        self.mock_leak_2 = {
            "scenario_id": "leak_2",
            "leak_localization": {
                "primary_candidate": "J2",
                "alternate_candidates": ["J6", "J8"],
                "primary_anomaly_score_z": 0.969,
                "method": "per-node z-score vs normal-scenario baseline",
                "candidate_reliability_note": "J2 is a node flagged as chronically hard-to-predict.",
            },
            "valve_isolation": {
                "status": "high_disruption_flagged",
                "auto_recommended": False,
                "valves_to_close": [],
                "network_disruption_pct": 100.0,
                "message": "Isolating J2 would disrupt 100.0% of the network.",
            },
            "assumptions": ["Isolation plans >25% are NOT auto-recommended."],
        }

    def test_schema_parsing(self):
        incident_1 = LeakIncident.from_dict(self.mock_leak_1)
        self.assertEqual(incident_1.scenario_id, "leak_1")
        self.assertEqual(incident_1.leak_localization.primary_candidate, "J5")
        self.assertTrue(incident_1.valve_isolation.auto_recommended)
        self.assertEqual(incident_1.valve_isolation.valves_to_close, ["P5"])

        incident_2 = LeakIncident.from_dict(self.mock_leak_2)
        self.assertEqual(incident_2.scenario_id, "leak_2")
        self.assertEqual(incident_2.leak_localization.primary_candidate, "J2")
        self.assertFalse(incident_2.valve_isolation.auto_recommended)
        self.assertEqual(incident_2.valve_isolation.valves_to_close, [])

    def test_rules_engine_leak_1(self):
        incident_1 = LeakIncident.from_dict(self.mock_leak_1)
        res = OperationalRuleEngine.evaluate_incident(incident_1)
        self.assertTrue(res["auto_recommended"])
        self.assertEqual(res["valves_to_close"], ["P5"])
        self.assertIn("Close isolation valve(s): P5", res["actions"][0])
        self.assertIn("REGIONAL OPERATOR ALERT", res["regional_alert"])
        self.assertIn("Primary=J5, Alternates=J6, J2", res["shortlist_disclaimer"])

    def test_rules_engine_leak_2_high_disruption_flag(self):
        incident_2 = LeakIncident.from_dict(self.mock_leak_2)
        res = OperationalRuleEngine.evaluate_incident(incident_2)
        self.assertFalse(res["auto_recommended"])
        self.assertEqual(res["valves_to_close"], [])
        self.assertIn("HOLD AUTOMATIC VALVE CLOSURE", res["actions"][0])
        self.assertEqual(res["severity_code"], "CRITICAL")
        self.assertIn("High Disruption Risk", res["regional_alert"])
        self.assertTrue(any("J2 is a node flagged as chronically hard-to-predict" in c for c in res["cautions"]))

    def test_alert_formatter_output(self):
        formatter = AlertFormatter(use_llm_if_available=False)
        incident_1 = LeakIncident.from_dict(self.mock_leak_1)
        alert_res = formatter.generate_alert(incident_1)

        self.assertIn("JALRAKSHAK WATER LEAK INCIDENT REPORT", alert_res["alert_text"])
        self.assertIn("Primary Candidate   : J5", alert_res["alert_text"])
        self.assertIn("Valves to Close     : P5", alert_res["alert_text"])
        self.assertIn("SHORTLIST DISCLAIMER", alert_res["alert_text"])
        self.assertIn("REGIONAL OPERATOR NOTICE", alert_res["alert_text"])
        self.assertFalse(alert_res["llm_used"])

    def test_end_to_end_pipeline_and_json_export(self):
        p3_mock = [self.mock_leak_1, self.mock_leak_2]
        outputs = run_p4_agent_pipeline(p3_mock)
        self.assertEqual(len(outputs), 2)

        out_file = os.path.join(DEFAULT_OUTPUT_DIR, "p4_alerts.json")
        self.assertTrue(os.path.exists(out_file))

        with open(out_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(len(data), 2)
        self.assertEqual(data[0]["primary_candidate"], "J5")
        self.assertIn("shortlist_disclaimer", data[0])
        self.assertIn("regional_alert", data[0])


if __name__ == "__main__":
    unittest.main()
