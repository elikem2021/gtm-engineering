# 09 — Closed-Lost Revival

> JD bullet: *Launch AI-driven re-engagement campaigns to revive closed-lost opportunities*

Continuously watches closed-lost accounts for high-signal trigger events, then drafts a re-engagement email that **acknowledges the original lost reason** and ties the new outreach to the specific trigger.

## The triggers

| Trigger | Source (in production) |
|---|---|
| Champion job change | LinkedIn change-detection webhook → Apollo enrich |
| Funding round | Crunchbase / Tracxn API |
| Regulatory mandate | Hand-curated regulatory calendar (CRA, EO 14028, FDA premarket) |
| Public security incident | NVD CVE feed cross-referenced to the prospect's reported stack |
| Competitor displacement | G2 review monitor (review mentioning the competitor's name + "switching" / "churn") |

The repo ships a JSON-based trigger feeder so you can replay/test the drafting logic without wiring every source.

## Run

```bash
python automations/09-closed-lost-revival/monitor.py \
    --triggers data/triggers.json \
    --hubspot-update \
    --slack \
    --out outputs/reengagement.json
```

Each trigger produces:
- **A subject line** referencing the trigger
- **A 4-sentence body** that explicitly acknowledges the original lost reason ("when we last spoke you said procurement had standardized on Sonatype — I noticed the renewal hits next quarter and wanted to share what's changed on our side")
- **An internal note** for the deal record in HubSpot/Salesforce so the AE knows why this re-engagement was triggered

## Why the acknowledgment matters

The 2-line re-engagement that pretends the prior conversation didn't happen is what kills this motion. Every salesperson who's ever received "just checking in!" 9 months after they explicitly said no knows this. The module specifically prompts the model to reference the original lost reason — it's the difference between "low effort" and "this person actually paid attention to my last response."

## See also

- [`../../n8n/closed-lost-monitor.json`](../../n8n/closed-lost-monitor.json) — n8n workflow that consumes LinkedIn change webhooks and pipes them into the monitor.
- [`../../n8n/champion-job-change.json`](../../n8n/champion-job-change.json) — narrower workflow just for the champion-job-change trigger.
