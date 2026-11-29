"""
Database Models for Real Cloud Pricing
======================================
Dataclasses representing domain entities stored in SQLite.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Dict, Any

@dataclass
class ProviderInfo:
    provider_id: str             # 'aws', 'azure', 'gcp'
    name: str                    # 'Amazon Web Services', etc.
    status: str                  # 'connected', 'disconnected', 'error', 'pending'
    data_source: str             # e.g., 'Azure Retail Prices REST API'
    last_updated: Optional[str] = None
    error_details: Optional[str] = None
    available_regions: str = ""

@dataclass
class CloudPricingRecord:
    """Standardized comparable cloud pricing model."""
    provider: str                # 'aws', 'azure', 'gcp'
    service_name: str            # 'Amazon Elastic Compute Cloud', 'Virtual Machines', 'Compute Engine'
    instance_type: str           # e.g., 't3.large', 'Standard_D2s_v5', 'e2-standard-2'
    region: str                  # e.g., 'us-east-1', 'eastus', 'us-central1'
    v_cpu: int                   # e.g., 2
    memory_gb: float             # e.g., 8.0
    hourly_price: float          # e.g., 0.0832 (on-demand retail USD)
    currency: str = "USD"
    pricing_model: str = "OnDemand"  # OnDemand / Consumption
    operating_system: str = "Linux"
    source: str = ""             # URL or API endpoint
    fetched_at: Optional[str] = None
    data_status: str = "valid"   # 'valid', 'unavailable', 'error', 'auth_required'
    error_message: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "provider": self.provider,
            "service_name": self.service_name,
            "instance_type": self.instance_type,
            "region": self.region,
            "v_cpu": self.v_cpu,
            "memory_gb": self.memory_gb,
            "hourly_price": self.hourly_price,
            "currency": self.currency,
            "pricing_model": self.pricing_model,
            "operating_system": self.operating_system,
            "source": self.source,
            "fetched_at": self.fetched_at,
            "data_status": self.data_status,
            "error_message": self.error_message,
        }

@dataclass
class PerformanceMetric:
    id: Optional[int] = None
    provider_id: str = ""
    region: str = ""
    metric_type: str = ""
    value: float = 0.0
    status_code: Optional[int] = None
    collected_at: Optional[str] = None

@dataclass
class RecommendationRecord:
    id: Optional[int] = None
    selected_provider: str = ""
    region: str = ""
    instance_type: str = ""
    aggregate_score: float = 0.0
    latency_score: float = 0.0
    cost_score: float = 0.0
    availability_score: float = 0.0
    reliability_score: float = 0.0
    weights_json: str = "{}"
    explanation: str = ""
    recorded_at: Optional[str] = None
