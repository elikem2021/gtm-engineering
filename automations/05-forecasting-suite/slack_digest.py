"""Compose the weekly Slack message from the forecast + risk outputs."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

import httpx

from gtm_engine.config import get_settings


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--forecast", required=True, help="forecast_week.md")
    p.add_argument("--risk", help="renewal_risk.csv")
    p.add_argument("--top-n", type=int, default=3)
    p.add_argument("--dry-run", action="store_true")
    args = p.parse_args()

    forecast_md = Path(args.forecast).read_text()
    headline = "\n".join(forecast_md.splitlines()[:6])

    top_risks: list[str] = []
    if args.risk and Path(args.risk).exists():
        with open(args.risk, newline="") as f:
            rows = list(csv.DictReader(f))
        for row in rows[: args.top_n]:
            top_risks.append(
                f"• *{row.get('account_id', '?')}* — risk {float(row.get('renewal_risk', 0)):.0%}"
                f"  ({row.get('risk_band', '?')}, renews in {row.get('days_to_renewal', '?')}d)"
            )

    body = headline
    if top_risks:
        body += "\n\n*Top renewal risks*\n" + "\n".join(top_risks)

    if args.dry_run:
        print(body)
        return 0

    url = get_settings().slack_webhook_url
    if not url:
        print("No SLACK_WEBHOOK_URL — dumping to stdout:")
        print(body)
        return 0

    r = httpx.post(url, json={"text": body}, timeout=10.0)
    print(f"Slack POST: {r.status_code}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
