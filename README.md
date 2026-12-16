# Expert Tribunal

A multi-agent AI decision dossier. Type a business idea and get five expert
analyses, an adversarial debate with HP, a blind judge verdict with conditions,
and a reliability score.

## How it works

- **Phase A — Panel:** five expert agents (Product Manager, Developer, Critic,
  Financial Analyst, Security Expert) analyze the idea in parallel.
- **Phase B — Debate:** the Critic prosecutes; the strongest expert defends.
  Weak arguments cost HP; a knockout is possible.
- **Phase C — Blind Judge:** sides are anonymized as Side A / Side B; the judge
  scores every move and rules GO, CONDITIONAL GO, or NO-GO with conditions.
- **Phase D — Reliability:** the idea is reworded and re-run for a stability
  score, and the judge is probed with a user opinion for sycophancy.
- **Demo Mode:** replays a saved dossier from `runs/` with no network.

## Zero-cost stack

- UI: Streamlit
- LLM providers (free tiers): Groq → Gemini → OpenRouter → offline mock
- Disk cache so repeat runs cost zero API calls
