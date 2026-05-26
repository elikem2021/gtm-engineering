# 01 — AI Tool Evaluator

> JD bullet: *Evaluate and implement emerging AI tools to drive measurable GTM efficiency and effectiveness*

A reproducible benchmark harness for AI tools across GTM tasks. Drop in any LLM (OpenAI, Perplexity, Gemini, or anything OpenAI-compatible), define the tasks once, and get a comparison matrix with per-task cost, latency, and a rubric-graded quality score.

## What it answers

When the head of marketing asks "should we pay for ChatGPT Enterprise or Gemini Business?" — this is the artifact you bring back. Not vibes, not a tweet thread. A reproducible eval over the actual jobs your team needs the model to do.

## Tasks shipped

The default `tasks.yaml` covers six representative GTM jobs:

1. **Cold email rewrite** — input a bad SDR draft, ask for a tightened version
2. **Account research summary** — turn a 10-K excerpt into a 1-page brief
3. **QBR narrative paragraph** — generate the executive summary slide
4. **Competitive comparison** — write a "Us vs. Competitor X" paragraph
5. **Closed-lost re-engagement subject line** — given a trigger event, produce 5 subject lines
6. **JSON extraction** — pull structured fields from a free-text discovery note (tests instruction-following)

Each task carries a graded rubric (5 criteria, 0-2 each, max 10) the model is asked to score itself against — then a second model grades the first model's output as a check.

## Run

```bash
export OPENAI_API_KEY=...
export PERPLEXITY_API_KEY=...
python automations/01-ai-tool-evaluator/evaluate.py \
    --providers openai:gpt-4o-mini openai:gpt-4o perplexity:sonar \
    --tasks automations/01-ai-tool-evaluator/tasks.yaml \
    --out outputs/ai_eval.md
```

Output is a markdown report ready to paste into Notion or attach to a tooling-budget memo.

## What "good" looks like

The eval is wrong if the rubric is wrong. Treat `tasks.yaml` as a living document — every quarter, prune tasks that no longer reflect your team's actual work and add the ones that do. The benchmark is only useful if it's tied to the jobs you're paying the tool to do.
