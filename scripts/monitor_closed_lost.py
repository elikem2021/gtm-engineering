"""Run the closed-lost re-engagement monitor against a triggers JSON file.

In production this would be wired to webhooks (LinkedIn change detection,
Crunchbase funding feed, NVD CVE feed). The JSON input lets you replay /
test the drafting layer without wiring every source.

Usage:
  python scripts/monitor_closed_lost.py --triggers examples/triggers.json \\
      --out outputs/reengagement.json
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path

from gtm_engine.reengagement.closed_lost import ClosedLostMonitor, ReengagementTrigger


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--triggers", required=True)
    p.add_argument("--out", default="outputs/reengagement.json")
    args = p.parse_args()

    raw = json.loads(Path(args.triggers).read_text())
    monitor = ClosedLostMonitor()
    for t in raw:
        t["original_lost_date"] = datetime.fromisoformat(t["original_lost_date"])
        monitor.add_trigger(ReengagementTrigger(**t))

    drafts = monitor.run()
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(drafts, indent=2, default=str))
    print(f"Drafted {len(drafts)} re-engagement emails → {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
