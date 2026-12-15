"""Disk cache for LLM calls. Same prompt -> same file -> zero API calls on repeat."""
import hashlib
import json
from pathlib import Path

CACHE_DIR = Path(__file__).resolve().parent.parent / "cache"


def _key(prompt: str) -> str:
    """Turn a prompt into a short, filesystem-safe fingerprint."""
    return hashlib.sha256(prompt.encode("utf-8")).hexdigest()[:16]


def cache_get(prompt: str):
    """Return the cached response for this prompt, or None if not cached."""
    path = CACHE_DIR / f"{_key(prompt)}.json"
    if not path.exists():
        return None
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def cache_set(prompt: str, response: dict) -> None:
    """Save a response for this prompt to disk."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    path = CACHE_DIR / f"{_key(prompt)}.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(response, f)
