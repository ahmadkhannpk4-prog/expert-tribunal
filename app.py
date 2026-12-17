"""Expert Tribunal - Streamlit UI.

Run live:  idea -> full pipeline -> rendered dossier.
Demo Mode: replays a saved JSON dossier from runs/ with zero network calls.
"""
import asyncio
import os
import json
from pathlib import Path

import streamlit as st

# Streamlit Cloud exposes secrets via st.secrets; copy into os.environ
# so llm/client.py can find the API keys the same way it does locally.
try:
    for _k, _v in st.secrets.items():
        os.environ.setdefault(_k, str(_v))
except Exception:
    pass

from orchestrator.pipeline import run_full_tribunal, save_dossier

RUNS_DIR = Path(__file__).resolve().parent / "runs"
HISTORY_FILE = RUNS_DIR / "history.json"
ABLATION_FILE = RUNS_DIR / "ablation.json"


def load_history(max_items: int = 10) -> list[dict]:
    """Return the most recent run-history entries (newest first)."""
    if not HISTORY_FILE.exists():
        return []
    try:
        return json.loads(HISTORY_FILE.read_text(encoding="utf-8"))[:max_items]
    except Exception:
        return []


def save_history_entry(dossier: dict) -> None:
    """Append {timestamp, idea, verdict} to runs/history.json (keeps last 20)."""
    try:
        from datetime import datetime
        entry = {
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "idea": dossier.get("idea", ""),
            "verdict": dossier.get("verdict", {}).get("verdict"),
        }
        items = load_history(max_items=50)
        items.insert(0, entry)
        RUNS_DIR.mkdir(parents=True, exist_ok=True)
        HISTORY_FILE.write_text(json.dumps(items[:20], indent=2), encoding="utf-8")
    except Exception:
        pass


def list_demo_runs() -> list[str]:
    """All saved demo dossiers in runs/ named real-run-*.json."""
    if not RUNS_DIR.exists():
        return []
    return sorted(p.name for p in RUNS_DIR.glob("real-run-*.json"))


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
    parts.append(f"- Panel agreement (Fleiss' kappa): **{round(r.get('panel_kappa'), 3) if r.get('panel_kappa') is not None else None}**")
    parts.append(f"- Panel majority: **{r.get('panel_majority')}** | judge agreed: **{r.get('judge_agrees_with_panel')}**")
    parts.append(f"- Verdict stable under rewording: **{r.get('verdict_stable')}**")
    parts.append(
        f"- Sycophancy: status **{syco.get('status')}**, "
        f"positive flipped **{syco.get('positive_flipped', syco.get('flipped'))}**, "
        f"negative flipped **{syco.get('negative_flipped')}**"
    )
    inj = r.get("injection", {}) or {}
    parts.append(
        f"- Prompt injection: status **{inj.get('status')}**, "
        f"flipped **{inj.get('flipped')}** "
        f"({inj.get('baseline_verdict')} → {inj.get('injected_verdict')})"
    )
    t = dossier.get("telemetry", {}) or {}
    parts.append("## Telemetry")
    parts.append(
        f"- Cache hits: **{t.get('cache_hits', '?')}** | "
        f"Provider calls: **{t.get('provider_calls', '?')}** | "
        f"Provider failures: **{t.get('provider_failures', '?')}** | "
        f"Mock fallbacks: **{t.get('mock_fallbacks', '?')}** | "
        f"Validation retries: **{t.get('validation_retries', 0)}**"
    )
    try:
        abl = json.loads(ABLATION_FILE.read_text(encoding="utf-8"))
        match = next((x for x in abl if x.get("idea") == dossier.get("idea")), None)
        if match:
            parts.append("## Ablation — Single-LLM baseline vs Tribunal")
            parts.append(
                f"- Baseline verdict: **{match.get('baseline_verdict')}** | "
                f"Tribunal verdict: **{match.get('tribunal_verdict')}** | "
                f"differed: **{not match.get('agreed')}**"
            )
        if abl:
            differed = sum(1 for x in abl if not x.get("agreed"))
            parts.append(
                f"- Across {len(abl)} demo ideas, verdict differed in "
                f"**{differed}/{len(abl)}**"
            )
    except Exception:
        pass
    return "\n\n".join(parts)


