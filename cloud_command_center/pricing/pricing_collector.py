"""
Pricing Collector and Normalizer
================================
Coordinates price collection across AWS, Azure, and GCP.
Enforces fair comparison across standardized compute tiers:
- General Purpose Tier 1: 2 vCPU, 8 GB RAM (AWS t3.large, Azure Standard_D2s_v5, GCP e2-standard-2)
- General Purpose Tier 2: 4 vCPU, 16 GB RAM (AWS m5.xlarge, Azure Standard_D4s_v5, GCP e2-standard-4)
- Burstable / Shared: 2 vCPU, 4 GB RAM (AWS t3.medium, Azure Standard_B2s, GCP e2-medium)

Includes in-memory and SQLite caching to prevent unnecessary repeat API queries.
"""

import time
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta

from cloud_command_center.database.models import CloudPricingRecord
from cloud_command_center.database.db import DatabaseManager
from cloud_command_center.providers.aws_provider import AWSProvider
from cloud_command_center.providers.azure_provider import AzureProvider
from cloud_command_center.providers.gcp_provider import GCPProvider
from cloud_command_center.simulation_provider import SimulationProvider

logger = logging.getLogger(__name__)

# Standard comparable tiers
COMPARABLE_TIERS = {
    "tier_2vcpu_8gb": {
        "label": "General Purpose (2 vCPU, 8 GB RAM)",
        "v_cpu": 2,
        "memory_gb": 8.0,
        "instances": {
            "aws": "t3.large",
            "azure": "Standard_D2s_v5",
            "gcp": "e2-standard-2",
        }
    },
    "tier_4vcpu_16gb": {
        "label": "General Purpose (4 vCPU, 16 GB RAM)",
        "v_cpu": 4,
        "memory_gb": 16.0,
        "instances": {
            "aws": "m5.xlarge",
            "azure": "Standard_D4s_v5",
            "gcp": "e2-standard-4",
        }
    },
    "tier_2vcpu_4gb": {
        "label": "Burstable / Entry (2 vCPU, 4 GB RAM)",
        "v_cpu": 2,
        "memory_gb": 4.0,
        "instances": {
            "aws": "t3.medium",
            "azure": "Standard_B2s",
            "gcp": "e2-medium",
        }
    }
}

# Standard region equivalence mappings for fair geographic comparison
REGION_EQUIVALENCE = {
    "us-east": {"aws": "us-east-1", "azure": "eastus", "gcp": "us-central1"},
    "us-west": {"aws": "us-west-2", "azure": "westus2", "gcp": "us-west1"},
    "europe-west": {"aws": "eu-west-1", "azure": "westeurope", "gcp": "europe-west1"},
}

class PricingCollector:
    """Manages real multi-cloud pricing collection and caching."""

    def __init__(self, db: Optional[DatabaseManager] = None):
        self.db = db or DatabaseManager()
        self.providers = {
            "aws": AWSProvider(),
            "azure": AzureProvider(),
            "gcp": GCPProvider(),
        }
        self.simulation_provider = SimulationProvider()
        # In-memory short-term cache: key = (provider, region, instance_type) -> (record, timestamp)
        self._cache: Dict[tuple, tuple] = {}
        self.cache_ttl_seconds = 3600  # 1 hour cache

    def collect_comparable_pricing(
        self,
        tier_key: str = "tier_2vcpu_8gb",
        macro_region: str = "us-east",
        operating_system: str = "Linux",
        simulation_mode: bool = False
    ) -> List[CloudPricingRecord]:
        """
        Collect real pricing for comparable instances across all 3 providers
        under identical hardware specifications, region, and operating system.
        If simulation_mode is True, fetches deterministic simulated rates tagged 'simulated'.
        """
        if simulation_mode:
            records = self.simulation_provider.get_simulated_pricing_records(
                tier_key=tier_key,
                macro_region=macro_region,
                operating_system=operating_system
            )
            self.db.save_pricing_records(records)
            return records

        tier = COMPARABLE_TIERS.get(tier_key, COMPARABLE_TIERS["tier_2vcpu_8gb"])
        reg_map = REGION_EQUIVALENCE.get(macro_region, REGION_EQUIVALENCE["us-east"])

        records = []
        for pid in ["aws", "azure", "gcp"]:
            instance_type = tier["instances"][pid]
            region = reg_map[pid]
            rec = self.get_price(pid, region, instance_type, operating_system)
            records.append(rec)

        # Save to database
        self.db.save_pricing_records(records)
        return records

    def get_price(
        self,
        provider_id: str,
        region: str,
        instance_type: str,
        operating_system: str = "Linux",
        force_refresh: bool = False
    ) -> CloudPricingRecord:
        """Fetch price with cache lookup."""
        cache_key = (provider_id, region, instance_type, operating_system)
        now = time.time()

        if not force_refresh and cache_key in self._cache:
            cached_rec, cached_time = self._cache[cache_key]
            if (now - cached_time) < self.cache_ttl_seconds:
                return cached_rec

        provider = self.providers.get(provider_id)
        if not provider:
            return CloudPricingRecord(
                provider=provider_id,
                service_name="Unknown",
                instance_type=instance_type,
                region=region,
                v_cpu=2,
                memory_gb=8.0,
                hourly_price=0.0,
                source="None",
                data_status="error",
                error_message=f"Unknown provider '{provider_id}'."
            )

        rec = provider.fetch_pricing(region=region, instance_type=instance_type, operating_system=operating_system)
        self._cache[cache_key] = (rec, now)

        # Update provider status in DB
        self.db.update_provider_status(
            provider_id=provider.provider_id,
            status=provider.status,
            error_details=provider.error_details
        )
        return rec
