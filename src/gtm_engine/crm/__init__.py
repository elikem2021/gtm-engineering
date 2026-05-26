"""CRM clients. HubSpot for marketing/lifecycle, Salesforce for revenue truth."""

from gtm_engine.crm.hubspot import HubSpotClient
from gtm_engine.crm.salesforce import SalesforceClient

__all__ = ["HubSpotClient", "SalesforceClient"]
