"""
Ranking and Recommendation Formatter
=====================================
Formats ranking explanations and audit rationale for the dashboard.
"""

from typing import List, Optional, Dict, Any
from cloud_command_center.recommendation.qos_engine import ProviderEvaluationResult

def generate_recommendation_summary(
    ranked_results: List[ProviderEvaluationResult],
    weights: Dict[str, float]
) -> Dict[str, Any]:
    """Produce human-readable explainability report for top provider choice."""
    if not ranked_results:
        return {
            "top_choice": None,
            "runner_up": None,
            "margin": 0.0,
            "explanation": "No cloud provider candidates evaluated.",
            "eligible_count": 0,
            "ineligible_count": 0,
        }

    eligible = [r for r in ranked_results if r.is_eligible]
    ineligible = [r for r in ranked_results if not r.is_eligible]

    if not eligible:
        reasons = "; ".join(f"{p.name}: {p.status_message}" for p in ineligible)
        return {
            "top_choice": None,
            "runner_up": None,
            "margin": 0.0,
            "explanation": f"No providers currently eligible for recommendation. Detailed status: {reasons}",
            "eligible_count": 0,
            "ineligible_count": len(ineligible),
        }

    top = eligible[0]
    runner_up = eligible[1] if len(eligible) > 1 else None
    margin = round(top.aggregate_score - runner_up.aggregate_score, 4) if runner_up else round(top.aggregate_score, 4)

    lines = [
        f"**Selected Provider:** {top.name} in `{top.region}` with aggregate QoS score **{top.aggregate_score:.4f}**."
    ]

    if runner_up:
        lines.append(
            f"**Runner-up:** {runner_up.name} ({runner_up.aggregate_score:.4f}), winning margin ΔQ = **{margin:.4f}**."
        )

    lines.append("\n**Evaluation Criteria Breakdown:**")
    lines.append(
        f"- Latency (weight {weights.get('latency', 0.35):.0%}): score {top.normalized_scores['latency']:.4f}"
    )
    lines.append(
        f"- Availability (weight {weights.get('availability', 0.30):.0%}): score {top.normalized_scores['availability']:.4f}"
    )
    lines.append(
        f"- Cost (weight {weights.get('cost', 0.20):.0%}): score {top.normalized_scores['cost']:.4f}"
    )
    lines.append(
        f"- Reliability (weight {weights.get('reliability', 0.15):.0%}): score {top.normalized_scores['reliability']:.4f}"
    )

    if ineligible:
        lines.append(f"\n*Note: {len(ineligible)} provider(s) excluded due to unconfigured APIs or insufficient live metrics.*")

    return {
        "top_choice": top,
        "runner_up": runner_up,
        "margin": margin,
        "explanation": "\n".join(lines),
        "eligible_count": len(eligible),
        "ineligible_count": len(ineligible),
    }
