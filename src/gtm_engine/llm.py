"""Provider-agnostic LLM client.

Wraps OpenAI, Perplexity (for web-grounded research), and Gemini behind a
single interface. Adding a provider is a 20-line change — drop in a new
backend class and register it. This keeps each automation module unaware of
which model is actually serving the request, so we can A/B providers without
touching the GTM logic.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Protocol

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from gtm_engine.config import get_settings


@dataclass
class Message:
    role: str  # "system" | "user" | "assistant"
    content: str


class LLMBackend(Protocol):
    def complete(self, messages: list[Message], *, model: str, temperature: float, max_tokens: int) -> str: ...


class OpenAIBackend:
    """OpenAI Chat Completions. Default workhorse for templated generation."""

    base_url = "https://api.openai.com/v1"

    def __init__(self, api_key: str):
        self._client = httpx.Client(
            base_url=self.base_url,
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=httpx.Timeout(60.0, connect=10.0),
        )

    @retry(wait=wait_exponential(multiplier=1, min=2, max=20), stop=stop_after_attempt(4))
    def complete(self, messages, *, model, temperature, max_tokens):
        resp = self._client.post(
            "/chat/completions",
            json={
                "model": model,
                "messages": [{"role": m.role, "content": m.content} for m in messages],
                "temperature": temperature,
                "max_tokens": max_tokens,
            },
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]


class PerplexityBackend:
    """Perplexity for web-grounded research. Returns sourced answers, useful
    for competitive briefs and account intel where we need fresh public data.
    """

    base_url = "https://api.perplexity.ai"

    def __init__(self, api_key: str):
        self._client = httpx.Client(
            base_url=self.base_url,
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=httpx.Timeout(60.0, connect=10.0),
        )

    @retry(wait=wait_exponential(multiplier=1, min=2, max=20), stop=stop_after_attempt(4))
    def complete(self, messages, *, model, temperature, max_tokens):
        resp = self._client.post(
            "/chat/completions",
            json={
                "model": model,
                "messages": [{"role": m.role, "content": m.content} for m in messages],
                "temperature": temperature,
                "max_tokens": max_tokens,
            },
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]


class GeminiBackend:
    """Google Gemini for long-context summarization (QBR decks, knowledge ingestion)."""

    base_url = "https://generativelanguage.googleapis.com/v1beta"

    def __init__(self, api_key: str):
        self._api_key = api_key
        self._client = httpx.Client(timeout=httpx.Timeout(60.0, connect=10.0))

    @retry(wait=wait_exponential(multiplier=1, min=2, max=20), stop=stop_after_attempt(4))
    def complete(self, messages, *, model, temperature, max_tokens):
        # Gemini flattens system+user into a single "contents" array.
        flat = "\n\n".join(f"[{m.role.upper()}]\n{m.content}" for m in messages)
        url = f"{self.base_url}/models/{model}:generateContent?key={self._api_key}"
        resp = self._client.post(
            url,
            json={
                "contents": [{"parts": [{"text": flat}]}],
                "generationConfig": {"temperature": temperature, "maxOutputTokens": max_tokens},
            },
        )
        resp.raise_for_status()
        return resp.json()["candidates"][0]["content"]["parts"][0]["text"]


def get_llm(provider: str | None = None) -> LLMBackend:
    s = get_settings()
    name = (provider or s.default_provider).lower()
    if name == "openai":
        s.require("openai_api_key")
        return OpenAIBackend(s.openai_api_key)  # type: ignore[arg-type]
    if name == "perplexity":
        s.require("perplexity_api_key")
        return PerplexityBackend(s.perplexity_api_key)  # type: ignore[arg-type]
    if name == "gemini":
        s.require("gemini_api_key")
        return GeminiBackend(s.gemini_api_key)  # type: ignore[arg-type]
    raise ValueError(f"Unknown provider: {provider}. Use openai|perplexity|gemini.")


def generate(
    system: str,
    user: str,
    *,
    provider: str | None = None,
    model: str | None = None,
    temperature: float = 0.4,
    max_tokens: int = 1500,
    as_json: bool = False,
) -> Any:
    """Single-shot generation helper. Most modules call this — they don't talk
    to backends directly.
    """
    backend = get_llm(provider)
    s = get_settings()
    out = backend.complete(
        [Message("system", system), Message("user", user)],
        model=model or s.default_model,
        temperature=temperature,
        max_tokens=max_tokens,
    )
    if as_json:
        # Models occasionally wrap JSON in code fences. Strip them.
        cleaned = out.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        return json.loads(cleaned)
    return out
