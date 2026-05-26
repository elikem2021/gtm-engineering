# 07 — Reporting Automation (QBR + competitive + weekly business review)

> JD bullet: *Automate QBR decks, competitive briefs, and reporting from product usage, revenue, and account health signals*

Three scripts feeding off the same warehouse + CRM data, each producing a different deliverable.

| Script | Output | Frequency |
|---|---|---|
| `qbr.py` | Per-account QBR deck (markdown → PPTX) | Per renewal cycle |
| `battlecard.py` | Per-competitor battlecard with sourced research | Refreshed quarterly |
| `weekly_business_review.py` | Cross-team WBR markdown for the Monday revenue stand-up | Weekly |

All three call into the library code in `src/gtm_engine/` — the scripts here are orchestration over real data sources.

## Per-account QBR

```bash
python automations/07-reporting-automation/qbr.py \
    --account-id 001A1A1A \
    --quarter "Q3 FY26" \
    --warehouse-dsn "$WAREHOUSE_DSN" \
    --out outputs/qbrs/
```

Pulls account 360 from Salesforce, product usage from the warehouse, support summary from Zendesk, and feeds them to `gtm_engine.qbr.QBRGenerator`. The CSM reviews and tightens — doesn't write from scratch.

## Competitive battlecard

```bash
python automations/07-reporting-automation/battlecard.py \
    --competitor "Black Duck" \
    --win-loss data/win_loss.csv \
    --out outputs/battlecards/black_duck.md
```

## Weekly business review

```bash
python automations/07-reporting-automation/weekly_business_review.py \
    --warehouse-dsn "$WAREHOUSE_DSN" \
    --out outputs/wbr.md
```

Combines: pipeline movement (from `sql/pipeline_velocity.sql`), top-10 account health risks (from `sql/account_health.sql`), event lead attribution last quarter (from `sql/event_lead_attribution.sql`), and ABM channel performance (from `sql/abm_attribution.sql`). One markdown file. Pasted into a Slack canvas every Monday at 8am.

## See also

- [`../../sql/`](../../sql/) — all the queries these scripts run
- [`../../examples/output_qbr_northwind.md`](../../examples/output_qbr_northwind.md) — sample QBR
- [`../../examples/output_battlecard_blackduck.md`](../../examples/output_battlecard_blackduck.md) — sample battlecard
