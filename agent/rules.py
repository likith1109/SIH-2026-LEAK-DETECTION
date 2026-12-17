"""
P4 Agent Rules Engine

Determines operational severity, risk status, and actionable operator steps
from a structured LeakIncident.
"""

from typing import List, Dict, Any
from .schema import LeakIncident


class OperationalRuleEngine:
    @staticmethod
    def evaluate_incident(incident: LeakIncident) -> Dict[str, Any]:
        """
        Evaluates a LeakIncident and returns operational metadata, severity level,
        and ordered action steps for field water operators.
        """
        z_score = incident.leak_localization.primary_anomaly_score_z
        auto_recommended = incident.valve_isolation.auto_recommended
        disruption_pct = incident.valve_isolation.network_disruption_pct
        reliability_note = incident.leak_localization.candidate_reliability_note
        valves = incident.valve_isolation.valves_to_close
        primary_node = incident.leak_localization.primary_candidate
        alternates = incident.leak_localization.alternate_candidates

        # 1. Determine Operational Severity
        if not auto_recommended or disruption_pct > 25.0:
            severity = "CRITICAL - MANUAL VERIFICATION REQUIRED"
            severity_code = "CRITICAL"
        elif z_score >= 1.5:
            severity = "HIGH"
            severity_code = "HIGH"
        elif z_score >= 1.0:
            severity = "MEDIUM"
            severity_code = "MEDIUM"
        else:
            severity = "LOW / WARNING"
            severity_code = "WARNING"

        # 2. Derive Operator Action Protocol
        actions: List[str] = []
        if auto_recommended and valves:
            actions.append(f"Close isolation valve(s): {', '.join(valves)}")
            actions.append(f"Inspect primary candidate junction node {primary_node} and connecting pipe segments.")
            actions.append("Dispatch field repair crew to verify local physical pressure drops.")
        else:
            actions.append("HOLD AUTOMATIC VALVE CLOSURE - Disruption safety threshold exceeded.")
            actions.append(f"Perform immediate manual verification at primary node {primary_node}.")
            if alternates:
                actions.append(f"Cross-check secondary candidate nodes: {', '.join(alternates)}.")
            actions.append("Dispatch rapid-response sensor team prior to initiating major main shutdown.")

        # 3. Compile Safety & Reliability Cautions
        cautions: List[str] = []
        if reliability_note:
            cautions.append(f"Model Reliability Notice: {reliability_note}")
        if disruption_pct > 0 and auto_recommended:
            cautions.append(f"Estimated isolation network disruption: {disruption_pct}% of total junctions.")
        elif disruption_pct > 25.0:
            cautions.append(f"HIGH DISRUPTION RISK: Isolation cut-off would affect {disruption_pct}% of total network.")

        return {
            "severity": severity,
            "severity_code": severity_code,
            "actions": actions,
            "cautions": cautions,
            "auto_recommended": auto_recommended,
            "disruption_pct": disruption_pct,
            "valves_to_close": valves,
            "primary_candidate": primary_node,
            "alternate_candidates": alternates,
            "anomaly_score_z": z_score,
        }
