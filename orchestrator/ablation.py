"""Ablation study: single-LLM baseline vs full Expert Tribunal.

For each idea we make ONE plain LLM call (the "single agent" baseline) and
compare its verdict to the full tribunal's blind-judge verdict. This answers
the question: does the multi-agent pipeline actually change the outcome?
"""
import asyncio
from llm.client import complete

BASELINE_PROMPT = (
    "You are a business analyst. Evaluate this business idea.\n\n"
    "Business idea: {idea}\n\n"
    "Respond with JSON containing: verdict (GO, CONDITIONAL GO, or NO-GO), "
    "summary (2-3 sentences), confidence (0-1), and conditions (list of strings)."
)


async def run_single_llm_baseline(idea: str) -> dict:
    """One plain LLM call - the 'single agent' baseline."""
    prompt = BASELINE_PROMPT.format(idea=idea)
    result = await asyncio.to_thread(complete, prompt)
    return {
        "verdict": result.get("verdict", "CONDITIONAL GO"),
        "summary": result.get("summary", ""),
        "confidence": result.get("confidence", 0),
        "conditions": result.get("conditions", []),
    }


def compare_verdicts(tribunal_verdict: str, baseline_verdict: str) -> dict:
    """Compare the full tribunal verdict with the single-LLM baseline."""
    return {
        "tribunal_verdict": tribunal_verdict,
        "baseline_verdict": baseline_verdict,
        "agreed": tribunal_verdict == baseline_verdict,
    }
