"""Account-based marketing intelligence and personalization.

Given a target account list, this module:
  1. Pulls public signals (job postings, recent funding, tech stack, OSS usage)
  2. Builds a per-account dossier
  3. Generates a personalized first-touch + LinkedIn message + ad copy

The personalization angle is deliberately narrow for an OSS compliance buyer:
we lean into hiring signals (AppSec, DevSecOps, OSPO roles) and public OSS
footprint (GitHub orgs, dependency exposure, SBOM mentions in 10-Ks).
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field

import httpx

from fossa_gtm.llm import generate


@dataclass
class TargetAccount:
    company: str
    domain: str
    industry: str = ""
    employees: int | None = None
    github_org: str | None = None
    notes: str = ""
    signals: dict = field(default_factory=dict)


class AccountIntel:
    """Aggregate public signals about a target account and turn them into
    a personalized ABM packet (1:1 email, ad headline, LinkedIn DM).
    """

    def __init__(self, ua: str = "fossa-gtm-engineering/0.4 (research)"):
        self._http = httpx.Client(headers={"User-Agent": ua}, timeout=20.0)

    # --- Signal collection ---
    def github_signals(self, org: str) -> dict:
        """Public GitHub org snapshot. Repo count, language mix, license mix.

        This is the highest-signal source for an OSS compliance buyer because
        it tells us how much exposure they actually have.
        """
        try:
            r = self._http.get(f"https://api.github.com/orgs/{org}")
            if r.status_code != 200:
                return {"available": False}
            org_data = r.json()
            repos = self._http.get(
                f"https://api.github.com/orgs/{org}/repos",
                params={"per_page": 100, "type": "public"},
            ).json()
            languages: dict[str, int] = {}
            licenses: dict[str, int] = {}
            for repo in repos:
                lang = repo.get("language")
                if lang:
                    languages[lang] = languages.get(lang, 0) + 1
                lic = (repo.get("license") or {}).get("spdx_id") or "NOASSERTION"
                licenses[lic] = licenses.get(lic, 0) + 1
            return {
                "available": True,
                "public_repos": org_data.get("public_repos"),
                "followers": org_data.get("followers"),
                "languages": dict(sorted(languages.items(), key=lambda x: -x[1])[:5]),
                "licenses": licenses,
                "blog": org_data.get("blog"),
            }
        except httpx.HTTPError as e:
            return {"available": False, "error": str(e)}

    def hiring_signals(self, account: TargetAccount) -> dict:
        """Light-touch hiring proxy. In production this would hit Greenhouse,
        Lever, Ashby, LinkedIn. Here we expose a stub the user can wire to
        Apollo or a careers-page scraper.
        """
        return {
            "hint": "Wire to Apollo job-postings endpoint or a Greenhouse scraper.",
            "watch_titles": [
                "AppSec Engineer", "Open Source Program Manager", "DevSecOps",
                "Supply Chain Security", "Software Composition Analyst",
            ],
        }

    # --- Personalization ---
    def build_dossier(self, account: TargetAccount) -> dict:
        if account.github_org:
            account.signals["github"] = self.github_signals(account.github_org)
        account.signals["hiring"] = self.hiring_signals(account)
        return asdict(account)

    def generate_outreach_packet(self, account: TargetAccount) -> dict:
        dossier = self.build_dossier(account)
        system = (
            "You are a GTM engineer at an open source compliance and SBOM platform. "
            "Given a target-account dossier, produce a JSON object with these keys: "
            "email_subject (under 50 chars), email_body (under 110 words, plain "
            "text, no fluff openers), linkedin_dm (under 280 chars), "
            "display_ad_headline (under 35 chars), display_ad_body (under 80 chars), "
            "talking_points (array of 3 strings). "
            "Reference one concrete signal from the dossier. Do not fabricate facts."
        )
        user = "Dossier:\n" + json.dumps(dossier, indent=2)
        return generate(system, user, as_json=True, temperature=0.6, max_tokens=900)
