"""Generate a QBR deck markdown from a YAML or JSON inputs file.

Usage:
  python scripts/generate_qbr.py --inputs examples/qbr_inputs.yaml \\
      --out outputs/qbr_acme.md
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import yaml

from gtm_engine.qbr.deck_generator import QBRGenerator, QBRInputs


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--inputs", required=True)
    p.add_argument("--out", default="outputs/qbr.md")
    args = p.parse_args()

    path = Path(args.inputs)
    raw = path.read_text()
    data = yaml.safe_load(raw) if path.suffix in (".yaml", ".yml") else json.loads(raw)
    inputs = QBRInputs(**data)

    gen = QBRGenerator()
    out = gen.write(inputs, Path(args.out))
    print(f"QBR written: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
