"""Weekly forecast snapshot + week-over-week movers + slip detection."""

from __future__ import annotations

import argparse
import csv
import json
from datetime import date
from pathlib import Path

from gtm_engine.forecasting.pipeline_forecast import Forecaster, Opportunity


def _load(path: str) -> dict[str, dict]:
    out: dict[str, dict] = {}
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            out[r["id"]] = r
    return out


def _to_opp(r: dict) -> Opportunity:
    return Opportunity(
        id=r["id"], name=r["name"], amount=float(r["amount"]),
        stage=r["stage"],
        close_date=date.fromisoformat(r["close_date"]),
        probability=float(r.get("probability", 0.5)),
        segment=r.get("segment", "Mid-Market"),
        activity_summary=r.get("activity_summary", ""),
    )


def _movers(current: dict[str, dict], prev: dict[str, dict]) -> dict:
    stage_changes, amount_changes, slipped = [], [], []
    for oid, c in current.items():
        p = prev.get(oid)
        if not p: continue
        if c["stage"] != p["stage"]:
            stage_changes.append({"id": oid, "name": c["name"], "from": p["stage"], "to": c["stage"]})
        if float(c["amount"]) != float(p["amount"]):
            amount_changes.append({"id": oid, "name": c["name"],
                                   "from": float(p["amount"]), "to": float(c["amount"])})
        if c["close_date"] != p["close_date"]:
            slipped.append({"id": oid, "name": c["name"],
                            "from": p["close_date"], "to": c["close_date"]})
    return {"stage_changes": stage_changes, "amount_changes": amount_changes, "slipped": slipped}


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--csv", required=True, help="Current week pipeline CSV")
    p.add_argument("--previous", help="Last week pipeline CSV for deltas")
    p.add_argument("--out", default="outputs/forecast_week.md")
    args = p.parse_args()

    current_raw = _load(args.csv)
    opps = [_to_opp(r) for r in current_raw.values()]
    fc = Forecaster()
    ev = fc.expected_value(opps)

    lines = [f"# Forecast snapshot — week of {date.today().isoformat()}\n",
             f"**Total pipeline:** ${ev['total_pipeline']:,.0f}",
             f"**Weighted forecast:** ${ev['weighted_forecast']:,.0f}\n",
             "## By stage\n",
             "| Stage | Count | Pipeline | Weighted |",
             "|---|---:|---:|---:|"]
    for stage, row in ev["by_stage"].items():
        lines.append(f"| {stage} | {row['count']} | ${row['amount']:,.0f} | ${row['weighted']:,.0f} |")

    if args.previous:
        prev_raw = _load(args.previous)
        m = _movers(current_raw, prev_raw)
        lines.append("\n## Week-over-week movers\n")
        lines.append(f"- Stage changes: {len(m['stage_changes'])}")
        lines.append(f"- Amount changes: {len(m['amount_changes'])}")
        lines.append(f"- Close-date slips: {len(m['slipped'])}\n")
        if m["slipped"]:
            lines.append("### Slipped close dates\n")
            for s in m["slipped"]:
                lines.append(f"- **{s['name']}**: {s['from']} → {s['to']}")

    out = Path(args.out); out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines))
    print(f"Forecast snapshot: {out}")
    print(json.dumps(ev, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
