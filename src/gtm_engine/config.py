"""Centralized configuration. Reads .env, exposes typed settings.

Every module pulls credentials from here so we never sprinkle os.getenv
calls across the codebase. Keeps secrets auditable and lets us swap
providers without touching business logic.
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel, Field

load_dotenv(override=False)


class Settings(BaseModel):
    # LLM
    openai_api_key: str | None = Field(default_factory=lambda: os.getenv("OPENAI_API_KEY"))
    perplexity_api_key: str | None = Field(default_factory=lambda: os.getenv("PERPLEXITY_API_KEY"))
    gemini_api_key: str | None = Field(default_factory=lambda: os.getenv("GEMINI_API_KEY"))
    default_provider: str = Field(default_factory=lambda: os.getenv("FOSSA_GTM_DEFAULT_PROVIDER", "openai"))
    default_model: str = Field(default_factory=lambda: os.getenv("FOSSA_GTM_DEFAULT_MODEL", "gpt-4o-mini"))

    # CRM
    hubspot_token: str | None = Field(default_factory=lambda: os.getenv("HUBSPOT_PRIVATE_APP_TOKEN"))
    salesforce_username: str | None = Field(default_factory=lambda: os.getenv("SALESFORCE_USERNAME"))
    salesforce_password: str | None = Field(default_factory=lambda: os.getenv("SALESFORCE_PASSWORD"))
    salesforce_token: str | None = Field(default_factory=lambda: os.getenv("SALESFORCE_SECURITY_TOKEN"))
    salesforce_domain: str = Field(default_factory=lambda: os.getenv("SALESFORCE_DOMAIN", "login"))

    # MAP
    marketo_client_id: str | None = Field(default_factory=lambda: os.getenv("MARKETO_CLIENT_ID"))
    marketo_client_secret: str | None = Field(default_factory=lambda: os.getenv("MARKETO_CLIENT_SECRET"))
    marketo_munchkin_id: str | None = Field(default_factory=lambda: os.getenv("MARKETO_MUNCHKIN_ID"))
    pardot_business_unit_id: str | None = Field(default_factory=lambda: os.getenv("PARDOT_BUSINESS_UNIT_ID"))

    # Events
    luma_api_key: str | None = Field(default_factory=lambda: os.getenv("LUMA_API_KEY"))
    hopin_api_key: str | None = Field(default_factory=lambda: os.getenv("HOPIN_API_KEY"))

    # Enrichment
    apollo_api_key: str | None = Field(default_factory=lambda: os.getenv("APOLLO_API_KEY"))
    clearbit_api_key: str | None = Field(default_factory=lambda: os.getenv("CLEARBIT_API_KEY"))

    # Notifications
    slack_webhook_url: str | None = Field(default_factory=lambda: os.getenv("SLACK_WEBHOOK_URL"))

    # Output
    output_dir: Path = Field(default_factory=lambda: Path(os.getenv("FOSSA_GTM_OUTPUT_DIR", "./outputs")).expanduser())

    def require(self, *keys: str) -> None:
        """Raise a clear error if required credentials are missing.

        Lets each script declare its dependencies up front instead of failing
        deep inside an API call with a cryptic 401.
        """
        missing = [k for k in keys if not getattr(self, k, None)]
        if missing:
            raise RuntimeError(
                f"Missing required settings: {', '.join(missing)}. "
                f"Copy .env.example to .env and fill them in."
            )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
