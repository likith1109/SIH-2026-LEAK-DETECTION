"""
P4 Alert Formatter & LLM Agent Refinement

Formats structured operational alerts into human-readable notifications.
Provides clean terminal formatting, candidate shortlist disclaimers,
regional operator guidance, and multi-provider LLM support (NVIDIA NIM, OpenAI, Gemini).
"""

import os
import json
import urllib.request
from typing import Dict, Any, Optional
from .schema import LeakIncident
from .rules import OperationalRuleEngine


class AlertFormatter:
    def __init__(self, use_llm_if_available: bool = True):
        self.use_llm_if_available = use_llm_if_available

    def format_deterministic_alert(self, incident: LeakIncident, eval_results: Dict[str, Any]) -> str:
        """
        Generates a spacious, beautifully formatted operational alert.
        """
        lines = []
        lines.append("┌" + "─" * 72 + "┐")
        lines.append("│" + "🚨 JALRAKSHAK WATER LEAK INCIDENT REPORT".center(72) + "│")
        lines.append("└" + "─" * 72 + "┘")
        lines.append("")

        lines.append("  INCIDENT OVERVIEW")
        lines.append("  " + "─" * 40)
        lines.append(f"  • Scenario ID         : {incident.scenario_id}")
        lines.append(f"  • Primary Candidate   : {eval_results['primary_candidate']}")
        if eval_results['alternate_candidates']:
            lines.append(f"  • Alternate Shortlist : {', '.join(eval_results['alternate_candidates'])}")
        lines.append(f"  • Anomaly Z-Score     : {eval_results['anomaly_score_z']:.3f}")
        lines.append(f"  • Severity Level      : {eval_results['severity']}")
        lines.append(f"  • Disruption Risk     : {eval_results['disruption_pct']}% of network")
        lines.append(f"  • Auto-Recommended    : {'YES' if eval_results['auto_recommended'] else 'NO (MANUAL HOLD)'}")

        if eval_results['valves_to_close']:
            lines.append(f"  • Valves to Close     : {', '.join(eval_results['valves_to_close'])}")
        else:
            lines.append("  • Valves to Close     : NONE (Gated due to high disruption)")
        lines.append("")

        lines.append("  RECOMMENDED OPERATIONAL ACTIONS")
        lines.append("  " + "─" * 40)
        for idx, action in enumerate(eval_results['actions'], 1):
            lines.append(f"  {idx}. {action}")
        lines.append("")

        lines.append("  REGIONAL OPERATOR NOTICE (Kshetriya Operator Soochna)")
        lines.append("  " + "─" * 54)
        lines.append(f"  📢 {eval_results['regional_alert']}")
        lines.append("")

        lines.append("  SAFETY & RELIABILITY NOTICES")
        lines.append("  " + "─" * 40)
        lines.append(
            f"  ℹ️  SHORTLIST DISCLAIMER: Node {eval_results['primary_candidate']} is a top-3 candidate shortlist "
            "derived from GNN z-score residuals, NOT a physically confirmed pinpoint location."
        )
        for caution in eval_results['cautions']:
            lines.append(f"  ⚠️  {caution}")

        lines.append("")
        lines.append("─" * 74)
        return "\n".join(lines)

    def format_llm_briefing(self, incident: LeakIncident, eval_results: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Attempts to call an LLM (NVIDIA NIM, OpenAI, or Gemini) to generate an operator briefing.
        If API keys are missing or offline, returns None to trigger deterministic fallback.
        """
        nvidia_key = os.environ.get("NVIDIA_API_KEY") or os.environ.get("NVIDIA_NIM_API_KEY") or os.environ.get("NVCF_API_KEY")
        openai_key = os.environ.get("OPENAI_API_KEY")
        gemini_key = os.environ.get("GEMINI_API_KEY")

        if not (nvidia_key or openai_key or gemini_key):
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
            "Translate technical digital twin anomaly reports into clear operational briefings. "
            "Include an explicit line stating that the location is a top-3 candidate shortlist, not a confirmed pinpoint. "
            "Include a 1-sentence clear regional operator guidance note. "
            "STRICT SAFETY RULE: Do NOT change valve names, node names, severity levels, or network disruption numbers."
        )

        prompt = f"""Generate a concise operational briefing based on this leak incident payload:
{json.dumps(prompt_context, indent=2)}

Format your response with:
1. Executive Incident Summary
2. Immediate Field Directive & Shortlist Disclaimer
3. Regional Operator Summary Note"""

        try:
            if nvidia_key:
                nvidia_model = os.environ.get("NVIDIA_NIM_MODEL", "meta/llama-3.1-70b-instruct")
                req_data = json.dumps({
                    "model": nvidia_model,
                    "messages": [
                        {"role": "system", "content": system_instruction},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0.2,
                    "max_tokens": 512
                }).encode("utf-8")

                req = urllib.request.Request(
                    "https://integrate.api.nvidia.com/v1/chat/completions",
                    data=req_data,
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {nvidia_key}"
                    }
                )
                with urllib.request.urlopen(req, timeout=8) as response:
                    res = json.loads(response.read().decode("utf-8"))
                    text = res["choices"][0]["message"]["content"].strip()
                    return {"provider": f"NVIDIA NIM ({nvidia_model})", "content": text}

            elif openai_key:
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
                    text = res["choices"][0]["message"]["content"].strip()
                    return {"provider": "OpenAI (gpt-3.5-turbo)", "content": text}

            elif gemini_key:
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
                    text = res["candidates"][0]["content"]["parts"][0]["text"].strip()
                    return {"provider": "Google Gemini (gemini-1.5-flash)", "content": text}

        except Exception as e:
            return None

        return None

    def generate_alert(self, incident: LeakIncident) -> Dict[str, Any]:
        """
        Main entry point for generating an alert from a LeakIncident.
        Returns a dict containing structured metadata, deterministic text alert,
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
            "llm_briefing": llm_briefing["content"] if is_llm_used else None,
            "llm_provider": llm_briefing["provider"] if is_llm_used else "Offline Deterministic Template",
            "llm_used": is_llm_used,
        }
