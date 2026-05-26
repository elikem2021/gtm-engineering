"""Generate a battlecard for a named competitor (uses win/loss CSV + Perplexity)."""

from __future__ import annotations

import argparse
from pathlib import Path

from gtm_engine.competitive.battlecard import BattlecardGenerator, load_win_loss


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--competitor", required=True)
    p.add_argument("--win-loss")
    p.add_argument("--out", default="outputs/battlecards/")
    args = p.parse_args()

    rows = load_win_loss(args.win_loss, args.competitor) if args.win_loss else []
    md = BattlecardGenerator().generate(args.competitor, rows)
    out = Path(args.out) / f"{args.competitor.lower().replace(' ', '_')}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(md)
    print(f"Battlecard: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
