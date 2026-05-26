"""Weekly business review — one markdown file for Monday's revenue stand-up.

Composes four sections from four SQL queries against the warehouse:
  1. Pipeline movement (sql/pipeline_velocity.sql) — slip count, biggest movers
  2. Account health risks (sql/account_health.sql) — bottom 10
  3. Event lead attribution (sql/event_lead_attribution.sql) — last quarter
  4. ABM channel performance (sql/abm_attribution.sql)

If the warehouse DSN isn't set we fall back to local CSVs in ./warehouse/
via DuckDB so the script always produces an output to look at.
"""

from __future__ import annotations

import argparse
import os
from datetime import date
from pathlib import Path

from gtm_engine.llm import generate


def _run(sql: str, dsn: str | None) -> list[dict]:
    if dsn:
        from sqlalchemy import create_engine, text  # type: ignore
        engine = create_engine(dsn)
        with engine.connect() as c:
            return [dict(r) for r in c.execute(text(sql)).mappings().all()]
    import duckdb  # type: ignore
    con = duckdb.connect()
    here = Path("warehouse")
    if here.exists():
        for csv in here.glob("*.csv"):
            con.execute(f"CREATE VIEW {csv.stem} AS SELECT * FROM read_csv_auto('{csv}')")
    return con.execute(sql).fetchdf().to_dict(orient="records")


def _exec_summary(sections: dict[str, list[dict]]) -> str:
    """Three sentences. Reads like a human wrote them."""
    return generate(
        "You are the head of RevOps writing the opening of the Monday WBR. "
        "Three sentences. Numbers cited. No buzzwords. Tone: direct, dry.",
        f"Section data:\n{sections}",
        max_tokens=300, temperature=0.2,
    )


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--warehouse-dsn", default=os.getenv("WAREHOUSE_DSN"))
    p.add_argument("--out", default="outputs/wbr.md")
    p.add_argument("--sql-dir", default="sql")
    args = p.parse_args()

    sql_dir = Path(args.sql_dir)
    sections = {}
    for name, file in [("velocity", "pipeline_velocity.sql"),
                       ("health",   "account_health.sql"),
                       ("event",    "event_lead_attribution.sql"),
                       ("abm",      "abm_attribution.sql")]:
        try:
            sections[name] = _run((sql_dir / file).read_text(), args.warehouse_dsn)[:25]
        except Exception as e:
            print(f"(skipping {name}: {e})")
            sections[name] = []

    out = Path(args.out); out.parent.mkdir(parents=True, exist_ok=True)
    lines = [f"# Weekly business review — {date.today().isoformat()}\n"]
    try:
        lines.append(_exec_summary(sections))
    except Exception as e:
        lines.append(f"_(exec summary skipped: {e})_")

    def _table(title: str, rows: list[dict]) -> None:
        if not rows:
            return
        cols = list(rows[0].keys())
        lines.append(f"\n## {title}\n")
        lines.append("| " + " | ".join(cols) + " |")
        lines.append("|" + "|".join("---" for _ in cols) + "|")
        for r in rows[:10]:
            lines.append("| " + " | ".join(str(r.get(c, "")) for c in cols) + " |")

    _table("Pipeline slip risk (top 10)",         [r for r in sections.get("velocity", []) if r.get("velocity_flag") == "SLIP_RISK"])
    _table("Account health — bottom 10",          sections.get("health", []))
    _table("Event lead attribution",              sections.get("event", []))
    _table("ABM channel performance",             sections.get("abm", []))

    out.write_text("\n".join(lines))
    print(f"WBR: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
