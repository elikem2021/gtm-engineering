"""Post-event automation: score attendees, sync to HubSpot, post Slack digest, write SDR brief."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import httpx

from gtm_engine.config import get_settings
from gtm_engine.crm.hubspot import HubSpotClient
from gtm_engine.events.lead_capture import EventLeadCapture


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--csv", required=True)
    p.add_argument("--event", required=True)
    p.add_argument("--out", default="outputs/event_digest.md")
    p.add_argument("--slack", action="store_true", help="POST digest summary to Slack webhook")
    p.add_argument("--dry-run", action="store_true")
    args = p.parse_args()

    hubspot = None if args.dry_run else HubSpotClient()
    pipeline = EventLeadCapture(args.event, hubspot=hubspot, dry_run=args.dry_run)

    registrants = pipeline.load_csv(args.csv)
    buckets = pipeline.route(registrants)
    pipeline.report(buckets)

    if not args.dry_run:
        synced = pipeline.sync_to_hubspot(buckets["hot"] + buckets["warm"])
        print(f"Synced {synced} contacts to HubSpot")

    out_path = pipeline.write_sdr_digest(buckets, Path(args.out))
    print(f"Digest: {out_path}")

    if args.slack:
        url = get_settings().slack_webhook_url
        if not url:
            print("(skip Slack — no SLACK_WEBHOOK_URL set)")
        else:
            summary = (
                f"*Event digest — {args.event}*\n"
                f"• Hot: {len(buckets['hot'])}  • Warm: {len(buckets['warm'])}  "
                f"• Nurture: {len(buckets['nurture'])}\n"
                f"Top 3 hot leads:\n" + "\n".join(
                    f"• {r.first_name} {r.last_name} — {r.title} @ {r.company}"
                    for r in buckets["hot"][:3]
                )
            )
            r = httpx.post(url, json={"text": summary}, timeout=10.0)
            print(f"Slack POST: {r.status_code}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
