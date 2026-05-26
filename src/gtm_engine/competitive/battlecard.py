"""Competitive battlecard generator.

Reps lose deals to competitors they didn't know how to handle. This module
produces a single-page battlecard for any named competitor by combining:

  - Win/loss notes (from a CSV of past deals — the source of truth)
  - Public positioning (their site, G2 reviews, recent funding/news)
  - Internal trap-setting questions and proof points

Use Perplexity as the research backend so each fact has a source.
The product team owns the final battlecard; this is the first 80%.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

from gtm_engine.llm import generate


@dataclass
class WinLossRow:
    competitor: str
    outcome: str  # won / lost
    reason: str
    deal_size: float
    segment: str


def load_win_loss(path: Path | str, competitor: str) -> list[WinLossRow]:
    rows: list[WinLossRow] = []
    with Path(path).open(newline="") as f:
        for r in csv.DictReader(f):
            if r.get("competitor", "").lower() != competitor.lower():
                continue
            rows.append(
                WinLossRow(
                    competitor=r["competitor"],
                    outcome=r["outcome"],
                    reason=r.get("reason", ""),
                    deal_size=float(r.get("deal_size", 0) or 0),
                    segment=r.get("segment", ""),
                )
            )
    return rows


_BATTLECARD_PROMPT = """\
You are a product marketing analyst at an open source compliance and SBOM
platform. Produce a single-page battlecard for the competitor below in
markdown with these exact sections:

# Battlecard: {competitor}

## TL;DR — when we win, when we lose
## Their pitch (in their words)
## Where they're strong
## Where they're weak (and the proof)
## Trap-setting discovery questions
## Our differentiators with proof points
## Pricing reality
## Public references and recent news

Constraints:
- No fluff. Reps will read this between meetings.
- Cite every external claim with a URL inline.
- Use the win/loss data provided — quote actual reasons when relevant.
- Do not fabricate features, pricing, or customer names.
"""


class BattlecardGenerator:
    def generate(self, competitor: str, win_loss: list[WinLossRow] | None = None) -> str:
        win_loss = win_loss or []
        wins = [r for r in win_loss if r.outcome.lower() == "won"]
        losses = [r for r in win_loss if r.outcome.lower() == "lost"]
        win_loss_summary = (
            f"Wins vs {competitor}: {len(wins)} (${sum(r.deal_size for r in wins):,.0f}). "
            f"Losses: {len(losses)} (${sum(r.deal_size for r in losses):,.0f}).\n\n"
            "Recent reasons:\n"
            + "\n".join(f"- [{r.outcome}] {r.reason}" for r in (wins + losses)[:15])
        )
        # Perplexity is preferred here because it returns sourced answers,
        # which keeps battlecards honest. Falls back to default provider if
        # Perplexity isn't configured.
        try:
            return generate(
                _BATTLECARD_PROMPT.format(competitor=competitor),
                win_loss_summary,
                provider="perplexity",
                model="sonar-pro",
                temperature=0.3,
                max_tokens=2500,
            )
        except Exception:
            return generate(
                _BATTLECARD_PROMPT.format(competitor=competitor),
                win_loss_summary,
                temperature=0.3,
                max_tokens=2500,
            )
