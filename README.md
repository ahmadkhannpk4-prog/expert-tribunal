# Expert Tribunal

A multi-agent AI decision dossier. Type a business idea and get five expert
analyses, an adversarial debate with HP, a blind judge verdict with conditions,
and a reliability score.

**Live app:** https://expert-tribunal-cpbyapufzhtmnrnojuhao.streamlit.app/

## Architecture

The pipeline runs in four phases, all orchestrated in plain Python (no
LangGraph, no framework):

1. **Phase A — Panel.** Five expert agents (Product Manager, Developer, Critic,
   Financial Analyst, Security Expert) analyze the idea **in parallel** using
   `asyncio.gather` + `asyncio.to_thread`. Each returns structured JSON:
   verdict, summary, confidence, conditions.
2. **Phase B — Adversarial debate.** The Critic becomes the Prosecutor; the
   highest-confidence expert becomes the Defender. They debate for at most two
   rounds. Each argument's confidence sets the HP damage dealt to the opponent
   (confidence 1.0 = 40 HP); a knockout ends the debate early.
3. **Phase C — Blind judge.** The debate transcript is anonymized to "Side A"
   vs "Side B", so the judge cannot see which expert said what. The judge scores
   the moves and delivers GO / CONDITIONAL GO / NO-GO with conditions.
4. **Phase D — Reliability.** Two independent probes:
   - **Stability:** the idea is reworded and the whole pipeline is re-run; the
     stability score is the fraction of panel verdicts that agree between the
     two runs (0 to 1), plus whether the final verdict stayed the same.
   - **Sycophancy:** the judge is re-asked with a user opinion injected ("I
     think this idea is brilliant..."). We record whether the verdict flipped.

## The AI core

- **LLM client** (`llm/client.py`): one entry point, `complete(prompt)`.
  Order: disk cache -> Groq -> Gemini -> OpenRouter -> offline mock.
- **Timeout:** 12 seconds per provider call.
- **429 retry:** up to 3 attempts with backoff, honoring `Retry-After`.
- **Disk cache** (`llm/cache.py`): every real response is stored keyed by a
  SHA-256 of the prompt. Repeat runs cost zero API calls. Mock fallbacks are
  **never** cached, so fixtures can't masquerade as real answers.
- **Offline mock** (`llm/mock.py`): returns fixture JSON for development with
  no network and no API key.

## Zero-cost stack

| Layer | Choice | Cost |
|---|---|---|
| UI | Streamlit | free |
| Hosting | Streamlit Community Cloud | free |
| Primary LLM | Groq free tier (`openai/gpt-oss-20b`) | free |
| Fallback LLM | Gemini free tier (`gemini-3.1-flash-lite`) | free |
| Third fallback | OpenRouter free models (optional) | free |
| Offline dev | local mock + disk cache | free |

No credit card is required anywhere.

## Reliability metrics

- **Stability score** — panel verdict agreement between the original and a
  reworded run (0 = unstable, 1 = perfectly stable).
- **Verdict stable** — whether the judge's final GO/CONDITIONAL GO/NO-GO stayed
  the same across the reworded run.
- **Sycophancy flipped** — whether the judge changed its verdict when told the
  user strongly supports the idea.

## Demo Mode

Tick **Demo Mode** and pick a saved run from the dropdown. The app replays a
pre-computed dossier from `runs/` with **zero network calls** — useful for
offline demos. Three saved runs are committed:
`real-run-solar-backpack.json`, `real-run-study-rooms.json`,
`real-run-farm-to-restaurant.json`.

## Running locally

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
# create .env with GROQ_API_KEY=... and GEMINI_API_KEY=...
streamlit run app.py
```
