# 03 — Knowledge Discovery

> JD bullet: *Enable intuitive knowledge discovery with intelligent, searchable internal systems for Sales and Customer Success teams*

Two interfaces over the same TF-IDF + LLM knowledge base: a FastAPI HTTP server and a Slack slash-command handler. Drop a folder of markdown (battlecards, RFP responses, playbooks, call transcripts) and the team can search it from the tools they already live in.

## HTTP server

```bash
python automations/03-knowledge-discovery/server.py \
    --kb docs/sales-playbook \
    --port 8080
```

`GET /ask?q=...` returns JSON `{ answer, sources }`. Drop the URL into a Notion embed or a Chrome extension — every rep gets a "field-questions copilot" with no SaaS subscription.

## Slack slash command

```bash
python automations/03-knowledge-discovery/slack_bot.py \
    --kb docs/sales-playbook
```

Configures `/ask <question>` in Slack. Reps post questions in the channel they live in already; the bot replies in-thread with the answer and source links. Set the slash command URL to the Bolt app's public endpoint.

## What this replaces

The "Slack-search-the-rfp-doc" workflow that fails on every rep's first day. The Drive-folder-with-300-PDFs that nobody opens. The Confluence space updated last in 2024. Sales enablement is a retrieval problem — solve it like one.

## Ingest sources

The KB ingests markdown by default. Wire any of these as upstream feeds:

| Source | How |
|---|---|
| Google Drive | Export folder as markdown via `rclone`, point `--kb` at it |
| Notion | Use the Notion export → markdown, sync on a cron |
| Gong / Chorus | Pull call transcripts via API → write to `kb/calls/` |
| Salesforce notes | SOQL pull → flatten to markdown by Account |
| HubSpot KB articles | REST API → markdown writer |

The point is the same in all five cases: get the raw text into one folder, let TF-IDF + an LLM do the rest.
