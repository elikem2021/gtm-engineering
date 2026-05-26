"""AI-driven sales presentations customized by buyer role and deal stage.

A "deck" here is a structured outline (markdown), not a finished PPTX. The
AE owns the visual polish; this gives them a 10-slide skeleton tuned to:

  - Buyer persona (Security / Legal / Engineering / Procurement)
  - Deal stage (discovery, technical evaluation, business case, exec)
  - Account context (industry, OSS exposure, recent incidents)

The same product story gets told four different ways depending on who's in
the room. The CISO doesn't care about the same things the GC cares about.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

from gtm_engine.llm import generate

Persona = Literal["security", "legal", "engineering", "procurement", "executive"]
Stage = Literal["discovery", "technical_evaluation", "business_case", "executive"]


@dataclass
class DealContext:
    account_name: str
    industry: str
    persona: Persona
    stage: Stage
    pain_points: list[str] = field(default_factory=list)
    public_signals: list[str] = field(default_factory=list)  # e.g. "hiring DevSecOps", "uses Cargo"
    competitor_in_seat: str | None = None


_PERSONA_FOCUS = {
    "security": "vulnerability prioritization, SBOM accuracy, response time on CVE disclosures",
    "legal": "license policy enforcement, attribution generation, M&A due diligence, copyleft exposure",
    "engineering": "developer workflow friction, build-time integration, false positive rate, API/CLI ergonomics",
    "procurement": "TCO, deployment options (SaaS vs self-managed), contract terms, ROI math",
    "executive": "regulatory tailwinds (CRA, EO 14028), board-level risk reduction, time-to-compliance",
}

_STAGE_GOAL = {
    "discovery": "uncover pain and current process; do not pitch",
    "technical_evaluation": "demo specific capabilities relevant to their stack; surface integration story",
    "business_case": "quantify ROI; surface customer proof at similar industry/size",
    "executive": "compress to 5 slides; lead with risk reduction and strategic outcome",
}


class SalesDeckGenerator:
    def generate(self, ctx: DealContext) -> str:
        system = (
            "You are a sales engineer at an open source compliance and SBOM "
            "platform. Generate a 10-slide deck outline in markdown for a "
            "B2B sales meeting. One H2 per slide. Each slide has: a title, "
            "3-5 bullet talking points, and a 1-sentence speaker note. "
            "Do not include slide numbers in the H2 — just the title. "
            "Do not fabricate customer names; refer to them generically as "
            "'a Fortune 500 fintech' or similar."
        )
        user = (
            f"Account: {ctx.account_name} ({ctx.industry})\n"
            f"Persona in the room: {ctx.persona} — focus on: {_PERSONA_FOCUS[ctx.persona]}\n"
            f"Deal stage: {ctx.stage} — goal: {_STAGE_GOAL[ctx.stage]}\n"
            f"Their stated pain points: {ctx.pain_points or 'unknown — open with discovery'}\n"
            f"Public signals: {ctx.public_signals or 'none gathered'}\n"
            f"Competitor in seat: {ctx.competitor_in_seat or 'none / unknown'}\n"
        )
        return generate(system, user, temperature=0.4, max_tokens=2500)
