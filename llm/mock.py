"""Offline mock LLM: returns fixture data. No network, no API key, no cost."""
import json
from pathlib import Path

_FIXTURE = Path(__file__).resolve().parent.parent / "fixtures" / "mock_verdict.json"


def mock_complete(prompt: str) -> dict:
    """Pretend to be an LLM. Ignores the prompt and returns our fixture."""
    with open(_FIXTURE, "r", encoding="utf-8") as f:
        return json.load(f)
