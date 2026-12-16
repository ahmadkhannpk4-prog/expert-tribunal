"""LLM client: cache -> provider fallback chain -> mock (mock is never cached).

Loads .env (if present) into os.environ so API keys never live in code.
Order when complete(prompt) is called:
  1. Check disk cache. Hit -> return cached response (zero API calls).
  2. Try each provider with an API key set: Groq -> Gemini -> OpenRouter.
     Timeout is 12 seconds per provider. 429 rate limits get up to 3 attempts
     with backoff (honoring Retry-After if the server sends one).
  3. If nothing succeeded, fall back to the offline mock WITHOUT caching it,
     so mock fixtures can never poison the real cache.
"""
import os
import json
import time
from pathlib import Path
import httpx

from .cache import cache_get, cache_set
from .mock import mock_complete

TIMEOUT_SECONDS = 12
MAX_ATTEMPTS = 3
BACKOFF_SECONDS = 10


def _load_dotenv() -> None:
    """Read .env from the project root into os.environ (never overwrites existing vars)."""
    env_path = Path(__file__).resolve().parent.parent / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip())


_load_dotenv()


def _post_with_retry(url: str, **kwargs) -> httpx.Response:
    """POST with retry on 429. Honors Retry-After header when present."""
    for attempt in range(1, MAX_ATTEMPTS + 1):
        resp = httpx.post(url, timeout=TIMEOUT_SECONDS, **kwargs)
        if resp.status_code == 429 and attempt < MAX_ATTEMPTS:
            retry_after = resp.headers.get("retry-after")
            wait = float(retry_after) if retry_after else BACKOFF_SECONDS * attempt
            print(f"[llm.client] 429 rate limited, waiting {wait:.0f}s (attempt {attempt}/{MAX_ATTEMPTS})")
            time.sleep(wait)
            continue
        resp.raise_for_status()
        return resp
    return resp  # unreachable; raise_for_status() above always fires first


def _call_groq(prompt: str) -> dict:
    key = os.environ["GROQ_API_KEY"]
    resp = _post_with_retry(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": f"Bearer {key}"},
        json={
            "model": "openai/gpt-oss-20b",
            "messages": [{"role": "user", "content": prompt}],
            "response_format": {"type": "json_object"},
        },
    )
    return json.loads(resp.json()["choices"][0]["message"]["content"])


def _call_gemini(prompt: str) -> dict:
    key = os.environ["GEMINI_API_KEY"]
    resp = _post_with_retry(
        "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.1-flash-lite:generateContent",
        params={"key": key},
        json={
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json"},
        },
    )
    return json.loads(resp.json()["candidates"][0]["content"]["parts"][0]["text"])


def _call_openrouter(prompt: str) -> dict:
    key = os.environ["OPENROUTER_API_KEY"]
    resp = _post_with_retry(
        "https://openrouter.ai/api/v1/chat/completions",
        headers={"Authorization": f"Bearer {key}"},
        json={
            "model": "meta-llama/llama-3.1-8b-instruct:free",
            "messages": [{"role": "user", "content": prompt}],
        },
    )
    return json.loads(resp.json()["choices"][0]["message"]["content"])


_PROVIDERS = [
    ("groq", "GROQ_API_KEY", _call_groq),
    ("gemini", "GEMINI_API_KEY", _call_gemini),
    ("openrouter", "OPENROUTER_API_KEY", _call_openrouter),
]


def complete(prompt: str) -> dict:
    """Return a JSON dict from an LLM. Cache -> providers -> mock (mock NOT cached)."""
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
        print("[llm.client] No API keys set — using mock (offline dev mode, not cached)")
    else:
        print("[llm.client] All configured providers failed — using mock (not cached)")

    return mock_complete(prompt)