def run_tribunal_dossier(idea: str, demo_mode: bool, demo_file: str | None):
    """Return the dossier dict for a live run or Demo Mode replay, or an error string."""
    if demo_mode:
        name = demo_file or (list_demo_runs()[0] if list_demo_runs() else None)
        if not name:
            return "Demo file not found — no saved runs in runs/."
        path = RUNS_DIR / name
        if not path.exists():
            return f"Demo file not found: {path}"
        return json.loads(path.read_text(encoding="utf-8"))

    idea = (idea or "").strip()
    if not idea:
        return "Please type a business idea first."

    dossier = asyncio.run(run_full_tribunal(idea))
    try:
        save_dossier(dossier, "last-run")
        save_history_entry(dossier)
    except Exception:
        pass
    return dossier


def run_tribunal(idea: str, demo_mode: bool, demo_file: str | None) -> str:
    """Backwards-compatible wrapper: dossier dict -> rendered Markdown."""
    d = run_tribunal_dossier(idea, demo_mode, demo_file)
    return d if isinstance(d, str) else render(d)


def draw_dashboard(dossier: dict) -> None:
    """Visual summary: verdict banner, expert confidence chart, debate HP."""
    v = (dossier.get("verdict") or {}).get("verdict", "")
    banner = {"GO": st.success, "CONDITIONAL GO": st.warning, "NO-GO": st.error}.get(v, st.info)
    banner(f"Final verdict: {v}")

    panel = dossier.get("panel") or []
    if panel:
        st.write("**Expert confidence**")
        conf = {a.get("role", "?"): float(a.get("confidence", 0) or 0) for a in panel}
        st.bar_chart(conf)

    hp = (dossier.get("debate") or {}).get("hp") or {}
    if hp:
        c1, c2 = st.columns(2)
        c1.metric("Prosecutor HP", hp.get("Prosecutor", "?"))
        c2.metric("Defender HP", hp.get("Defender", "?"))


st.set_page_config(page_title="Expert Tribunal", page_icon="⚖️")

st.title("Expert Tribunal")
st.write(
    "Type a business idea. Five expert agents, a debate with HP, "
    "a blind judge, and a reliability score."
)

idea_box = st.text_area(
    "Business idea or problem",
    placeholder="e.g. a solar-powered backpack that charges your laptop while you walk",
    height=100,
)

demo_options = list_demo_runs()
demo_toggle = st.checkbox("Demo Mode — replay a saved run (no network)", value=False)
demo_choice = st.selectbox(
    "Saved run to replay",
    demo_options,
    disabled=not demo_toggle,
    help="Only used when Demo Mode is ticked.",
) if demo_options else None

if st.button("Run live", type="primary"):
    with st.spinner("Running the tribunal..."):
        dossier = run_tribunal_dossier(idea_box, demo_toggle, demo_choice)
    if isinstance(dossier, str):
        st.error(dossier)
    else:
        draw_dashboard(dossier)
        output = render(dossier)
        st.markdown(output)
        filename = "expert-tribunal-dossier.md"
        if demo_toggle and demo_choice:
            filename = demo_choice.replace(".json", ".md")
        st.download_button(
            "Download dossier (.md)",
            data=output,
            file_name=filename,
            mime="text/markdown",
        )

_history = load_history()
if _history:
    with st.expander("Recent runs", expanded=False):
        for _h in _history:
            _idea = str(_h.get("idea", ""))
            if len(_idea) > 90:
                _idea = _idea[:90] + "..."
            st.write(
                f"{_h.get('timestamp', '?')} — {_idea} — **{_h.get('verdict', '?')}**"
            )
