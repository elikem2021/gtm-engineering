"""Marketo REST client — only the endpoints a GTM engineer actually touches.

Marketo's REST API is a maze; this wrapper covers the four jobs that recur:
  1. OAuth token refresh
  2. Leads: upsert by email + bulk import
  3. Programs: add members to a program (event registration sync)
  4. Activity / metrics: pull recent open/click data for closed-loop ABM

We don't wrap the full surface. When a one-off endpoint is needed, the raw
client is exposed via .request().
"""

from __future__ import annotations

import time
from typing import Any

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from gtm_engine.config import get_settings


class MarketoClient:
    def __init__(self):
        s = get_settings()
        s.require("marketo_client_id", "marketo_client_secret", "marketo_munchkin_id")
        self._munchkin = s.marketo_munchkin_id
        self._base = f"https://{self._munchkin}.mktorest.com"
        self._client_id = s.marketo_client_id
        self._client_secret = s.marketo_client_secret
        self._http = httpx.Client(timeout=httpx.Timeout(30.0, connect=10.0))
        self._token: str | None = None
        self._token_expires_at: float = 0.0

    def _ensure_token(self) -> str:
        if self._token and time.time() < self._token_expires_at - 30:
            return self._token
        r = self._http.get(
            f"{self._base}/identity/oauth/token",
            params={
                "grant_type": "client_credentials",
                "client_id": self._client_id,
                "client_secret": self._client_secret,
            },
        )
        r.raise_for_status()
        data = r.json()
        self._token = data["access_token"]
        self._token_expires_at = time.time() + int(data.get("expires_in", 3600))
        return self._token

    @retry(wait=wait_exponential(multiplier=1, min=2, max=15), stop=stop_after_attempt(3))
    def request(self, method: str, path: str, **kwargs) -> dict[str, Any]:
        token = self._ensure_token()
        headers = kwargs.pop("headers", {})
        headers["Authorization"] = f"Bearer {token}"
        r = self._http.request(method, f"{self._base}{path}", headers=headers, **kwargs)
        r.raise_for_status()
        return r.json()

    # --- Leads ---
    def upsert_leads(self, leads: list[dict[str, Any]]) -> dict[str, Any]:
        """Upsert by email. Caps at 300 per call per Marketo's limits."""
        chunks = [leads[i : i + 300] for i in range(0, len(leads), 300)]
        all_results = []
        for chunk in chunks:
            res = self.request(
                "POST",
                "/rest/v1/leads.json",
                json={"action": "createOrUpdate", "lookupField": "email", "input": chunk},
            )
            all_results.extend(res.get("result", []))
        return {"result": all_results, "total": len(all_results)}

    # --- Programs ---
    def add_to_program(self, program_id: int, leads: list[dict[str, Any]], status: str = "Registered") -> dict:
        return self.request(
            "POST",
            f"/rest/v1/leads/programs/{program_id}/status.json",
            json={"status": status, "input": leads},
        )

    # --- Activity / metrics ---
    def get_paging_token(self, since_iso: str) -> str:
        res = self.request(
            "GET", "/rest/v1/activities/pagingtoken.json", params={"sinceDatetime": since_iso}
        )
        return res["nextPageToken"]

    def recent_activities(self, since_iso: str, activity_type_ids: list[int]) -> list[dict]:
        """Activity type ids: 6 = Send Email, 10 = Open Email, 11 = Click Email,
        46 = Visit Webpage. Pull recent engagement for closed-loop ABM
        attribution.
        """
        token = self.get_paging_token(since_iso)
        all_acts: list[dict] = []
        while True:
            res = self.request(
                "GET",
                "/rest/v1/activities.json",
                params={"nextPageToken": token, "activityTypeIds": ",".join(map(str, activity_type_ids))},
            )
            all_acts.extend(res.get("result", []))
            if not res.get("moreResult"):
                break
            token = res["nextPageToken"]
        return all_acts
