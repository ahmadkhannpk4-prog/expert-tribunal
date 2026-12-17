"""Full Expert Tribunal pipeline: A (panel) -> B (debate) -> C (judge) -> D (reliability)."""
import json
from pathlib import Path

from llm.client import reset_telemetry, get_telemetry
from .panel import run_panel
from .debate import run_debate
from .judge import run_judge
from .reliability import run_reliability

RUNS_DIR = Path(__file__).resolve().parent.parent / "runs"


async def run_full_tribunal(idea: str) -> dict:
    """Run the whole thing and return a structured dossier."""
    reset_telemetry()

    panel = await run_panel(idea)
    debate = await run_debate(idea, panel)
    verdict = await run_judge(idea, debate)
    reliability = await run_reliability(
        idea, run_panel, run_debate, run_judge,
        panel, debate, verdict, verdict,
    )

    return {
        "idea": idea,
        "panel": panel,
        "debate": debate,
        "verdict": verdict,
        "reliability": reliability,
        "telemetry": get_telemetry(),
    }


def save_dossier(dossier: dict, name: str) -> Path:
    """Write a dossier to runs/<name>.json (for Demo Mode replay)."""
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    path = RUNS_DIR / f"{name}.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(dossier, f, indent=2)
    return path
