"""Generate a competitive battlecard for a named competitor.

Usage:
  python scripts/generate_battlecard.py --competitor "Black Duck" \\
      --win-loss examples/win_loss.csv --out outputs/battlecard_blackduck.md
"""

from __future__ import annotations

import argparse
from pathlib import Path

from gtm_engine.competitive.battlecard import BattlecardGenerator, load_win_loss


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--competitor", required=True)
    p.add_argument("--win-loss", help="Path to win/loss CSV")
    p.add_argument("--out", default="outputs/battlecard.md")
    args = p.parse_args()

    rows = load_win_loss(args.win_loss, args.competitor) if args.win_loss else []
    gen = BattlecardGenerator()
    md = gen.generate(args.competitor, rows)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(md)
    print(f"Battlecard written: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
