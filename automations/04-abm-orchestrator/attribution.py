"""ABM attribution rollup — runs sql/abm_attribution.sql against the warehouse and renders a markdown report.

Supports any DB-API 2.0 connection. We try, in order: DuckDB (against a local
CSV folder for testing), then a generic SQLAlchemy URL for prod warehouses.
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path


def _read_with_duckdb(sql: str) -> list[dict]:
    import duckdb  # type: ignore
    con = duckdb.connect()
    # Convention: when running locally we expect the warehouse-equivalent tables
    # to be parquet/CSV files in ./warehouse/. Map them as views.
    here = Path("warehouse")
    if here.exists():
        for csv in here.glob("*.csv"):
            con.execute(f"CREATE VIEW {csv.stem} AS SELECT * FROM read_csv_auto('{csv}')")
    df = con.execute(sql).fetchdf()
    return df.to_dict(orient="records")


def _read_with_sqlalchemy(sql: str, dsn: str) -> list[dict]:
    from sqlalchemy import create_engine, text  # type: ignore
    engine = create_engine(dsn)
    with engine.connect() as conn:
        rows = conn.execute(text(sql)).mappings().all()
    return [dict(r) for r in rows]


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--campaign", required=True)
    p.add_argument("--sql", default="sql/abm_attribution.sql")
    p.add_argument("--warehouse-dsn", default=os.getenv("WAREHOUSE_DSN"))
    p.add_argument("--out", default="outputs/abm_attribution.md")
    args = p.parse_args()

    sql = Path(args.sql).read_text()

    rows = (
        _read_with_sqlalchemy(sql, args.warehouse_dsn)
        if args.warehouse_dsn
        else _read_with_duckdb(sql)
    )

    out = Path(args.out); out.parent.mkdir(parents=True, exist_ok=True)
    lines = [f"# ABM attribution — {args.campaign}\n",
             "| Target list | Channel | Opps influenced | Attributed pipeline | Attributed revenue |",
             "|---|---|---:|---:|---:|"]
    for r in rows:
        lines.append(
            f"| {r.get('target_list_name','')} | {r.get('channel','')} "
            f"| {r.get('opps_influenced',0)} "
            f"| ${(r.get('attributed_pipeline') or 0):,} "
            f"| ${(r.get('attributed_revenue') or 0):,} |"
        )
    out.write_text("\n".join(lines))
    print(f"Attribution report: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
