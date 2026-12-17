"""
P4 Alert Formatter & LLM Agent Refinement

Formats structured operational alerts into human-readable notifications.
Provides deterministic formatting and optional LLM-enhanced operator briefings
with strict safety guardrails preventing hallucinated network actions.
"""

import os
import json
from typing import Dict, Any, Optional
from .schema import LeakIncident
from .rules import OperationalRuleEngine


class AlertFormatter:
    def __init__(self, use_llm_if_available: bool = True):
        self.use_llm_if_available = use_llm_if_available

    def format_deterministic_alert(self, incident: LeakIncident, eval_results: Dict[str, Any]) -> str:
        """
        Generates a structured, deterministic human-readable operational alert.
        """
        lines = []
        lines.append("=" * 60)
        lines.append("[ALERT] JALRAKSHAK WATER LEAK ALERT")
        lines.append("=" * 60)
        lines.append(f"Scenario ID         : {incident.scenario_id}")
        lines.append(f"Primary Node (P3)   : {eval_results['primary_candidate']}")
        if eval_results['alternate_candidates']:
            lines.append(f"Alternate Candidates: {', '.join(eval_results['alternate_candidates'])}")
            lines.append("[WARNING] Location is a TOP-3 SHORTLIST, not a confirmed single point - "
                         "primary node accuracy is historically low (~1/4), "
                         "verify all candidates before acting.")
        lines.append(f"Anomaly Score (Z)   : {eval_results['anomaly_score_z']:.3f}")
        lines.append(f"Severity Level      : {eval_results['severity']}")
        lines.append(f"Disruption Risk     : {eval_results['disruption_pct']}% of network")
        lines.append(f"Auto-Recommended    : {'YES' if eval_results['auto_recommended'] else 'NO (MANUAL HOLD)'}")

        if eval_results['valves_to_close']:
            lines.append(f"Valves to Close     : {', '.join(eval_results['valves_to_close'])}")
        else:
            lines.append("Valves to Close     : NONE (Safety gated due to high disruption)")

        lines.append("\nOPERATIONAL ACTION REQUIRED:")
        for idx, action in enumerate(eval_results['actions'], 1):
            lines.append(f"  {idx}. {action}")

        if eval_results['cautions']:
            lines.append("\nSAFETY & RELIABILITY NOTICES:")
            for caution in eval_results['cautions']:
                lines.append(f"  [WARNING]  {caution}")

        lines.append("=" * 60)
        return "\n".join(lines)

    def format_llm_briefing(self, incident: LeakIncident, eval_results: Dict[str, Any]) -> Optional[str]:
        """
        Attempts to call NVIDIA NIM model to generate an operator briefing.
        If NIM_API_KEY is missing, prints warning and returns None.
        If API call fails, prints exception and returns None.
        """
        nim_key = os.environ.get("NIM_API_KEY")

        if not nim_key:
            print("[WARNING] NIM_API_KEY not set — using deterministic alert only")
            return None

        prompt_context = {
            "scenario_id": incident.scenario_id,
            "primary_node": eval_results['primary_candidate'],
            "alternates": eval_results['alternate_candidates'],
            "severity": eval_results['severity_code'],
            "auto_recommended": eval_results['auto_recommended'],
            "valves_to_close": eval_results['valves_to_close'],
            "network_disruption_pct": eval_results['disruption_pct'],
            "cautions": eval_results['cautions'],
            "actions": eval_results['actions'],
        }

        system_instruction = (
            "You are JalRakshak AI, an intelligent assistant for municipal water grid operators. "
            "Your job is to translate technical pipeline-monitoring anomaly reports into clear, empathetic, "
            "and professional operational briefings for field supervisors. "
            "STRICT SAFETY RULE: Do NOT change valve names, node names, severity levels, or network disruption numbers. "
            "All physical facts in the input data MUST remain exact and unchanged."
        )

        prompt = f"""Generate a concise operational briefing based on this leak incident payload:
{json.dumps(prompt_context, indent=2)}

Format your response clearly with:
1. Executive Incident Summary
2. Immediate Field Directive
3. Risk & Community Impact Note"""

        try:
            import urllib.request
            req_data = json.dumps({
                "model": "nvidia/nemotron-3-nano-30b-a3b",
                "messages": [
                    {"role": "system", "content": system_instruction},
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.2
            }).encode("utf-8")

            req = urllib.request.Request(
                "https://integrate.api.nvidia.com/v1/chat/completions",
                data=req_data,
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {nim_key}"
                }
            )
            with urllib.request.urlopen(req, timeout=10) as response:
                res = json.loads(response.read().decode("utf-8"))
                return res["choices"][0]["message"]["content"].strip()
        except Exception as e:
            print(f"[WARNING] NIM API call failed: {e}")
            return None

    def format_regional_alert(self, incident: LeakIncident, eval_results: Dict[str, Any], language: str = "hi") -> str:
        """
        Generates a regional language alert (Hindi).
        If NIM_API_KEY is available, uses NIM to translate.
        Otherwise, uses a hardcoded Hindi template.
        """
        if language != "hi":
            return ""

        nim_key = os.environ.get("NIM_API_KEY")

        english_alert = self.format_deterministic_alert(incident, eval_results)

        if nim_key and self.use_llm_if_available:
            try:
                import urllib.request
                translation_prompt = f"""Translate the following operational leak alert into highly accurate, professional Hindi.
Preserve all technical terms, valve names, node names, numbers, and severity levels exactly.
Only translate the explanatory text to natural Hindi suitable for field supervisors.

ENGLISH ALERT:
{english_alert}

HINDI TRANSLATION:"""

                system_instruction = (
                    "You are a professional translator for municipal water grid operations. "
                    "Translate English operational alerts into accurate, professional Hindi. "
                    "Keep all technical identifiers (valve names, node IDs, percentages, severity codes) unchanged. "
                    "Use formal Hindi appropriate for government field supervisors."
                )

                req_data = json.dumps({
                    "model": "nvidia/nemotron-3-nano-30b-a3b",
                    "messages": [
                        {"role": "system", "content": system_instruction},
                        {"role": "user", "content": translation_prompt}
                    ],
                    "temperature": 0.1
                }).encode("utf-8")

                req = urllib.request.Request(
                    "https://integrate.api.nvidia.com/v1/chat/completions",
                    data=req_data,
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {nim_key}"
                    }
                )
                with urllib.request.urlopen(req, timeout=5) as response:
                    res = json.loads(response.read().decode("utf-8"))
                    return res["choices"][0]["message"]["content"].strip()
            except Exception as e:
                print(f"[WARNING] NIM Hindi translation failed: {e}")
                # Fall through to hardcoded template

        # Hardcoded Hindi fallback template (transliterated for ASCII compatibility)
        primary_node = eval_results['primary_candidate']
        severity = eval_results['severity']
        disruption = eval_results['disruption_pct']
        first_action = eval_results['actions'][0] if eval_results['actions'] else "Kshetriya satyapan karein"

        header = "=" * 60
        hindi_alert = (
            header + "\n"
            + "[ALERT] JALRAKSHAK JAL RISAV CHETAWANI\n"
            + header + "\n"
            + "Paridrishya: " + incident.scenario_id + "\n"
            + "Prathmik Node: " + primary_node + "\n"
            + "Gambhirta: " + severity + "\n"
            + "Network Vyavdhan: " + str(disruption) + "%\n"
            + "Karwai: " + first_action + "\n"
            + header
        )
        return hindi_alert

    def generate_alert(self, incident: LeakIncident) -> Dict[str, Any]:
        """
        Main entry point for generating an alert from a LeakIncident.
        Returns a dict containing both structured metadata, deterministic text alert,
        and LLM natural language briefing (if key available) or fallback indicator.
        """
        eval_results = OperationalRuleEngine.evaluate_incident(incident)
        deterministic_alert = self.format_deterministic_alert(incident, eval_results)

        llm_briefing = None
        if self.use_llm_if_available:
            llm_briefing = self.format_llm_briefing(incident, eval_results)

        is_llm_used = llm_briefing is not None

        regional_alert = self.format_regional_alert(incident, eval_results, language="hi")

        return {
            "incident": incident,
            "evaluation": eval_results,
            "alert_text": deterministic_alert,
            "regional_alert": regional_alert,
            "llm_briefing": llm_briefing,
            "llm_used": is_llm_used,
        }

def format_meter_alert(record, location):
    """Recorded meter anomaly; intentionally does not construct a leak incident."""
    return (
        "JalRakshak: AI-Based Pipeline Monitoring and Leak Localisation — recorded-data advisory\n"
        f"Meter: {record['meter_id']} | Monitored zone: {location}\n"
        f"Source timestamp: {record['timestamp']} (timezone unspecified in source)\n"
        f"Derived interval-average rate: {record['rate_lph']:.4f} L/h\n"
        f"Isolation Forest score: {record['anomaly_score']:.6f}; threshold: {record['threshold']:.6f}\n"
        f"Evidence: {record['source_file']}, CSV row {record['source_row']}\n"
        "Unusual meter pattern — not a confirmed leak or pipe location.\n"
        "Action: review the trace, meter health and legitimate usage with an operator. "
        "No valve closure or field message is sent."
    )
