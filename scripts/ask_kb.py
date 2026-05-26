"""Ask the Sales/CS knowledge base a question.

Usage:
  python scripts/ask_kb.py --kb docs/knowledge --q "How do we handle Cargo deps?"
"""

from __future__ import annotations

import argparse
import json

from gtm_engine.knowledge.searchable_kb import KnowledgeBase


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--kb", required=True, help="Folder of markdown docs")
    p.add_argument("--q", required=True, help="Question to ask")
    args = p.parse_args()

    kb = KnowledgeBase()
    n = kb.ingest(args.kb)
    print(f"Indexed {n} chunks from {args.kb}")
    result = kb.ask(args.q)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
