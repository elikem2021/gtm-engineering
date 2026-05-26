"""Closed-lost re-engagement.

Closed-lost is the most under-monetized list in any CRM. People leave the
champion job, vendors get acquired, regulations change, board mandates
flip — but no one's watching. This module watches.

Triggers (high signal for an OSS compliance buyer):
  - Champion job change (LinkedIn / email bounce)
  - Funding round (Series B or later)
  - New regulatory mandate the account is subject to
  - Public security incident (CVE in their stack, breach disclosure)
  - Competitor displacement signal (G2 review mentioning churn)

When a trigger fires, draft a re-engagement email referencing the trigger
and the original lost reason — never pretend the prior conversation didn't
happen.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal

from gtm_engine.llm import generate

TriggerType = Literal[
    "champion_job_change",
    "funding_round",
    "regulatory_change",
    "security_incident",
    "competitor_churn_signal",
]


@dataclass
class ReengagementTrigger:
    account_name: str
    deal_id: str
    trigger_type: TriggerType
    trigger_detail: str
    original_lost_reason: str
    original_lost_date: datetime
    original_champion: str = ""
    new_champion_hint: str = ""
    source_url: str = ""


@dataclass
class ClosedLostMonitor:
    """In a real deploy this consumes webhooks from LinkedIn change detection,
    Crunchbase, CVE feeds, etc. Here we provide the scoring + draft logic;
    the input sources are pluggable.
    """

    min_lost_days: int = 90  # don't re-engage within 90 days of the loss
    triggers: list[ReengagementTrigger] = field(default_factory=list)

    def add_trigger(self, t: ReengagementTrigger) -> bool:
        days_since = (datetime.utcnow() - t.original_lost_date).days
        if days_since < self.min_lost_days:
            return False
        self.triggers.append(t)
        return True

    def draft_email(self, t: ReengagementTrigger) -> dict:
        system = (
            "You are an account executive at an open source compliance and SBOM "
            "platform re-engaging a closed-lost account. Tone: direct, "
            "respectful of the prior decision, never apologetic. Reference the "
            "specific trigger event. Acknowledge the original lost reason — do "
            "not pretend it didn't happen. Propose a low-friction next step "
            "(15-min calibration call). Return JSON with: subject, body, "
            "internal_note (one line for the SDR ops field on the deal)."
        )
        user = (
            f"Account: {t.account_name}\n"
            f"Trigger: {t.trigger_type} — {t.trigger_detail}\n"
            f"Original lost reason: {t.original_lost_reason}\n"
            f"Days since loss: {(datetime.utcnow() - t.original_lost_date).days}\n"
            f"Original champion: {t.original_champion}\n"
            f"New champion hint: {t.new_champion_hint}\n"
        )
        return generate(system, user, as_json=True, temperature=0.5, max_tokens=600)

    def run(self) -> list[dict]:
        return [{"trigger": t.__dict__, "email": self.draft_email(t)} for t in self.triggers]
