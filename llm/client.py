"""LLM client: cache -> provider fallback chain -> mock.

Order when complete(prompt) is called:
  1. Check disk cache. Hit -> return cached response (zero API calls).
  2. Try each provider with an API key set: Groq -> Gemini -> OpenRouter.
     Timeout is 12 seconds per provider. Failures are logged and we move on.
  3. If nothing succeeded, fall back to the offline mock (result also cached).
"""
import os
import json
import httpx

from .cache import cache_get, cache_set
from .mock import mock_complete

TIMEOUT_SECONDS = 12


def _call_groq(prompt: str) -> dict:
    key = os.environ["GROQ_API_KEY"]
    resp = httpx.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": f"Bearer {key}"},
        json={
            "model": "llama-3.1-8b-instant",
            "messages": [{"role": "user", "content": prompt}],
            "response_format": {"type": "json_object"},
        },
        timeout=TIMEOUT_SECONDS,
    )
    resp.raise_for_status()
    return json.loads(resp.json()["choices"][0]["message"]["content"])


def _call_gemini(prompt: str) -> dict:
    key = os.environ["GEMINI_API_KEY"]
    resp = httpx.post(
        "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent",
        params={"key": key},
        json={
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json"},
        },
        timeout=TIMEOUT_SECONDS,
    )
    resp.raise_for_status()
    return json.loads(resp.json()["candidates"][0]["content"]["parts"][0]["text"])


def _call_openrouter(prompt: str) -> dict:
    key = os.environ["OPENROUTER_API_KEY"]
    resp = httpx.post(
        "https://openrouter.ai/api/v1/chat/completions",
        headers={"Authorization": f"Bearer {key}"},
        json={
            "model": "meta-llama/llama-3.1-8b-instruct:free",
            "messages": [{"role": "user", "content": prompt}],
        },
        timeout=TIMEOUT_SECONDS,
    )
    resp.raise_for_status()
    return json.loads(resp.json()["choices"][0]["message"]["content"])


_PROVIDERS = [
    ("groq", "GROQ_API_KEY", _call_groq),
    ("gemini", "GEMINI_API_KEY", _call_gemini),
    ("openrouter", "OPENROUTER_API_KEY", _call_openrouter),
]


def complete(prompt: str) -> dict:
    """Return a JSON dict from an LLM. Cache -> providers -> mock (all cached)."""
    cached = cache_get(prompt)
    if cached is not None:
        return cached

    attempted = False
    for name, key_var, caller in _PROVIDERS:
        if not os.environ.get(key_var):
            continue
        attempted = True
        try:
            response = caller(prompt)
            cache_set(prompt, response)
            return response
        except Exception as e:
            print(f"[llm.client] {name} failed: {e}")

    if not attempted:
        print("[llm.client] No API keys set — using mock (offline dev mode)")
    else:
        print("[llm.client] All configured providers failed — using mock")

    result = mock_complete(prompt)
    cache_set(prompt, result)
    return result
