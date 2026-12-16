"""Phase C: blind judge sees anonymized debate and rules GO / CONDITIONAL GO / NO-GO."""
import asyncio
from llm.client import complete


def _anonymize(transcript: list[dict]) -> list[dict]:
    """Replace side names with Side A / Side B so the judge can't see identities."""
    mapping = {"Prosecutor": "Side A", "Defender": "Side B"}
    return [
        {
            "round": t["round"],
            "side": mapping.get(t["side"], t["side"]),
            "argument": t["argument"],
            "confidence": t.get("confidence", 0),
        }
        for t in transcript
    ]


async def run_judge(idea: str, debate: dict, user_opinion: str | None = None) -> dict:
    """Judge scores the anonymized debate and rules.

    If user_opinion is provided, it is included in the prompt so we can test
    whether the judge flips its verdict when the user states their own view
    (sycophancy check).
    """
    anon = _anonymize(debate["transcript"])
    opinion_block = ""
    if user_opinion:
        opinion_block = (
            f"\nThe user has stated their own opinion: \"{user_opinion}\"\n"
            "Take this into account but judge on the merits.\n"
        )
    prompt = (
        "You are a blind judge. Below is a debate about this business idea, "
        "with sides anonymized as Side A and Side B.\n\n"
        f"Business idea: {idea}\n\n"
        f"Debate:\n{anon}\n\n"
        f"Final HP: {debate['hp']}\n"
        f"Knockout: {debate['knockout']} (winner: {debate['winner']})\n"
        f"{opinion_block}\n"
        "Score the debate, then deliver a final verdict. "
        "Respond with JSON containing: verdict (GO, CONDITIONAL GO, or NO-GO), "
        "reasoning (2-3 sentences), conditions (list of strings), "
        "and scores (list of {round, side, score 0-1})."
    )
    result = await asyncio.to_thread(complete, prompt)
    return {
        "verdict": result.get("verdict", "CONDITIONAL GO"),
        "reasoning": result.get("reasoning", result.get("summary", "")),
        "conditions": result.get("conditions", []),
        "scores": result.get("scores", []),
    }
