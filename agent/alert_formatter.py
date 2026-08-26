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
        lines.append("🚨 JALRAKSHAK WATER LEAK ALERT")
        lines.append("=" * 60)
        lines.append(f"Scenario ID         : {incident.scenario_id}")
        lines.append(f"Primary Node (P3)   : {eval_results['primary_candidate']}")
        if eval_results['alternate_candidates']:
            lines.append(f"Alternate Candidates: {', '.join(eval_results['alternate_candidates'])}")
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
                lines.append(f"  ⚠️  {caution}")

        lines.append("=" * 60)
        return "\n".join(lines)

    def format_llm_briefing(self, incident: LeakIncident, eval_results: Dict[str, Any]) -> Optional[str]:
        """
        Attempts to call an LLM (OpenAI or Gemini) to generate an operator briefing.
        If API keys are missing or offline, returns None to trigger deterministic fallback.
        """
        openai_key = os.environ.get("OPENAI_API_KEY")
        gemini_key = os.environ.get("GEMINI_API_KEY")

        if not (openai_key or gemini_key):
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
            "Your job is to translate technical digital twin anomaly reports into clear, empathetic, "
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
            if openai_key:
                import urllib.request
                req_data = json.dumps({
                    "model": "gpt-3.5-turbo",
                    "messages": [
                        {"role": "system", "content": system_instruction},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0.2
                }).encode("utf-8")
                
                req = urllib.request.Request(
                    "https://api.openai.com/v1/chat/completions",
                    data=req_data,
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {openai_key}"
                    }
                )
                with urllib.request.urlopen(req, timeout=5) as response:
                    res = json.loads(response.read().decode("utf-8"))
                    return res["choices"][0]["message"]["content"].strip()
            elif gemini_key:
                import urllib.request
                url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={gemini_key}"
                req_data = json.dumps({
                    "contents": [{
                        "parts": [{"text": f"{system_instruction}\n\n{prompt}"}]
                    }],
                    "generationConfig": {"temperature": 0.2}
                }).encode("utf-8")
                
                req = urllib.request.Request(
                    url,
                    data=req_data,
                    headers={"Content-Type": "application/json"}
                )
                with urllib.request.urlopen(req, timeout=5) as response:
                    res = json.loads(response.read().decode("utf-8"))
                    return res["candidates"][0]["content"]["parts"][0]["text"].strip()
        except Exception as e:
            # Fallback seamlessly on network/key/quota failure
            return None

        return None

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

        return {
            "incident": incident,
            "evaluation": eval_results,
            "alert_text": deterministic_alert,
            "llm_briefing": llm_briefing,
            "llm_used": is_llm_used,
        }
