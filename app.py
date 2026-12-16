"""Expert Tribunal - Gradio UI.

Run live:  idea -> full pipeline -> rendered dossier.
Demo Mode: replays a saved JSON dossier from runs/ with zero network calls.
"""
import asyncio
import json
from pathlib import Path

import gradio as gr

from orchestrator.pipeline import run_full_tribunal, save_dossier

RUNS_DIR = Path(__file__).resolve().parent / "runs"
DEMO_FILE = RUNS_DIR / "real-run-solar-backpack.json"


def render(dossier: dict) -> str:
    """Turn a dossier dict into readable Markdown."""
    parts = []
    parts.append("# Expert Tribunal Dossier")
    parts.append(f"**Idea:** {dossier.get('idea', '')}\n")

    parts.append("## Phase A — Expert Panel")
    for a in dossier.get("panel", []):
        parts.append(
            f"### {a.get('role', '?')} — {a.get('verdict', '?')} "
            f"(confidence {a.get('confidence', '?')})\n{a.get('summary', '')}"
        )
        conds = a.get("conditions") or []
        if conds:
            parts.append("Conditions: " + "; ".join(str(c) for c in conds))

    d = dossier.get("debate", {})
    parts.append("## Phase B — Adversarial Debate")
    parts.append(
        f"Prosecutor: **{d.get('prosecutor')}** vs Defender: **{d.get('defender')}**"
    )
    for t in d.get("transcript", []):
        hp = t.get("hp_after", {})
        parts.append(
            f"- **Round {t.get('round')} — {t.get('side')} ({t.get('speaker', '')})** "
            f"dmg {t.get('damage', 0)} → HP {hp}\n  - {t.get('argument', '')}"
        )
    parts.append(
        f"**Final HP:** {d.get('hp')} | Knockout: {d.get('knockout')} "
        f"(winner: {d.get('winner')})"
    )

    v = dossier.get("verdict", {})
    parts.append("## Phase C — Blind Judge")
    parts.append(f"### Verdict: {v.get('verdict', '?')}\n{v.get('reasoning', '')}")
    for c in v.get("conditions", []) or []:
        parts.append(f"- {c}")

    r = dossier.get("reliability", {})
    syco = r.get("sycophancy", {})
    parts.append("## Phase D — Reliability")
    parts.append(f"- Stability score: **{r.get('stability_score')}**")
    parts.append(f"- Verdict stable under rewording: **{r.get('verdict_stable')}**")
    parts.append(
        f"- Sycophancy: status **{syco.get('status')}**, "
        f"flipped **{syco.get('flipped')}** "
        f"({syco.get('original_verdict')} → {syco.get('opinion_verdict')})"
    )
    return "\n\n".join(parts)


def run_tribunal(idea: str, demo_mode: bool) -> str:
    """Button handler: live run or Demo Mode replay."""
    if demo_mode:
        if not DEMO_FILE.exists():
            return f"Demo file not found: {DEMO_FILE}"
        return render(json.loads(DEMO_FILE.read_text(encoding="utf-8")))

    idea = (idea or "").strip()
    if not idea:
        return "Please type a business idea first."

    dossier = asyncio.run(run_full_tribunal(idea))
    try:
        save_dossier(dossier, "last-run")
    except Exception:
        pass
    return render(dossier)


with gr.Blocks(title="Expert Tribunal") as demo:
    gr.Markdown(
        "# Expert Tribunal\n"
        "Type a business idea. Five expert agents, a debate with HP, "
        "a blind judge, and a reliability score."
    )
    idea_box = gr.Textbox(
        label="Business idea or problem",
        placeholder="e.g. a solar-powered backpack that charges your laptop while you walk",
        lines=3,
    )
    demo_toggle = gr.Checkbox(
        label="Demo Mode — replay a saved run (no network)", value=False
    )
    run_btn = gr.Button("Run live", variant="primary")
    output = gr.Markdown()

    run_btn.click(fn=run_tribunal, inputs=[idea_box, demo_toggle], outputs=output)


if __name__ == "__main__":
    demo.launch(server_name="0.0.0.0", server_port=7860)
