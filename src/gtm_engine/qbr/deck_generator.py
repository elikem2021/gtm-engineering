"""Automated QBR deck generator.

CSMs lose ~6 hours per QBR pulling data from product analytics, Salesforce,
support tickets, and adoption dashboards into a deck. This module collapses
that into a 90-second job:

  1. Inputs: account 360 (from Salesforce), product usage metrics, support
     ticket summary, expansion signals.
  2. Outputs: a structured markdown deck (one H2 per slide) ready to paste
     into Gamma/Pitch, plus an optional PPTX export.

The slides are deterministic templates, but the *narrative* on each slide is
LLM-written from the data. CSMs review, tighten, and own the final deck.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from jinja2 import Template

from gtm_engine.llm import generate


@dataclass
class QBRInputs:
    account_name: str
    industry: str
    csm_owner: str
    quarter: str  # e.g. "Q2 FY26"
    arr: float
    renewal_date: str
    health_score: int  # 0-100
    product_usage: dict = field(default_factory=dict)
    support_summary: str = ""
    expansion_signals: list[str] = field(default_factory=list)
    risks: list[str] = field(default_factory=list)


_DECK_TEMPLATE = Template(
    """# QBR — {{ inputs.account_name }} — {{ inputs.quarter }}

Prepared by: {{ inputs.csm_owner }}

---

## Slide 1 — Executive summary

{{ exec_summary }}

---

## Slide 2 — Account health

- **ARR**: ${{ "{:,.0f}".format(inputs.arr) }}
- **Renewal**: {{ inputs.renewal_date }}
- **Health score**: {{ inputs.health_score }}/100
- **Industry**: {{ inputs.industry }}

{{ health_commentary }}

---

## Slide 3 — Product adoption

{% for k, v in inputs.product_usage.items() %}
- **{{ k }}**: {{ v }}
{% endfor %}

{{ adoption_commentary }}

---

## Slide 4 — Wins this quarter

{{ wins }}

---

## Slide 5 — Risks & mitigations

{% for r in inputs.risks %}
- {{ r }}
{% endfor %}

{{ risk_commentary }}

---

## Slide 6 — Expansion opportunities

{% for s in inputs.expansion_signals %}
- {{ s }}
{% endfor %}

{{ expansion_commentary }}

---

## Slide 7 — Roadmap & commitments for next quarter

{{ commitments }}
"""
)


class QBRGenerator:
    def generate(self, inputs: QBRInputs) -> str:
        def ai(prompt: str, max_tokens: int = 250) -> str:
            return generate(
                "You are a senior CSM at an open source compliance SaaS company. "
                "Write QBR narrative. Be concrete, reference numbers when given, "
                "no buzzwords. 3-5 sentences max. Address the customer in third person.",
                prompt,
                max_tokens=max_tokens,
                temperature=0.3,
            )

        usage_str = ", ".join(f"{k}={v}" for k, v in inputs.product_usage.items())

        return _DECK_TEMPLATE.render(
            inputs=inputs,
            exec_summary=ai(
                f"Customer: {inputs.account_name}. ARR ${inputs.arr:,.0f}. "
                f"Health {inputs.health_score}/100. Usage: {usage_str}. "
                f"Wins: {inputs.expansion_signals}. Risks: {inputs.risks}. "
                f"Write a 4-sentence executive summary for the QBR opening slide."
            ),
            health_commentary=ai(
                f"Health score {inputs.health_score}/100 for {inputs.account_name}. "
                f"Industry {inputs.industry}. Comment on what's driving the score."
            ),
            adoption_commentary=ai(f"Product usage data: {usage_str}. Comment on adoption trends."),
            wins=ai(
                f"Expansion signals: {inputs.expansion_signals}. "
                f"Frame these as customer wins this quarter."
            ),
            risk_commentary=ai(
                f"Risks: {inputs.risks}. Support summary: {inputs.support_summary}. "
                f"For each risk, propose a one-sentence mitigation owned by CSM or product."
            ),
            expansion_commentary=ai(
                f"Expansion opportunities: {inputs.expansion_signals}. "
                f"Recommend 2-3 next steps to land these in next quarter."
            ),
            commitments=ai(
                f"Account: {inputs.account_name}. Industry: {inputs.industry}. "
                f"Risks: {inputs.risks}. Propose three commitments from the vendor "
                f"side for next quarter to drive renewal and expansion."
            ),
        )

    def write(self, inputs: QBRInputs, path: Path | str) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.generate(inputs))
        return path
