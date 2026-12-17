"""
P4 Agent Schema & Data Contract

Defines typed dataclasses and parsing/validation logic for P3 output.
Matches exact schema of `anomaly/artifacts/pipeline_output.json`.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any


@dataclass
class LeakLocalization:
    primary_candidate: str
    alternate_candidates: List[str]
    primary_anomaly_score_z: float
    method: str
    candidate_reliability_note: Optional[str] = None


@dataclass
class ValveIsolation:
    status: str
    auto_recommended: bool
    valves_to_close: List[str]
    network_disruption_pct: float
    message: str


@dataclass
class LeakIncident:
    scenario_id: str
    leak_localization: LeakLocalization
    valve_isolation: ValveIsolation
    assumptions: List[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "LeakIncident":
        """
        Parses and validates raw P3 dictionary into a LeakIncident object.
        """
        if not isinstance(data, dict):
            raise ValueError(f"Expected dict, got {type(data)}")

        scenario_id = data.get("scenario_id", "unknown_scenario")

        # Parse leak_localization
        loc_raw = data.get("leak_localization", {})
        localization = LeakLocalization(
            primary_candidate=str(loc_raw.get("primary_candidate", "UNKNOWN")),
            alternate_candidates=[str(c) for c in loc_raw.get("alternate_candidates", [])],
            primary_anomaly_score_z=float(loc_raw.get("primary_anomaly_score_z", 0.0)),
            method=str(loc_raw.get("method", "N/A")),
            candidate_reliability_note=loc_raw.get("candidate_reliability_note"),
        )

        # Parse valve_isolation
        iso_raw = data.get("valve_isolation", {})
        isolation = ValveIsolation(
            status=str(iso_raw.get("status", "unknown")),
            auto_recommended=bool(iso_raw.get("auto_recommended", False)),
            valves_to_close=[str(v) for v in iso_raw.get("valves_to_close", [])],
            network_disruption_pct=float(iso_raw.get("network_disruption_pct", 0.0)),
            message=str(iso_raw.get("message", "")),
        )

        assumptions = [str(a) for a in data.get("assumptions", [])]

        return cls(
            scenario_id=scenario_id,
            leak_localization=localization,
            valve_isolation=isolation,
            assumptions=assumptions,
        )
