"""
Database Models
===============
Dataclasses representing domain entities stored in SQLite.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Dict, Any

@dataclass
class ProviderInfo:
    provider_id: str             # e.g., 'aws', 'azure', 'gcp'
    name: str                    # e.g., 'Amazon Web Services'
    status: str                  # 'configured', 'disconnected', 'error', 'pending'
    data_source: str             # 'AWS Price List API / CloudWatch', etc.
    last_updated: Optional[str] = None
    error_details: Optional[str] = None
    available_regions: str = ""  # Comma-separated or JSON string

@dataclass
class PricingSnapshot:
    id: Optional[int] = None
    provider_id: str = ""
    region: str = ""
    instance_type: str = ""      # e.g., 't3.medium'
    v_cpu: int = 0
    memory_gb: float = 0.0
    hourly_cost: float = 0.0
    currency: str = "USD"
    collected_at: Optional[str] = None

@dataclass
class PerformanceMetric:
    id: Optional[int] = None
    provider_id: str = ""
    region: str = ""
    metric_type: str = ""        # 'latency_ms', 'availability_pct'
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
