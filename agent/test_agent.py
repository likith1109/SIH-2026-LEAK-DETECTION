"""
P4 Agent Unit & Integration Tests

Validates P4 schema parsing, rules evaluation, deterministic alert formatting,
and safety constraints across benchmark scenarios.
"""

import unittest
from .schema import LeakIncident
from .rules import OperationalRuleEngine
from .alert_formatter import AlertFormatter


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

    def test_rules_engine_leak_2_high_disruption_flag(self):
        incident_2 = LeakIncident.from_dict(self.mock_leak_2)
        res = OperationalRuleEngine.evaluate_incident(incident_2)
        self.assertFalse(res["auto_recommended"])
        self.assertEqual(res["valves_to_close"], [])
        self.assertIn("HOLD AUTOMATIC VALVE CLOSURE", res["actions"][0])
        self.assertEqual(res["severity_code"], "CRITICAL")
        self.assertTrue(any("J2 is a node flagged as chronically hard-to-predict" in c for c in res["cautions"]))

    def test_alert_formatter_output(self):
        formatter = AlertFormatter(use_llm_if_available=False)
        incident_1 = LeakIncident.from_dict(self.mock_leak_1)
        alert_res = formatter.generate_alert(incident_1)

        self.assertIn("[ALERT] JALRAKSHAK WATER LEAK ALERT", alert_res["alert_text"])
        self.assertIn("Primary Node (P3)   : J5", alert_res["alert_text"])
        self.assertIn("Valves to Close     : P5", alert_res["alert_text"])
        self.assertFalse(alert_res["llm_used"])


if __name__ == "__main__":
    unittest.main()
