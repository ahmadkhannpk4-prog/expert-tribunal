"""Phase A: five expert agents analyze the idea in parallel."""
import asyncio
from llm.validation import complete_checked

AGENT_DEFINITIONS = [
    (
        "Product Manager",
        "You are a Product Manager. Analyze ideas for product-market fit, "
        "user needs, and go-to-market strategy.",
    ),
    (
        "Developer",
        "You are a Developer. Analyze ideas for technical feasibility, "
        "build complexity, and engineering risk.",
    ),
    (
        "Critic",
        "You are a Critic. Find the flaws, weaknesses, and risks in this idea. Be blunt.",
    ),
    (
        "Financial Analyst",
        "You are a Financial Analyst. Analyze unit economics, funding needs, "
        "and financial viability.",
    ),
    (
        "Security Expert",
        "You are a Security Expert. Analyze privacy, data protection, "
        "and security risks.",
    ),
]


async def _run_agent(role: str, system_prompt: str, idea: str) -> dict:
    prompt = (
        f"{system_prompt}\n\n"
        f"Business idea: {idea}\n\n"
        "Respond with JSON containing: verdict (GO, CONDITIONAL GO, or NO-GO), "
        "summary (2-3 sentences), confidence (0-1), "
        "and conditions (list of strings)."
    )
    result = await asyncio.to_thread(complete_checked, prompt)
    return {"role": role, **result}


async def run_panel(idea: str) -> list[dict]:
    """Run all five agents in parallel and return their analyses."""
    tasks = [
        _run_agent(role, sys_prompt, idea)
        for role, sys_prompt in AGENT_DEFINITIONS
    ]
    return await asyncio.gather(*tasks)
