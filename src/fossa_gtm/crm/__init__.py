"""CRM clients. HubSpot for marketing/lifecycle, Salesforce for revenue truth."""

from fossa_gtm.crm.hubspot import HubSpotClient
from fossa_gtm.crm.salesforce import SalesforceClient

__all__ = ["HubSpotClient", "SalesforceClient"]
