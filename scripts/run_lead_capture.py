"""Process event registrants → score → CRM sync → SDR digest.

Usage:
  python scripts/run_lead_capture.py --csv examples/event_registrants.csv \\
      --event "KubeCon NA 2026" --out outputs/kubecon_digest.md
  python scripts/run_lead_capture.py --csv ... --dry-run   # skip HubSpot
"""

from __future__ import annotations

import argparse
from pathlib import Path

from gtm_engine.crm.hubspot import HubSpotClient
from gtm_engine.events.lead_capture import EventLeadCapture


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--csv", required=True)
    p.add_argument("--event", required=True)
    p.add_argument("--out", default="outputs/event_digest.md")
    p.add_argument("--dry-run", action="store_true", help="Skip HubSpot writes")
    args = p.parse_args()

    hubspot = None if args.dry_run else HubSpotClient()
    pipeline = EventLeadCapture(args.event, hubspot=hubspot, dry_run=args.dry_run)

    registrants = pipeline.load_csv(args.csv)
    buckets = pipeline.route(registrants)
    pipeline.report(buckets)

    if not args.dry_run:
        # Sync hot + warm only. Nurture gets a separate weekly batch.
        synced = pipeline.sync_to_hubspot(buckets["hot"] + buckets["warm"])
        print(f"Synced {synced} contacts to HubSpot")

    out = pipeline.write_sdr_digest(buckets, Path(args.out))
    print(f"Digest written: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
