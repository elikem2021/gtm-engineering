"""AI-assisted revenue forecasting.

Two-layer forecast:
  1. Statistical: stage-weighted expected value using historical close
     rates by stage and segment (the floor — defensible, auditable, what
     your CRO will trust).
  2. LLM commit/upside scoring: pass each open opp's notes + activity
     summary to an LLM and ask it to rank "commit / best case / pipeline"
     using a fixed rubric. The output is justification text plus a
     suggested category — the AE reviews, not the model decides.

The point isn't to replace the forecast call. It's to remove the 6 hours
each AE burns staring at deals every Friday.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date
from typing import Literal

from gtm_engine.llm import generate

ForecastCategory = Literal["commit", "best_case", "pipeline", "omitted"]


@dataclass
class Opportunity:
    id: str
    name: str
    amount: float
    stage: str
    close_date: date
    probability: float  # 0..1
    segment: str = "Mid-Market"
    activity_summary: str = ""
    last_activity_days_ago: int | None = None


# Default historical conversion rates by stage. Replace with values pulled from
# a year of closed-won history in Salesforce — these are placeholders calibrated
# to a typical Series-B SaaS funnel.
DEFAULT_STAGE_RATES: dict[str, float] = {
    "Discovery": 0.10,
    "Qualification": 0.20,
    "Technical Validation": 0.40,
    "Business Validation": 0.55,
    "Procurement": 0.75,
    "Verbal": 0.90,
    "Negotiation": 0.85,
}


class Forecaster:
    def __init__(self, stage_rates: dict[str, float] | None = None):
        self.stage_rates = {**DEFAULT_STAGE_RATES, **(stage_rates or {})}

    def expected_value(self, opps: list[Opportunity]) -> dict:
        """Stage-weighted expected value. The mechanical floor."""
        by_stage: dict[str, dict] = {}
        total_pipeline = 0.0
        total_weighted = 0.0
        for o in opps:
            r = self.stage_rates.get(o.stage, o.probability)
            ev = o.amount * r
            total_pipeline += o.amount
            total_weighted += ev
            row = by_stage.setdefault(o.stage, {"count": 0, "amount": 0.0, "weighted": 0.0})
            row["count"] += 1
            row["amount"] += o.amount
            row["weighted"] += ev
        return {
            "total_pipeline": round(total_pipeline, 2),
            "weighted_forecast": round(total_weighted, 2),
            "by_stage": {k: {kk: round(vv, 2) if isinstance(vv, float) else vv for kk, vv in v.items()} for k, v in by_stage.items()},
        }

    def llm_score(self, opp: Opportunity) -> dict:
        """Categorize a single opp with an LLM. Returns category + rationale."""
        system = (
            "You are a sales operations analyst forecasting a B2B SaaS deal. "
            "Given an opportunity summary, return a JSON object with: "
            "category (one of: commit, best_case, pipeline, omitted), "
            "confidence (0..1), risks (array of strings, max 3), "
            "next_steps (array of strings, max 3). "
            "Apply this rubric: commit = >85% chance to close this quarter with verbal/MSA in motion; "
            "best_case = 50-85% with clear champion and active eval; "
            "pipeline = 15-50% qualified but no firm close path; "
            "omitted = stalled, no activity in 21+ days, or champion lost."
        )
        user = json.dumps(
            {
                "name": opp.name,
                "amount": opp.amount,
                "stage": opp.stage,
                "close_date": opp.close_date.isoformat(),
                "probability": opp.probability,
                "segment": opp.segment,
                "activity_summary": opp.activity_summary,
                "last_activity_days_ago": opp.last_activity_days_ago,
            },
            indent=2,
        )
        return generate(system, user, as_json=True, temperature=0.2, max_tokens=500)

    def categorize(self, opps: list[Opportunity]) -> dict:
        """Apply LLM scoring to every opp. Bucket totals roll up to a forecast."""
        buckets: dict[ForecastCategory, list[dict]] = {
            "commit": [], "best_case": [], "pipeline": [], "omitted": [],
        }
        for o in opps:
            scored = self.llm_score(o)
            cat: ForecastCategory = scored.get("category", "pipeline")  # type: ignore[assignment]
            buckets[cat].append({"id": o.id, "name": o.name, "amount": o.amount, **scored})

        totals = {k: round(sum(d["amount"] for d in v), 2) for k, v in buckets.items()}
        return {
            "totals": totals,
            "buckets": buckets,
            "summary": {
                "commit_low": totals["commit"],
                "commit_high": totals["commit"] + totals["best_case"],
                "pipeline_coverage": round(sum(totals.values()) / (totals["commit"] or 1), 2),
            },
        }
