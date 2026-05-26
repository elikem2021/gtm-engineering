"""Salesforce client. Optional dependency (simple-salesforce).

Used by forecasting and QBR modules where Salesforce is the system of record.
Kept behind a lazy import so the rest of the toolkit works without SF
credentials installed.
"""

from __future__ import annotations

from typing import Any

from gtm_engine.config import get_settings


class SalesforceClient:
    def __init__(self):
        s = get_settings()
        s.require("salesforce_username", "salesforce_password", "salesforce_token")
        try:
            from simple_salesforce import Salesforce
        except ImportError as e:
            raise RuntimeError(
                "Install salesforce extras: pip install 'gtm-engine[salesforce]'"
            ) from e

        self._sf = Salesforce(
            username=s.salesforce_username,
            password=s.salesforce_password,
            security_token=s.salesforce_token,
            domain=s.salesforce_domain,
        )

    def query(self, soql: str) -> list[dict[str, Any]]:
        """Execute a SOQL query, return records stripped of metadata."""
        result = self._sf.query_all(soql)
        return [{k: v for k, v in r.items() if k != "attributes"} for r in result["records"]]

    def open_pipeline(self, fiscal_quarter: str | None = None) -> list[dict[str, Any]]:
        """Return open opportunities, optionally scoped to a fiscal quarter."""
        where = "IsClosed = false"
        if fiscal_quarter:
            where += f" AND FiscalQuarter = '{fiscal_quarter}'"
        soql = (
            "SELECT Id, Name, Amount, StageName, Probability, CloseDate, "
            "Account.Name, Account.Industry, OwnerId, ForecastCategory "
            f"FROM Opportunity WHERE {where} ORDER BY CloseDate ASC"
        )
        return self.query(soql)

    def closed_won_by_segment(self, fiscal_year: str) -> list[dict[str, Any]]:
        soql = (
            "SELECT Account.Industry, COUNT(Id) deals, SUM(Amount) revenue "
            "FROM Opportunity "
            "WHERE IsClosed = true AND IsWon = true "
            f"AND FiscalYear = {fiscal_year} "
            "GROUP BY Account.Industry"
        )
        return self.query(soql)

    def account_360(self, account_id: str) -> dict[str, Any]:
        """One-shot 360 view of an account for QBRs and re-engagement."""
        account = self.query(
            f"SELECT Id, Name, Industry, AnnualRevenue, NumberOfEmployees, Website "
            f"FROM Account WHERE Id = '{account_id}'"
        )
        opps = self.query(
            f"SELECT Id, Name, Amount, StageName, CloseDate, IsClosed, IsWon "
            f"FROM Opportunity WHERE AccountId = '{account_id}' ORDER BY CloseDate DESC LIMIT 50"
        )
        contacts = self.query(
            f"SELECT Id, Name, Title, Email FROM Contact WHERE AccountId = '{account_id}' LIMIT 50"
        )
        return {"account": account[0] if account else {}, "opportunities": opps, "contacts": contacts}
