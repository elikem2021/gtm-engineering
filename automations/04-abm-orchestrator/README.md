# 04 — ABM Orchestrator

> JD bullet: *Orchestrate ABM campaigns across channels with dynamic personalization and closed-loop measurement*

Run an ABM campaign end-to-end: target list in → per-account personalized assets out → multi-channel sync → attribution rollup.

## What it does

1. **Personalize per account.** For every target account, pull public signals (GitHub org footprint, hiring pages, recent news) into a dossier. Generate a 1:1 outreach packet: email subject + body, LinkedIn DM, display ad headline + body, three talking points. Every claim is grounded in the dossier — no fabrication.

2. **Sync to channels.**
   - **HubSpot** — drop the account into the campaign's marketing list with the personalized fields populated as custom contact properties (`abm_hook_1`, `abm_hook_2`, etc.) that templates pull from.
   - **LinkedIn Matched Audiences** — emit a CSV ready to upload to Campaign Manager.
   - **Display ads** — emit a CSV of company names ready for the demand-side platform (RollWorks / Demandbase / 6sense).
   - **SDR outreach** — write a per-account note to Outreach/Apollo/Salesloft via CSV import.

3. **Measure closed-loop.** After 30/60/90 days, run the SQL attribution query against the warehouse to credit each channel and each campaign with influenced pipeline. Outputs a markdown report and a JSON for downstream dashboards.

## Run

```bash
# Step 1: generate the campaign assets
python automations/04-abm-orchestrator/orchestrator.py \
    --accounts data/abm_q3.csv \
    --campaign "Q3-FY26-FinServ-Wave" \
    --out outputs/abm_q3/

# Step 2: (30 days later) attribution rollup
python automations/04-abm-orchestrator/attribution.py \
    --campaign "Q3-FY26-FinServ-Wave" \
    --sql sql/abm_attribution.sql \
    --warehouse-dsn "$WAREHOUSE_DSN" \
    --out outputs/abm_q3/attribution.md
```

## Why this matters

Most ABM "personalization" is a mail-merge on the company name. Buyers see through it in 2 seconds. This module forces the LLM to ground every claim in a specific signal from the dossier — no signal, no claim. That's the difference between "I noticed [Company] is in [industry]" and "your GitHub org just open-sourced a Rust SDK on April 22 — three guesses what's coming up in your next audit."

## See also

- [`../../n8n/abm-trigger-orchestration.json`](../../n8n/abm-trigger-orchestration.json) — n8n workflow that triggers re-personalization when an account's GitHub org commits to a new language.
- [`../../sql/abm_attribution.sql`](../../sql/abm_attribution.sql) — the U-shaped multi-touch attribution model.
