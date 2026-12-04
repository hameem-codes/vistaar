"""Provider-independent AI interface with strict free-tier enforcement."""

from __future__ import annotations

import json
import os
from typing import Any, Protocol
import urllib.error
import urllib.request

APPROVED_FREE_MODELS: dict[str, set[str]] = {
    "gemini": {"gemini-2.0-flash", "gemini-1.5-flash"},
    "groq": {"llama-3.3-70b-versatile"},
    "openrouter": {"meta-llama/llama-3.3-70b-instruct:free"},
}


class AIProviderError(RuntimeError):
    """Structured error for AI provider failures (timeout, rate limit, auth, invalid JSON)."""

    def __init__(self, message: str, *, status_code: int = 502) -> None:
        super().__init__(message)
        self.status_code = status_code


class AIProvider(Protocol):
    provider_name: str
    model_name: str

    def generate_structured(self, prompt: str, *, timeout_s: float = 20.0) -> dict[str, Any]:
        ...


class GeminiFreeProvider:
    """Google Gemini free-tier REST provider (no paid fallback)."""

    provider_name = "gemini"

    def __init__(self, api_key: str, model_name: str = "gemini-2.0-flash") -> None:
        if model_name not in APPROVED_FREE_MODELS["gemini"]:
            raise AIProviderError(f"Model '{model_name}' is not in approved free-tier models.", status_code=403)
        self._api_key = api_key
        self.model_name = model_name

    def generate_structured(self, prompt: str, *, timeout_s: float = 20.0) -> dict[str, Any]:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model_name}:generateContent?key={self._api_key}"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json"},
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                body = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            if exc.code in (401, 403):
                raise AIProviderError("AI provider authentication failed.", status_code=401)
            if exc.code == 429:
                raise AIProviderError("AI provider rate limit exceeded.", status_code=429)
            raise AIProviderError(f"AI provider HTTP error ({exc.code}).", status_code=502)
        except TimeoutError:
            raise AIProviderError("AI provider request timed out.", status_code=504)
        except Exception:
            raise AIProviderError("AI provider request failed.", status_code=502)

        try:
            text = body["candidates"][0]["content"]["parts"][0]["text"]
            parsed = json.loads(text)
            if not isinstance(parsed, dict):
                raise ValueError("Expected JSON object")
            return parsed
        except Exception:
            raise AIProviderError("AI provider returned invalid structured JSON.", status_code=502)


def get_configured_provider() -> AIProvider | None:
    """Return an approved free-tier provider from env vars, or None if disabled/unconfigured."""
    provider = os.getenv("VISTAAR_AI_PROVIDER", "").strip().lower()
    api_key = os.getenv("VISTAAR_AI_API_KEY", "").strip()
    model = os.getenv("VISTAAR_AI_MODEL", "").strip()
    if not provider or not api_key:
        return None
    if provider == "gemini":
        chosen = model or "gemini-2.0-flash"
        if chosen not in APPROVED_FREE_MODELS["gemini"]:
            return None
        return GeminiFreeProvider(api_key=api_key, model_name=chosen)
    return None
