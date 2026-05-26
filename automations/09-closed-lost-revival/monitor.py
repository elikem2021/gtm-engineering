"""Closed-lost revival monitor — runs triggers through the drafting engine."""

from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path

import httpx

from gtm_engine.config import get_settings
from gtm_engine.crm.hubspot import HubSpotClient
from gtm_engine.reengagement.closed_lost import ClosedLostMonitor, ReengagementTrigger


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--triggers", required=True)
    p.add_argument("--out", default="outputs/reengagement.json")
    p.add_argument("--hubspot-update", action="store_true",
                   help="Update the closed-lost deal with the drafted note")
    p.add_argument("--slack", action="store_true",
                   help="Send a summary to the SLACK_WEBHOOK_URL channel")
    p.add_argument("--dry-run", action="store_true")
    args = p.parse_args()

    raw = json.loads(Path(args.triggers).read_text())
    monitor = ClosedLostMonitor()
    for t in raw:
        t["original_lost_date"] = datetime.fromisoformat(t["original_lost_date"])
        monitor.add_trigger(ReengagementTrigger(**t))

    drafts = monitor.run()

    out = Path(args.out); out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(drafts, indent=2, default=str))
    print(f"Drafted {len(drafts)} re-engagement emails → {out}")

    if args.hubspot_update and not args.dry_run:
        hs = HubSpotClient()
        for d in drafts:
            trig = d["trigger"]
            email = d["email"]
            # Use the deal note as an internal record so the AE knows why
            # this trigger fired before they hit send.
            hs._http.post(  # type: ignore[attr-defined]
                "/crm/v3/objects/notes",
                json={"properties": {
                    "hs_note_body": (
                        f"[reengagement] {trig['trigger_type']}: {trig['trigger_detail']}\n\n"
                        f"Drafted subject: {email.get('subject','')}\n\n"
                        f"Original lost reason: {trig['original_lost_reason']}"
                    ),
                    "hs_timestamp": datetime.utcnow().isoformat() + "Z",
                }},
            )
        print(f"HubSpot deal notes added for {len(drafts)} triggers")

    if args.slack and not args.dry_run:
        url = get_settings().slack_webhook_url
        if not url:
            print("(no SLACK_WEBHOOK_URL — skipping)")
        else:
            summary = "*Closed-lost revival — triggered*\n" + "\n".join(
                f"• {d['trigger']['account_name']} — {d['trigger']['trigger_type']}"
                for d in drafts
            )
            r = httpx.post(url, json={"text": summary}, timeout=10.0)
            print(f"Slack POST: {r.status_code}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
