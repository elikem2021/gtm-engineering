"""Pre-event automation: registrants → enrichment → HubSpot → Marketo program → reminder schedule."""

from __future__ import annotations

import argparse
import csv
from datetime import datetime
from pathlib import Path

from gtm_engine.crm.hubspot import HubSpotClient
from gtm_engine.crm.marketo import MarketoClient
from gtm_engine.events.lead_capture import EventLeadCapture


def _enrich(domain: str) -> dict:
    """Stub enrichment — wire to Clearbit / Apollo / your data provider."""
    # Heuristic: free-mail domains are individual contributors; everything else
    # gets a "potentially relevant" flag. Replace with Apollo enrich in prod.
    free_mail = {"gmail.com", "yahoo.com", "outlook.com", "icloud.com", "proton.me"}
    return {"is_corporate": domain not in free_mail, "domain": domain}


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--csv", required=True)
    p.add_argument("--event", required=True)
    p.add_argument("--marketo-program", type=int)
    p.add_argument("--reminder-at", help="ISO datetime when reminder should be queued")
    p.add_argument("--dry-run", action="store_true")
    args = p.parse_args()

    pipeline = EventLeadCapture(args.event, dry_run=args.dry_run)
    registrants = pipeline.load_csv(args.csv)

    enriched = []
    for r in registrants:
        info = _enrich(r.domain)
        r.raw.update(info)
        enriched.append(r)

    print(f"Loaded {len(enriched)} registrants ({sum(1 for r in enriched if r.raw.get('is_corporate'))} corporate)")

    if not args.dry_run:
        hubspot = HubSpotClient()
        for r in enriched:
            hubspot.upsert_contact(r.email, {
                "firstname": r.first_name, "lastname": r.last_name,
                "company": r.company, "jobtitle": r.title,
                "recent_event_registered": args.event,
                "lifecyclestage": "lead",
            })
        print(f"Synced {len(enriched)} contacts to HubSpot")

    if args.marketo_program and not args.dry_run:
        marketo = MarketoClient()
        leads = [{"email": r.email, "firstName": r.first_name, "lastName": r.last_name,
                  "company": r.company, "title": r.title} for r in enriched]
        # Marketo upserts leads first, then sets program status.
        upsert_result = marketo.upsert_leads(leads)
        print(f"Marketo upsert: {upsert_result['total']} leads")
        marketo.add_to_program(args.marketo_program, leads, status="Registered")
        print(f"Added to Marketo program {args.marketo_program}")

    if args.reminder_at:
        # The actual queue mechanism is whatever you use — Marketo smart campaign,
        # SendGrid scheduled send, or n8n Cron trigger. We write a manifest here.
        manifest = Path("outputs") / f"reminder_{args.event.replace(' ', '_')}.csv"
        manifest.parent.mkdir(parents=True, exist_ok=True)
        with manifest.open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["email", "first_name", "send_at", "event"])
            for r in enriched:
                w.writerow([r.email, r.first_name, args.reminder_at, args.event])
        print(f"Reminder manifest: {manifest}  (pick up via n8n cron or Marketo smart campaign)")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
