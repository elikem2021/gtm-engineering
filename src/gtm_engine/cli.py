"""Minimal CLI surface so `gtm-engine <subcommand>` works after `pip install -e .`.

Each subcommand wraps a script under scripts/. Kept thin on purpose — the
real work lives in the modules.
"""

from __future__ import annotations

import argparse
import sys


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="gtm-engine", description="GTM engineering toolkit")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("event-leads", help="Process event registrants → CRM + SDR digest")
    sub.add_parser("battlecard", help="Generate a competitive battlecard")
    sub.add_parser("forecast", help="Run pipeline forecast")
    sub.add_parser("qbr", help="Generate a QBR deck")
    sub.add_parser("closed-lost", help="Run closed-lost re-engagement monitor")
    sub.add_parser("ask", help="Ask the Sales/CS knowledge base a question")

    args = p.parse_args(argv)
    # Each subcommand defers to a script for the actual orchestration so we
    # don't tangle the library code with argparse plumbing.
    mapping = {
        "event-leads": "scripts.run_lead_capture",
        "battlecard": "scripts.generate_battlecard",
        "forecast": "scripts.forecast_pipeline",
        "qbr": "scripts.generate_qbr",
        "closed-lost": "scripts.monitor_closed_lost",
        "ask": "scripts.ask_kb",
    }
    mod = __import__(mapping[args.cmd], fromlist=["main"])
    return int(mod.main() or 0)


if __name__ == "__main__":
    sys.exit(main())
