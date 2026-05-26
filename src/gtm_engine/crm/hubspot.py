"""HubSpot v3 REST client — only the endpoints we actually need.

I avoided the official SDK because it pins old dependencies and bundles
features we never touch. A 90-line httpx wrapper is easier to audit, ship,
and pin in a CycloneDX SBOM.
"""

from __future__ import annotations

from typing import Any

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from gtm_engine.config import get_settings


class HubSpotClient:
    base_url = "https://api.hubapi.com"

    def __init__(self, token: str | None = None):
        s = get_settings()
        s.require("hubspot_token")
        self._token = token or s.hubspot_token
        self._http = httpx.Client(
            base_url=self.base_url,
            headers={"Authorization": f"Bearer {self._token}"},
            timeout=httpx.Timeout(30.0, connect=10.0),
        )

    # --- Contacts ---
    @retry(wait=wait_exponential(multiplier=1, min=2, max=15), stop=stop_after_attempt(3))
    def upsert_contact(self, email: str, properties: dict[str, Any]) -> dict[str, Any]:
        """Idempotent upsert by email. HubSpot doesn't expose true upsert on
        contacts so we search first, then either patch or create.
        """
        existing = self._http.post(
            "/crm/v3/objects/contacts/search",
            json={
                "filterGroups": [
                    {"filters": [{"propertyName": "email", "operator": "EQ", "value": email}]}
                ],
                "limit": 1,
            },
        ).json()

        results = existing.get("results", [])
        properties = {**properties, "email": email}
        if results:
            cid = results[0]["id"]
            r = self._http.patch(f"/crm/v3/objects/contacts/{cid}", json={"properties": properties})
            r.raise_for_status()
            return r.json()

        r = self._http.post("/crm/v3/objects/contacts", json={"properties": properties})
        r.raise_for_status()
        return r.json()

    # --- Companies ---
    def upsert_company(self, domain: str, properties: dict[str, Any]) -> dict[str, Any]:
        existing = self._http.post(
            "/crm/v3/objects/companies/search",
            json={
                "filterGroups": [
                    {"filters": [{"propertyName": "domain", "operator": "EQ", "value": domain}]}
                ],
                "limit": 1,
            },
        ).json()
        results = existing.get("results", [])
        properties = {**properties, "domain": domain}
        if results:
            cid = results[0]["id"]
            r = self._http.patch(f"/crm/v3/objects/companies/{cid}", json={"properties": properties})
            r.raise_for_status()
            return r.json()
        r = self._http.post("/crm/v3/objects/companies", json={"properties": properties})
        r.raise_for_status()
        return r.json()

    # --- Associations ---
    def associate(self, from_obj: str, from_id: str, to_obj: str, to_id: str, assoc_type: int) -> None:
        r = self._http.put(
            f"/crm/v4/objects/{from_obj}/{from_id}/associations/default/{to_obj}/{to_id}",
        )
        r.raise_for_status()

    # --- Closed-lost deals ---
    def closed_lost_deals(self, since_iso: str | None = None) -> list[dict[str, Any]]:
        """Return Closed Lost deals, optionally filtered to recent closures."""
        filters: list[dict[str, Any]] = [
            {"propertyName": "dealstage", "operator": "EQ", "value": "closedlost"}
        ]
        if since_iso:
            filters.append({"propertyName": "closedate", "operator": "GTE", "value": since_iso})
        r = self._http.post(
            "/crm/v3/objects/deals/search",
            json={
                "filterGroups": [{"filters": filters}],
                "properties": ["dealname", "amount", "closedate", "closed_lost_reason", "hs_associated_companies"],
                "limit": 100,
            },
        )
        r.raise_for_status()
        return r.json().get("results", [])
