# 02 — Event Automation (pre + post + content distribution)

> JD bullet: *Automate pre- and post-event workflows for marketing campaigns, lead capture, and content distribution*

Three runnable scripts, one per phase. They share data through CSV files and a HubSpot sync.

## Pre-event

`pre_event.py` — pulls registrants from Luma / Hopin / a Google Form export, enriches each one (domain → company size, OSS exposure heuristic), syncs to HubSpot, adds them to a Marketo program, and schedules a personalized reminder email 24h before the event.

```bash
python automations/02-event-automation/pre_event.py \
    --csv data/registrants.csv \
    --event "KubeCon EU 2026" \
    --marketo-program 19872 \
    --reminder-at "2026-06-19T09:00:00Z"
```

## Post-event

`post_event.py` — the existing `gtm_engine.events.lead_capture` pipeline plus closed-loop attribution. Reads the event's attendee list, runs ICP scoring, syncs to HubSpot with the event field set, and writes a Slack-ready digest of hot leads with LLM-drafted first-touch notes.

```bash
python automations/02-event-automation/post_event.py \
    --csv data/attendees.csv \
    --event "KubeCon EU 2026" \
    --slack
```

## Content distribution

`content_distribution.py` — takes the event's session transcripts (one .txt per session) and produces:

- A LinkedIn carousel-ready summary per session
- A 280-character Twitter/X thread per session
- A 600-word blog post draft consolidating the top 3 sessions
- A YouTube description block with timestamps

Drop the outputs into the existing repurposing flow (or just paste — they're publish-ready 90% of the time).

```bash
python automations/02-event-automation/content_distribution.py \
    --transcripts data/transcripts/ \
    --event "KubeCon EU 2026" \
    --out outputs/event_content/
```

## See also

- [`../../n8n/post-event-lead-routing.json`](../../n8n/post-event-lead-routing.json) — n8n workflow that wires the post-event script to a Slack webhook on a 1-hour delay (gives Marketing time to QA the CSV before SDRs get pinged).
- [`../../sql/event_lead_attribution.sql`](../../sql/event_lead_attribution.sql) — track every event-sourced lead through to opportunity outcome.
