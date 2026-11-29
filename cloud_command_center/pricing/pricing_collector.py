"""
Pricing Collector and Normalizer
================================
Interface for collecting and standardizing pricing across AWS, Azure, and GCP.
"""

from typing import Dict, Any, Optional

class PricingCollector:
    """Collects real instance pricing from cloud billing / pricing APIs."""

    def __init__(self):
        pass

    def get_hourly_price(self, provider_id: str, region: str, instance_type: str) -> Optional[float]:
        """Returns actual hourly rate or None if not collected."""
        return None

class PriceNormalizer:
    """Standardizes heterogeneous cloud instance units across AWS, Azure, and GCP."""

    @staticmethod
    def normalize_spec(provider_id: str, raw_spec: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "provider_id": provider_id,
            "v_cpu": raw_spec.get("vcpu", 0),
            "memory_gb": raw_spec.get("memory", 0.0),
            "os": raw_spec.get("os", "Linux"),
        }
