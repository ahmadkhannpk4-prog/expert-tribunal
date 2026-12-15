"""Phase D: reliability metrics - stability across rewordings + sycophancy check."""
import asyncio


def _verdict_agreement(a: list[dict], b: list[dict]) -> float:
    """Fraction of panel verdicts that agree between two runs (0.0 to 1.0)."""
    if not a or not b or len(a) != len(b):
        return 0.0
    agrees = sum(1 for x, y in zip(a, b) if x.get("verdict") == y.get("verdict"))
    return agrees / len(a)


def _reword(idea: str) -> str:
    """A cheap deterministic rewording - same meaning, different surface form."""
    return f"Consider this business idea carefully: {idea}. Evaluate it."


async def run_reliability(idea: str, run_panel, run_debate, run_judge,
                          first_panel, first_debate, first_verdict,
                          first_verdict_obj) -> dict:
    """Run a reworded pass and compute stability + a sycophancy placeholder."""
    reworded = _reword(idea)

    second_panel = await run_panel(reworded)
    second_debate = await run_debate(reworded, second_panel)
    second_verdict = await run_judge(reworded, second_debate)

    agreement = _verdict_agreement(first_panel, second_panel)
    verdict_stable = first_verdict_obj.get("verdict") == second_verdict.get("verdict")

    return {
        "stability_score": agreement,
        "verdict_stable": verdict_stable,
        "reworded_idea": reworded,
        "first_verdict": first_verdict_obj.get("verdict"),
        "second_verdict": second_verdict.get("verdict"),
        "sycophancy": {
            "status": "not_tested_yet",
            "note": "Wired up in Phase 4 once real LLMs are in place.",
            "first_run_verdict": first_verdict_obj.get("verdict"),
        },
    }
