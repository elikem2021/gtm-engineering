"""Interactive lead magnet web app — three tools behind one FastAPI.

License Risk Quiz, SBOM Readiness Scorer, and OSS Compliance Cost Calculator.
Every submission writes back to HubSpot with the score and grade.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from gtm_engine.crm.hubspot import HubSpotClient
from gtm_engine.lead_magnets.interactive import (
    LicenseRiskQuiz,
    QuizAnswer,
    SBOMReadinessScorer,
)

app = FastAPI(title="GTM Engineering — Lead Magnets")
STATIC = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.get("/", response_class=HTMLResponse)
async def landing() -> str:
    return (STATIC / "index.html").read_text()


@app.post("/api/license-risk-quiz")
async def license_risk_quiz(req: Request) -> JSONResponse:
    payload: dict[str, Any] = await req.json()
    lead = payload.get("lead", {})
    answers = [QuizAnswer(q, v) for q, v in payload.get("answers", {}).items()]
    result = LicenseRiskQuiz().score(answers, lead=lead)

    _write_back_hubspot(lead, {
        "license_risk_score": str(result.score),
        "license_risk_grade": result.grade,
        "lifecyclestage": "marketingqualifiedlead" if result.grade in ("A", "B") else "lead",
    })
    return JSONResponse({"score": result.score, "grade": result.grade,
                         "action_plan": result.action_plan})


@app.post("/api/sbom-readiness")
async def sbom_readiness(req: Request) -> JSONResponse:
    payload = await req.json()
    capabilities = payload.get("capabilities", {})
    lead = payload.get("lead", {})
    result = SBOMReadinessScorer().assess(capabilities)
    _write_back_hubspot(lead, {
        "sbom_readiness_pct": str(result["score_percent"]),
        "sbom_readiness_verdict": result["verdict"],
    })
    return JSONResponse(result)


@app.post("/api/cost-calculator")
async def cost_calculator(req: Request) -> JSONResponse:
    """Estimate the annual cost of not having an OSS compliance platform.

    Three line items: M&A audit drag, incident-response time-to-SBOM, and
    license attribution overhead. Numbers are conservative — calibrate to the
    industry segment when deploying.
    """
    payload = await req.json()
    devs = int(payload.get("dev_headcount", 0))
    repos = int(payload.get("repo_count", 0))
    regulated = bool(payload.get("regulated_industry", False))
    lead = payload.get("lead", {})

    # Heuristics (annualized):
    # - M&A audit drag: $40K per audit, expected 0.25 audits/year unless regulated (then 0.6)
    m_a = 40000 * (0.6 if regulated else 0.25)
    # - Incident response: 1.2 incidents/year * (4 hours of 4 engineers @ $200/hr saved per incident with SBOM)
    incident = 1.2 * (4 * 4 * 200) * (1 + (repos / 200))
    # - License attribution: 1 hour per repo per quarter at $150/hr blended
    attribution = repos * 4 * 1 * 150
    # - Tools paid today (rough mid-market list): $40K-$120K depending on size
    tooling_baseline = max(40_000, min(120_000, devs * 80))

    total = round(m_a + incident + attribution)

    breakdown = {
        "m_and_a_audit_drag": round(m_a),
        "incident_response_overhead": round(incident),
        "license_attribution_labor": round(attribution),
        "current_tooling_baseline": tooling_baseline,
        "estimated_unrecouped_annual_cost": total,
    }

    _write_back_hubspot(lead, {
        "compliance_cost_estimate": str(total),
        "dev_headcount": str(devs),
        "repo_count": str(repos),
    })
    return JSONResponse(breakdown)


def _write_back_hubspot(lead: dict, fields: dict) -> None:
    email = lead.get("email")
    if not email:
        return
    try:
        client = HubSpotClient()
        client.upsert_contact(email, {
            "firstname": lead.get("first_name", ""),
            "lastname": lead.get("last_name", ""),
            "company": lead.get("company", ""),
            **fields,
        })
    except Exception as e:
        # Lead magnet should never fail because HubSpot is having a moment.
        print(f"(hubspot write skipped: {e})")
