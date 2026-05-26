# 06 — Interactive Lead Magnet (web app)

> JD bullet: *Develop educational lead magnets, calculators, interactive tools, and other content to engage targeted micro-segments*

A deployable FastAPI + plain-HTML app that ships **three** interactive tools behind one landing page:

1. **License Risk Quiz** — six questions, weighted scoring, LLM-written one-page action plan tied to the prospect's weak areas.
2. **SBOM Readiness Scorer** — scores reported tooling against EO 14028, EU CRA, and FDA premarket.
3. **OSS Compliance Cost Calculator** — given dev headcount + repo count + regulatory exposure, estimates the annual cost of *not* having a compliance platform (incident response, M&A audit drag, license attribution overhead).

Every completion drops a fully-qualified lead into HubSpot with the score, grade, and answer detail captured as custom contact properties. AEs walk into first calls already knowing the prospect's posture.

## Run locally

```bash
pip install -e ".[dev]"
pip install fastapi uvicorn
uvicorn automations.06-interactive-lead-magnet.app:app --reload --port 8000
```

Open <http://localhost:8000/> for the landing page.

## Deploy

The app is a single file. Drop on Fly, Railway, Render, or a $5 VPS:

```bash
docker build -t lead-magnet .
docker run -p 8000:8000 --env-file .env lead-magnet
```

## Why this and not Typeform

Typeform gets you the form. It doesn't get you (a) the LLM-written action plan that turns the form-fill into the magnet, (b) the HubSpot enrichment write that gives the AE context, or (c) the score-band routing logic that sends the top 10% to an SDR same-day and the bottom 90% to a nurture sequence. Owning the surface is worth one weekend of FastAPI.
