"""Run a forecast against a CSV pipeline export (or, with --salesforce, live SF).

Usage:
  python scripts/forecast_pipeline.py --csv examples/pipeline.csv \\
      --out outputs/forecast.json
  python scripts/forecast_pipeline.py --salesforce --quarter Q2 \\
      --out outputs/forecast_q2.json
"""

from __future__ import annotations

import argparse
import csv
import json
from datetime import date
from pathlib import Path

from gtm_engine.forecasting.pipeline_forecast import Forecaster, Opportunity


def _from_csv(path: str) -> list[Opportunity]:
    out = []
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            out.append(
                Opportunity(
                    id=r["id"],
                    name=r["name"],
                    amount=float(r["amount"]),
                    stage=r["stage"],
                    close_date=date.fromisoformat(r["close_date"]),
                    probability=float(r.get("probability", 0.5)),
                    segment=r.get("segment", "Mid-Market"),
                    activity_summary=r.get("activity_summary", ""),
                    last_activity_days_ago=(
                        int(r["last_activity_days_ago"])
                        if r.get("last_activity_days_ago")
                        else None
                    ),
                )
            )
    return out


def _from_salesforce(quarter: str) -> list[Opportunity]:
    from gtm_engine.crm.salesforce import SalesforceClient
    sf = SalesforceClient()
    rows = sf.open_pipeline(quarter)
    out = []
    for r in rows:
        out.append(
            Opportunity(
                id=r["Id"],
                name=r["Name"],
                amount=float(r.get("Amount") or 0),
                stage=r.get("StageName", ""),
                close_date=date.fromisoformat(r["CloseDate"]),
                probability=float(r.get("Probability") or 0) / 100,
            )
        )
    return out


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--csv")
    p.add_argument("--salesforce", action="store_true")
    p.add_argument("--quarter")
    p.add_argument("--llm", action="store_true", help="Run LLM commit/upside scoring")
    p.add_argument("--out", default="outputs/forecast.json")
    args = p.parse_args()

    if args.salesforce:
        opps = _from_salesforce(args.quarter or "")
    elif args.csv:
        opps = _from_csv(args.csv)
    else:
        raise SystemExit("Provide --csv or --salesforce")

    fc = Forecaster()
    result = {"expected_value": fc.expected_value(opps)}
    if args.llm:
        result["categorized"] = fc.categorize(opps)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2, default=str))
    print(f"Forecast written: {out}")
    print(json.dumps(result["expected_value"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
