"""Thin wrapper around the Anthropic Messages API.

Centralizes the client so matching + tailoring share one code path. Returns
plain text; callers that want JSON parse it themselves.
"""
from __future__ import annotations
import json

from anthropic import Anthropic

from ..config import get_settings

settings = get_settings()
_client: Anthropic | None = None


def _get_client() -> Anthropic:
    global _client
    if _client is None:
        if not settings.anthropic_api_key:
            raise RuntimeError("ANTHROPIC_API_KEY is not set")
        _client = Anthropic(api_key=settings.anthropic_api_key)
    return _client


def complete(system: str, user: str, max_tokens: int = 1500) -> str:
    msg = _get_client().messages.create(
        model=settings.anthropic_model,
        max_tokens=max_tokens,
        system=system,
        messages=[{"role": "user", "content": user}],
    )
    return "".join(block.text for block in msg.content if block.type == "text").strip()


def complete_json(system: str, user: str, max_tokens: int = 1000) -> dict:
    """Ask for JSON and parse it, tolerating stray code fences."""
    raw = complete(system + "\nReturn ONLY valid JSON, no prose, no code fences.",
                   user, max_tokens)
    raw = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    return json.loads(raw)
