"""AI tool evaluator — runs each task across each provider and grades the output.

Two-pass evaluation: model A produces the answer, model B grades it against
the rubric. We use the smallest-cheapest model in the pool as the grader to
keep eval cost low and to avoid the "grading yourself" bias. If only one
provider is configured, eval still runs but the grader caveat is logged.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import yaml

from gtm_engine.llm import Message, get_llm


def _provider_model(spec: str) -> tuple[str, str]:
    provider, _, model = spec.partition(":")
    return provider, model or "gpt-4o-mini"


def _run_task(provider: str, model: str, task: dict) -> dict:
    backend = get_llm(provider)
    t0 = time.time()
    out = backend.complete(
        [Message("system", task["system"]), Message("user", task["user"])],
        model=model,
        temperature=0.3,
        max_tokens=800,
    )
    elapsed = time.time() - t0
    return {"output": out, "latency_s": round(elapsed, 2)}


def _grade(grader_provider: str, grader_model: str, task: dict, output: str) -> dict:
    backend = get_llm(grader_provider)
    rubric = "\n".join(f"- {r}" for r in task["rubric"])
    system = (
        "You are a strict evaluator. Score the output against the rubric on a "
        "0-2 scale per criterion (0 = miss, 1 = partial, 2 = full). Return JSON "
        "with keys: scores (array of {criterion, score, reason}), total (0-10), "
        "verdict (one of: poor, ok, strong)."
    )
    user = f"Task: {task['description']}\n\nRubric:\n{rubric}\n\nOutput:\n{output}"
    out = backend.complete(
        [Message("system", system), Message("user", user)],
        model=grader_model, temperature=0.0, max_tokens=600,
    )
    cleaned = out.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        return {"total": 0, "verdict": "parse_error", "raw": out}


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--providers", nargs="+", required=True,
                   help="provider:model specs, e.g. openai:gpt-4o-mini perplexity:sonar")
    p.add_argument("--tasks", required=True, help="YAML task definitions")
    p.add_argument("--grader", default="openai:gpt-4o-mini")
    p.add_argument("--out", default="outputs/ai_eval.md")
    args = p.parse_args()

    tasks = yaml.safe_load(Path(args.tasks).read_text())
    grader_provider, grader_model = _provider_model(args.grader)

    results: list[dict] = []
    for task in tasks:
        for spec in args.providers:
            provider, model = _provider_model(spec)
            label = f"{provider}:{model}"
            print(f"→ {task['id']:35s}  {label}")
            try:
                run = _run_task(provider, model, task)
                grade = _grade(grader_provider, grader_model, task, run["output"])
                results.append({
                    "task": task["id"],
                    "provider": label,
                    "latency_s": run["latency_s"],
                    "score": grade.get("total", 0),
                    "verdict": grade.get("verdict", "?"),
                    "output": run["output"],
                    "grade_detail": grade,
                })
            except Exception as e:
                results.append({"task": task["id"], "provider": label, "error": str(e)})

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)

    # Aggregate matrix
    providers = sorted({r["provider"] for r in results})
    task_ids = [t["id"] for t in tasks]

    lines = ["# AI tool evaluation\n",
             f"Grader: `{args.grader}`\n",
             "## Score matrix (0-10)\n",
             "| Task | " + " | ".join(providers) + " |",
             "|---|" + "---|" * len(providers)]
    for tid in task_ids:
        row = [tid]
        for prov in providers:
            r = next((x for x in results if x["task"] == tid and x["provider"] == prov), None)
            row.append(str(r.get("score", "—")) if r else "—")
        lines.append("| " + " | ".join(row) + " |")

    lines.append("\n## Latency (seconds)\n")
    lines.append("| Task | " + " | ".join(providers) + " |")
    lines.append("|---|" + "---|" * len(providers))
    for tid in task_ids:
        row = [tid]
        for prov in providers:
            r = next((x for x in results if x["task"] == tid and x["provider"] == prov), None)
            row.append(str(r.get("latency_s", "—")) if r else "—")
        lines.append("| " + " | ".join(row) + " |")

    lines.append("\n## Sample outputs\n")
    for r in results:
        if "output" not in r:
            continue
        lines.append(f"### {r['task']} — {r['provider']} (score {r['score']}/10)\n")
        lines.append("```\n" + r["output"][:1500] + ("\n…" if len(r["output"]) > 1500 else "") + "\n```\n")

    out.write_text("\n".join(lines))
    print(f"\nReport: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
