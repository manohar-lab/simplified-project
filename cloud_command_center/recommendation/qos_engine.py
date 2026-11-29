"""
QoS Evaluation Engine
=====================
Computes multi-criteria QoS utility scores:
    Q = w_L * L + w_A * A + w_C * C + w_R * R

Where:
    - L: Normalized Latency Score (Cost-type: lower latency is better)
    - A: Availability Score (Benefit-type: higher % is better)
    - C: Normalized Cost Score (Cost-type: lower hourly rate is better)
    - R: Reliability Score (Benefit-type: higher MTBF/success rate is better)

Default weights sum strictly to 1.0:
    w_latency: 0.35, w_availability: 0.30, w_cost: 0.20, w_reliability: 0.15
"""

from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from cloud_command_center.config.settings import DEFAULT_QOS_WEIGHTS
from cloud_command_center.utils.data_validation import validate_weights, is_valid_numeric

@dataclass
class ProviderEvaluationResult:
    provider_id: str
    name: str
    region: str
    raw_metrics: Dict[str, Optional[float]]
    normalized_scores: Dict[str, float]
    aggregate_score: float
    is_eligible: bool
    status_message: str

def safe_normalize(val: Optional[float], min_val: float, max_val: float, is_cost_type: bool) -> float:
    """Normalize value into [0.0, 1.0]. Returns 0.0 if value is None or invalid."""
    if not is_valid_numeric(val):
        return 0.0
    denom = max_val - min_val
    if abs(denom) < 1e-9:
        return 1.0
    if is_cost_type:
        score = (max_val - val) / denom
    else:
        score = (val - min_val) / denom
    return max(0.0, min(1.0, score))

class QoSEngine:
    """Evaluates provider QoS scores across normalized criteria."""

    def __init__(self, weights: Optional[Dict[str, float]] = None):
        self.weights = validate_weights(weights or DEFAULT_QOS_WEIGHTS)

    def evaluate_providers(
        self,
        providers_data: List[Dict[str, Any]],
        bounds: Optional[Dict[str, Dict[str, float]]] = None
    ) -> List[ProviderEvaluationResult]:
        """
        Evaluate candidate providers.
        If data for a provider is missing or incomplete, marks it ineligible with an explicit reason.
        """
        if not providers_data:
            return []

        # If bounds not provided, determine bounds from valid data
        # Required bounds: latency, cost, availability, reliability
        default_bounds = {
            "latency": {"min": 10.0, "max": 300.0},
            "cost": {"min": 0.01, "max": 2.0},
            "availability": {"min": 95.0, "max": 100.0},
            "reliability": {"min": 80.0, "max": 100.0},
        }
        b = bounds or default_bounds

        results: List[ProviderEvaluationResult] = []

        for p in providers_data:
            pid = p.get("provider_id", "unknown")
            pname = p.get("name", pid.upper())
            region = p.get("region", "global")
            metrics = p.get("metrics", {})

            lat = metrics.get("latency_ms")
            cost = metrics.get("hourly_cost")
            avail = metrics.get("availability_pct")
            rel = metrics.get("reliability_pct")

            missing = []
            if not is_valid_numeric(lat): missing.append("latency")
            if not is_valid_numeric(cost): missing.append("cost")
            if not is_valid_numeric(avail): missing.append("availability")
            if not is_valid_numeric(rel): missing.append("reliability")

            if missing:
                results.append(ProviderEvaluationResult(
                    provider_id=pid,
                    name=pname,
                    region=region,
                    raw_metrics=metrics,
                    normalized_scores={"latency": 0.0, "cost": 0.0, "availability": 0.0, "reliability": 0.0},
                    aggregate_score=0.0,
                    is_eligible=False,
                    status_message=f"Incomplete live data: missing [{', '.join(missing)}]. Excluded from ranking."
                ))
                continue

            q_lat = safe_normalize(lat, b["latency"]["min"], b["latency"]["max"], is_cost_type=True)
            q_cost = safe_normalize(cost, b["cost"]["min"], b["cost"]["max"], is_cost_type=True)
            q_avail = safe_normalize(avail, b["availability"]["min"], b["availability"]["max"], is_cost_type=False)
            q_rel = safe_normalize(rel, b["reliability"]["min"], b["reliability"]["max"], is_cost_type=False)

            agg = (
                self.weights["latency"] * q_lat +
                self.weights["availability"] * q_avail +
                self.weights["cost"] * q_cost +
                self.weights["reliability"] * q_rel
            )

            results.append(ProviderEvaluationResult(
                provider_id=pid,
                name=pname,
                region=region,
                raw_metrics=metrics,
                normalized_scores={
                    "latency": round(q_lat, 4),
                    "cost": round(q_cost, 4),
                    "availability": round(q_avail, 4),
                    "reliability": round(q_rel, 4),
                },
                aggregate_score=round(agg, 4),
                is_eligible=True,
                status_message="Healthy & fully evaluated."
            ))

        # Sort eligible first by aggregate score descending
        results.sort(key=lambda x: (x.is_eligible, x.aggregate_score), reverse=True)
        return results
