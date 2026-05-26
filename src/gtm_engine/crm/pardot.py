"""Pardot (Salesforce Marketing Cloud Account Engagement) v5 REST client.

Pardot v5 uses Salesforce-managed OAuth — pass through a Salesforce session
or a refresh token. Endpoints we cover:
  - Prospect upsert by email
  - List membership add/remove
  - Visitor activity (engagement signal feed)

The v5 API is in stable rollout. Where v5 lacks parity with v4 we fall
through to the v4 XML endpoint — kept isolated so it dies cleanly when
Salesforce sunsets v4.
"""

from __future__ import annotations

from typing import Any

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from gtm_engine.config import get_settings


class PardotClient:
    def __init__(self, access_token: str, business_unit_id: str | None = None):
        s = get_settings()
        self._bu = business_unit_id or s.__dict__.get("pardot_business_unit_id")
        if not self._bu:
            raise RuntimeError(
                "Set PARDOT_BUSINESS_UNIT_ID in .env (find it under Setup → "
                "Pardot Account Setup → Business Unit ID)."
            )
        self._http = httpx.Client(
            base_url="https://pi.pardot.com",
            headers={
                "Authorization": f"Bearer {access_token}",
                "Pardot-Business-Unit-Id": self._bu,
            },
            timeout=httpx.Timeout(30.0, connect=10.0),
        )

    @retry(wait=wait_exponential(multiplier=1, min=2, max=15), stop=stop_after_attempt(3))
    def upsert_prospect(self, email: str, fields: dict[str, Any]) -> dict[str, Any]:
        r = self._http.post(
            "/api/v5/objects/prospects",
            json={"email": email, **fields},
        )
        r.raise_for_status()
        return r.json()

    def add_to_list(self, prospect_id: str, list_id: str) -> dict:
        r = self._http.post(
            "/api/v5/objects/list-memberships",
            json={"listId": list_id, "prospectId": prospect_id},
        )
        r.raise_for_status()
        return r.json()

    def recent_visitors(self, since_iso: str, limit: int = 200) -> list[dict]:
        r = self._http.get(
            "/api/v5/objects/visitor-activities",
            params={"fields": "id,type,details,createdAt,prospectId",
                    "createdAt": f">={since_iso}",
                    "limit": limit},
        )
        r.raise_for_status()
        return r.json().get("values", [])
