"""Interactive lead magnets — educational tools that collect intent signal.

Two examples shipped here. Both are designed to be embedded behind a
LinkedIn ad / landing page CTA and to drop a qualified lead into the funnel
with rich context the AE can actually use on first call.

  1. LicenseRiskQuiz — 6 questions about the prospect's OSS posture,
     outputs a risk grade + an LLM-written 1-page action plan.
  2. SBOMReadinessScorer — checks the prospect's reported tooling against
     SBOM regulatory requirements (EO 14028, CRA, FDA premarket).

These would be wired to Next.js/Astro pages — the Python here is the
scoring engine, callable from a serverless function.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import ClassVar, Literal

from gtm_engine.llm import generate

Grade = Literal["A", "B", "C", "D", "F"]


@dataclass
class QuizAnswer:
    question_id: str
    value: str | int | bool


@dataclass
class QuizResult:
    score: int
    grade: Grade
    action_plan: str
    captured: dict


class LicenseRiskQuiz:
    """Six questions, weighted scoring, LLM-written remediation plan."""

    QUESTIONS: ClassVar[list[dict]] = [
        {"id": "tracks_oss", "q": "Do you track every open source dependency across all repos?", "weight": 20},
        {"id": "license_policy", "q": "Do you have a written OSS license policy enforced at CI?", "weight": 20},
        {"id": "sbom_today", "q": "Do you generate SBOMs for every production artifact?", "weight": 15},
        {"id": "copyleft_review", "q": "Do you review copyleft (GPL/AGPL) usage before shipping?", "weight": 15},
        {"id": "ma_audited", "q": "Have you been through an M&A OSS audit in the last 24 months?", "weight": 10},
        {"id": "incident_response", "q": "Could you produce an SBOM for a customer within 24h of a CVE?", "weight": 20},
    ]

    def score(self, answers: list[QuizAnswer], *, lead: dict | None = None) -> QuizResult:
        scored = 0
        by_id = {a.question_id: a for a in answers}
        for q in self.QUESTIONS:
            ans = by_id.get(q["id"])
            if not ans:
                continue
            if isinstance(ans.value, bool):
                scored += q["weight"] if ans.value else 0
            elif isinstance(ans.value, int):
                scored += int(q["weight"] * max(0, min(1, ans.value / 5)))
        grade = self._grade(scored)
        plan = self._action_plan(scored, grade, by_id, lead or {})
        return QuizResult(score=scored, grade=grade, action_plan=plan, captured=lead or {})

    def _grade(self, score: int) -> Grade:
        if score >= 90:
            return "A"
        if score >= 75:
            return "B"
        if score >= 55:
            return "C"
        if score >= 35:
            return "D"
        return "F"

    def _action_plan(self, score: int, grade: Grade, answers: dict, lead: dict) -> str:
        system = (
            "You are an OSS compliance advisor writing a 1-page action plan for "
            "a prospect who just took an OSS license risk quiz. Tone: direct, "
            "specific, no buzzwords. Use the grade and which questions they "
            "answered weakly to recommend 3 prioritized next steps. End with "
            "one CTA: 'Book a 30-min architecture review'."
        )
        user = (
            f"Score: {score}/100 (grade {grade})\n"
            f"Lead context: {lead}\n"
            f"Weak areas: " + ", ".join(
                q["id"] for q in self.QUESTIONS
                if not (answers.get(q["id"]) and getattr(answers[q["id"]], "value", False))
            )
        )
        return generate(system, user, temperature=0.3, max_tokens=600)


@dataclass
class SBOMReadinessScorer:
    """Score readiness against three regulatory frameworks."""

    frameworks: list[str] = field(
        default_factory=lambda: ["EO 14028 (US Federal)", "EU Cyber Resilience Act", "FDA Premarket"]
    )

    def assess(self, capabilities: dict[str, bool]) -> dict:
        """capabilities is a dict like {'generates_sbom': True, 'cyclonedx': True, ...}"""
        keys = [
            ("generates_sbom", "Generates SBOM for every release"),
            ("cyclonedx", "Supports CycloneDX format"),
            ("spdx", "Supports SPDX format"),
            ("vex", "Produces VEX advisories"),
            ("signed", "Cryptographically signs artifacts (Sigstore/Cosign)"),
            ("transitive", "Captures transitive dependencies"),
            ("vulnerability_correlation", "Correlates SBOM to CVE feeds"),
        ]
        results = []
        score = 0
        for k, label in keys:
            ok = bool(capabilities.get(k))
            results.append({"capability": label, "present": ok})
            score += 1 if ok else 0
        pct = round(100 * score / len(keys))
        return {
            "score_percent": pct,
            "frameworks_evaluated": self.frameworks,
            "capabilities": results,
            "verdict": self._verdict(pct),
        }

    def _verdict(self, pct: int) -> str:
        if pct >= 85:
            return "Production-ready for SBOM-mandated procurement."
        if pct >= 60:
            return "Foundational — gaps in VEX or signing will block federal/regulated deals."
        return "Material gap. SBOM cannot be relied on for compliance attestations today."
