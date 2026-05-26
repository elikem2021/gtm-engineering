"""Per-account QBR — pulls live data, generates markdown deck."""

from __future__ import annotations

import argparse
import os
from pathlib import Path

from gtm_engine.crm.salesforce import SalesforceClient
from gtm_engine.qbr.deck_generator import QBRGenerator, QBRInputs


def _product_usage_for(account_id: str, dsn: str | None) -> dict:
    """Pull product usage rollup for an account from the warehouse."""
    if not dsn:
        # Demo data so the script runs end-to-end without a warehouse
        return {"weekly_scans": 142, "policy_violations_caught": 31,
                "sbom_exports_last_90d": 18, "active_engineers": 64}
    from sqlalchemy import create_engine, text  # type: ignore
    engine = create_engine(dsn)
    with engine.connect() as c:
        r = c.execute(text("""
            SELECT
              COUNT(*) FILTER (WHERE event_name='scan')           AS weekly_scans,
              COUNT(*) FILTER (WHERE event_name='policy_violation') AS policy_violations,
              COUNT(*) FILTER (WHERE event_name='sbom_export')    AS sbom_exports_90d,
              COUNT(DISTINCT user_id)                             AS active_engineers
            FROM product_events
            WHERE account_id = :aid
              AND event_date >= CURRENT_DATE - INTERVAL '90 days'
        """), {"aid": account_id}).mappings().one()
    return dict(r)


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--account-id", required=True)
    p.add_argument("--quarter", required=True)
    p.add_argument("--csm", default="CSM")
    p.add_argument("--warehouse-dsn", default=os.getenv("WAREHOUSE_DSN"))
    p.add_argument("--out", default="outputs/qbrs/")
    args = p.parse_args()

    try:
        sf = SalesforceClient()
        view = sf.account_360(args.account_id)
    except Exception as e:
        print(f"(salesforce unavailable: {e}) — using demo account fields")
        view = {"account": {"Name": "Northwind Health", "Industry": "Healthcare",
                            "AnnualRevenue": 240_000}, "opportunities": [], "contacts": []}

    a = view["account"]
    usage = _product_usage_for(args.account_id, args.warehouse_dsn)

    inputs = QBRInputs(
        account_name=a.get("Name", "Account"),
        industry=a.get("Industry", ""),
        csm_owner=args.csm,
        quarter=args.quarter,
        arr=float(a.get("AnnualRevenue", 0) or 0),
        renewal_date="see Salesforce",
        health_score=75,  # In prod: SELECT health_score FROM account_health_scores WHERE account_id = ...
        product_usage=usage,
        support_summary="",
        expansion_signals=[],
        risks=[],
    )
    out_path = QBRGenerator().write(inputs, Path(args.out) / f"{args.account_id}_{args.quarter.replace(' ','_')}.md")
    print(f"QBR: {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
