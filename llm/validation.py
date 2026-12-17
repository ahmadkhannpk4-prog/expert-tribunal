"""Schema validation + one-shot retry for structured LLM responses.

LLMs occasionally return JSON that is missing required keys or has
out-of-range values. We check the shape and, if it fails, retry once with an
explicit repair instruction. Retries are counted in telemetry.
"""
from .client import complete, TELEMETRY

VALID_VERDICTS = {"GO", "CONDITIONAL GO", "NO-GO"}

REPAIR_SUFFIX = (
    "\n\nYour previous reply was invalid. Reply with JSON only, containing "
    "exactly: verdict (one of GO, CONDITIONAL GO, NO-GO), summary (string), "
    "confidence (number between 0 and 1), conditions (list of strings)."
)


def validate_agent_response(data) -> tuple[bool, str]:
    """Return (is_valid, reason) for a panel-agent response dict."""
    if not isinstance(data, dict):
        return False, "not a JSON object"
    verdict = data.get("verdict")
    if verdict not in VALID_VERDICTS:
        return False, f"verdict must be one of {sorted(VALID_VERDICTS)}, got {verdict!r}"
    conf = data.get("confidence")
    if not isinstance(conf, (int, float)) or not (0 <= conf <= 1):
        return False, f"confidence must be a number 0..1, got {conf!r}"
    if not isinstance(data.get("summary"), str) or not data["summary"].strip():
        return False, "summary missing or empty"
    return True, "ok"


def complete_checked(prompt: str, validator=validate_agent_response) -> dict:
    """Call complete(), validate, and retry once with a repair suffix on failure."""
    data = complete(prompt)
    ok, reason = validator(data)
    if ok:
        return data

    TELEMETRY["validation_retries"] = TELEMETRY.get("validation_retries", 0) + 1
    print(f"[llm.validation] invalid response ({reason}) — retrying once")
    data2 = complete(prompt + REPAIR_SUFFIX)
    ok2, reason2 = validator(data2)
    if not ok2:
        print(f"[llm.validation] retry still invalid ({reason2}) — keeping it anyway")
    return data2
