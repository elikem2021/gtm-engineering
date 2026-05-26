# n8n workflows

Importable n8n workflow exports for the automations in this repo. Each JSON file is a complete workflow — open n8n, hit **Import from File**, and the nodes appear ready to connect to your credentials.

| Workflow | What it does | Calls automation |
|---|---|---|
| [post-event-lead-routing.json](post-event-lead-routing.json) | Watches a Google Drive folder for new event-attendee CSVs, runs the post-event script, posts SDR digest to Slack | `02-event-automation/post_event.py` |
| [abm-trigger-orchestration.json](abm-trigger-orchestration.json) | On a weekly cron, refreshes ABM packets for any account whose GitHub org committed in a new language | `04-abm-orchestrator/orchestrator.py` |
| [closed-lost-monitor.json](closed-lost-monitor.json) | Receives LinkedIn change webhooks, enriches via Apollo, pipes into the re-engagement drafter, notifies AE in Slack | `09-closed-lost-revival/monitor.py` |
| [champion-job-change.json](champion-job-change.json) | Narrower variant — just the champion-job-change trigger, with auto-create Salesforce task | `09-closed-lost-revival/monitor.py` |
| [weekly-forecast-digest.json](weekly-forecast-digest.json) | Sunday-night cron: run the weekly tracker → renewal risk → Slack digest in sequence | `05-forecasting-suite/*` |

## How they're meant to run

These workflows assume:
- Self-hosted n8n (Docker, on a VPS — works the same on n8n Cloud)
- The `gtm-engineering` repo cloned somewhere accessible to the n8n executor (via the **Execute Command** node) — or call the scripts over an HTTP wrapper if your n8n is on a different host
- Credentials configured in n8n for HubSpot, Slack, Apollo, and whichever LLM provider you're routing through

## Why mix Python + n8n

n8n is great at **glue** — receive webhook, transform JSON, fan-out to channels, schedule on cron. It's bad at **the work itself** — multi-step LLM orchestration, ML inference, anything stateful. The pattern in this repo: n8n is the wiring; Python does the work. Each n8n workflow ends in an Execute Command or HTTP Request that hands off to a Python entry point, then takes the JSON back for fan-out.
