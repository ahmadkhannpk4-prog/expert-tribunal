"""Inter-rater agreement metrics for the expert panel.

Fleiss' kappa measures agreement among raters when categories are nominal
(e.g. GO / CONDITIONAL GO / NO-GO), corrected for chance agreement.

  kappa = (P_observed - P_chance) / (1 - P_chance)

  kappa ~ 1.0  : near-perfect agreement
  kappa ~ 0.0  : agreement no better than chance
  kappa < 0    : systematic disagreement
"""


def fleiss_kappa(verdicts: list[str]) -> float:
    """Fleiss' kappa for one item rated by n raters (nominal categories)."""
    if not verdicts:
        return 0.0
    n = len(verdicts)
    if n == 1:
        return 1.0

    counts: dict[str, int] = {}
    for v in verdicts:
        counts[v] = counts.get(v, 0) + 1

    p_observed = sum(c * (c - 1) for c in counts.values()) / (n * (n - 1))
    p_chance = sum((c / n) ** 2 for c in counts.values())

    if p_chance >= 1.0:
        return 1.0
    return (p_observed - p_chance) / (1 - p_chance)


def majority_verdict(panel_results: list[dict]) -> str | None:
    """Most common panel verdict; ties broken by summed confidence."""
    if not panel_results:
        return None
    scores: dict[str, float] = {}
    counts: dict[str, int] = {}
    for r in panel_results:
        v = r.get("verdict")
        if not v:
            continue
        counts[v] = counts.get(v, 0) + 1
        scores[v] = scores.get(v, 0.0) + float(r.get("confidence", 0) or 0)
    if not counts:
        return None
    # highest count wins; ties broken by summed confidence
    return max(counts, key=lambda v: (counts[v], scores.get(v, 0.0)))
