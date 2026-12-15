"""Phase B: Prosecutor vs Defender, 2 rounds max, HP, knockout."""
import asyncio
from llm.client import complete

START_HP = 100
DAMAGE_SCALE = 40   # confidence 1.0 -> 40 HP damage; 0.7 -> 28 HP damage
MAX_ROUNDS = 2


def _pick_defender(panel_results: list[dict]) -> dict:
    """Defender is the expert with the highest confidence verdict."""
    return max(panel_results, key=lambda r: r.get("confidence", 0))


async def _argument(side: str, idea: str, transcript_so_far: str) -> dict:
    prompt = (
        f"You are the {side} in a debate about this business idea:\n\n{idea}\n\n"
        f"Debate so far:\n{transcript_so_far}\n\n"
        f"Make your {side.lower()}'s next argument. Respond with JSON containing: "
        "argument (1-2 sentences), confidence (0-1)."
    )
    return await asyncio.to_thread(complete, prompt)


async def run_debate(idea: str, panel_results: list[dict]) -> dict:
    """Run a 2-round debate. Returns transcript + HP + knockout info."""
    defender = _pick_defender(panel_results)
    prosecutor_name = "Critic"
    defender_name = defender["role"]

    hp = {"Prosecutor": START_HP, "Defender": START_HP}
    transcript = []
    winner = None

    for round_num in range(1, MAX_ROUNDS + 1):
        # Prosecutor attacks first this round
        prosecution = await _argument("Prosecutor", idea, str(transcript))
        damage = int(prosecution.get("confidence", 0) * DAMAGE_SCALE)
        hp["Defender"] -= damage
        transcript.append({
            "round": round_num,
            "side": "Prosecutor",
            "speaker": prosecutor_name,
            "argument": prosecution.get("argument", prosecution.get("summary", "")),
            "confidence": prosecution.get("confidence", 0),
            "damage": damage,
            "hp_after": dict(hp),
        })
        if hp["Defender"] <= 0:
            winner = "Prosecutor"
            break

        # Defender replies
        defense = await _argument("Defender", idea, str(transcript))
        damage = int(defense.get("confidence", 0) * DAMAGE_SCALE)
        hp["Prosecutor"] -= damage
        transcript.append({
            "round": round_num,
            "side": "Defender",
            "speaker": defender_name,
            "argument": defense.get("argument", defense.get("summary", "")),
            "confidence": defense.get("confidence", 0),
            "damage": damage,
            "hp_after": dict(hp),
        })
        if hp["Prosecutor"] <= 0:
            winner = "Defender"
            break

    return {
        "prosecutor": prosecutor_name,
        "defender": defender_name,
        "transcript": transcript,
        "hp": hp,
        "knockout": winner is not None,
        "winner": winner,
    }
