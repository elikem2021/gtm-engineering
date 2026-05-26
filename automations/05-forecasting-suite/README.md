# 05 — Forecasting Suite

> JD bullet: *Enhance revenue forecasting with AI-assisted frameworks, automated performance tracking, and predictive analytics*

Three layers, each runnable on its own:

| Script | Layer | What it does |
|---|---|---|
| `weekly_tracker.py` | Performance tracking | Weekly forecast snapshot + deal-slip detection + AE leaderboard. Posts to Slack. |
| `renewal_risk_model.py` | Predictive analytics | scikit-learn GradientBoosting model on `sql/renewal_risk_features.sql`. Outputs renewal-risk probability per account. |
| `slack_digest.py` | Distribution | Pretty-prints the week's forecast + top 3 movers + top 3 risks into the #revenue Slack channel. |

The mechanical forecast (stage-weighted EV) and the LLM commit/upside scoring live in `gtm_engine.forecasting.pipeline_forecast` — the scripts here just orchestrate.

## Weekly tracker

```bash
python automations/05-forecasting-suite/weekly_tracker.py \
    --csv data/pipeline_current.csv \
    --previous data/pipeline_last_week.csv \
    --out outputs/forecast_week.md
```

Calls `sql/pipeline_velocity.sql` to detect deals dwelling >1.5x segment median in their current stage. Cross-references against last week's snapshot to surface stage changes, amount changes, and close-date slips.

## Renewal risk model

```bash
# Train (one-off, monthly retrain on a cron)
python automations/05-forecasting-suite/renewal_risk_model.py train \
    --features data/renewal_features.csv \
    --model-path models/renewal_risk.pkl

# Score the at-risk book
python automations/05-forecasting-suite/renewal_risk_model.py score \
    --features data/renewal_features.csv \
    --model-path models/renewal_risk.pkl \
    --out outputs/renewal_risk.csv
```

Feature set comes from `sql/renewal_risk_features.sql` — engineered features (deltas, not raw counts) because raw counts wash out in a heterogeneous customer base. Model: GradientBoostingClassifier, calibrated probabilities, feature importance dumped to JSON alongside the model so RevOps can audit which signals are driving each score.

## Slack digest

```bash
python automations/05-forecasting-suite/slack_digest.py \
    --forecast outputs/forecast_week.md \
    --risk outputs/renewal_risk.csv
```

Reads the week's outputs, picks the headline numbers and the top 3 movers/risks, posts a single message to Slack. Designed to be the first thing your CRO sees on Monday morning.

## See also

- [`../../n8n/weekly-forecast-digest.json`](../../n8n/weekly-forecast-digest.json) — n8n cron workflow that runs all three scripts in sequence every Sunday night.
- [`../../sql/pipeline_velocity.sql`](../../sql/pipeline_velocity.sql), [`../../sql/renewal_risk_features.sql`](../../sql/renewal_risk_features.sql)
