"""
Data Validation Utilities
=========================
Validates provider metrics, pricing, and weights before database persistence or evaluation.
"""

from typing import Dict, Any, Optional

def validate_weights(weights: Dict[str, float]) -> Dict[str, float]:
    """Validate and normalize weights so they sum to 1.0.
    
    Raises ValueError on negative weights or zero sum.
    """
    if not weights:
        raise ValueError("Weights dictionary must not be empty.")
    
    for metric, w in weights.items():
        if w < 0:
            raise ValueError(f"Weight for '{metric}' cannot be negative, got {w}")
            
    total = sum(weights.values())
    if total <= 0:
        raise ValueError("Sum of weights must be positive.")
        
    if abs(total - 1.0) > 1e-6:
        return {k: round(v / total, 6) for k, v in weights.items()}
    return weights

def is_valid_numeric(value: Any) -> bool:
    """Check if value is a valid finite float or int (not None, NaN, or Inf)."""
    if value is None or not isinstance(value, (int, float)):
        return False
    import math
    return not (math.isnan(value) or math.isinf(value))
