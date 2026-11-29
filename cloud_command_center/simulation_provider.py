"""
Simulation Data Provider & Fault Injection Engine
=================================================
Provides realistic, deterministic baseline pricing and QoS telemetry for AWS, Azure,
and GCP across standardized compute tiers and regions.

Rules:
1. Every record is tagged with data_status = "simulated" and source = "simulation_engine".
2. Never claims to be live data or disguises simulated metrics as real API results.
3. Supports deterministic degradation / failure simulation (latency spike, availability drop, outage).
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, timezone

from cloud_command_center.database.models import CloudPricingRecord
from cloud_command_center.utils.timestamps import get_utc_iso

# Baseline realistic on-demand hourly rates (USD) per tier & region
BASELINE_SIMULATED_PRICING = {
    "tier_2vcpu_8gb": {
        "aws": {"instance_type": "t3.large", "v_cpu": 2, "memory_gb": 8.0, "hourly_price": 0.0832},
        "azure": {"instance_type": "Standard_D2s_v5", "v_cpu": 2, "memory_gb": 8.0, "hourly_price": 0.0960},
        "gcp": {"instance_type": "e2-standard-2", "v_cpu": 2, "memory_gb": 8.0, "hourly_price": 0.0670},
    },
    "tier_4vcpu_16gb": {
        "aws": {"instance_type": "m5.xlarge", "v_cpu": 4, "memory_gb": 16.0, "hourly_price": 0.1920},
        "azure": {"instance_type": "Standard_D4s_v5", "v_cpu": 4, "memory_gb": 16.0, "hourly_price": 0.1920},
        "gcp": {"instance_type": "e2-standard-4", "v_cpu": 4, "memory_gb": 16.0, "hourly_price": 0.1340},
    },
    "tier_2vcpu_4gb": {
        "aws": {"instance_type": "t3.medium", "v_cpu": 2, "memory_gb": 4.0, "hourly_price": 0.0416},
        "azure": {"instance_type": "Standard_B2s", "v_cpu": 2, "memory_gb": 4.0, "hourly_price": 0.0416},
        "gcp": {"instance_type": "e2-medium", "v_cpu": 2, "memory_gb": 4.0, "hourly_price": 0.0335},
    }
}

# Baseline QoS telemetry (latency in ms, availability %, reliability %)
BASELINE_SIMULATED_TELEMETRY = {
    "us-east": {
        "aws": {"latency_ms": 32.0, "availability_pct": 99.98, "reliability_pct": 99.7},
        "azure": {"latency_ms": 38.0, "availability_pct": 99.95, "reliability_pct": 99.5},
        "gcp": {"latency_ms": 42.0, "availability_pct": 99.90, "reliability_pct": 99.2},
    },
    "us-west": {
        "aws": {"latency_ms": 68.0, "availability_pct": 99.96, "reliability_pct": 99.6},
        "azure": {"latency_ms": 72.0, "availability_pct": 99.92, "reliability_pct": 99.4},
        "gcp": {"latency_ms": 65.0, "availability_pct": 99.94, "reliability_pct": 99.5},
    },
    "europe-west": {
        "aws": {"latency_ms": 88.0, "availability_pct": 99.95, "reliability_pct": 99.5},
        "azure": {"latency_ms": 84.0, "availability_pct": 99.97, "reliability_pct": 99.6},
        "gcp": {"latency_ms": 90.0, "availability_pct": 99.89, "reliability_pct": 99.1},
    }
}

REGION_NAMES = {
    "us-east": {"aws": "us-east-1", "azure": "eastus", "gcp": "us-central1"},
    "us-west": {"aws": "us-west-2", "azure": "westus2", "gcp": "us-west1"},
    "europe-west": {"aws": "eu-west-1", "azure": "westeurope", "gcp": "europe-west1"},
}

SERVICE_NAMES = {
    "aws": "Amazon Elastic Compute Cloud (EC2)",
    "azure": "Virtual Machines",
    "gcp": "Compute Engine",
}

class SimulationProvider:
    """Provides deterministic simulation metrics and supports fault injection."""

    def __init__(self):
        # Fault state overrides: provider -> {"status": "degraded" | "outage", "latency_delta": float, ...}
        self.fault_overrides: Dict[str, Dict[str, Any]] = {}

    def inject_fault(self, provider_id: str, fault_type: str):
        """
        Inject a fault into a provider:
        - 'latency_spike': adds +120ms to round-trip latency
        - 'degradation': reduces availability by 5% and adds +80ms latency
        - 'outage': marks provider as completely unavailable (hourly_price = 0.0, availability = 0.0)
        """
        if fault_type == "latency_spike":
            self.fault_overrides[provider_id] = {"latency_delta": 120.0, "avail_delta": 0.0, "outage": False}
        elif fault_type == "degradation":
            self.fault_overrides[provider_id] = {"latency_delta": 80.0, "avail_delta": -5.0, "outage": False}
        elif fault_type == "outage":
            self.fault_overrides[provider_id] = {"latency_delta": 999.0, "avail_delta": -100.0, "outage": True}

    def clear_faults(self):
        """Clear all injected faults and restore baseline simulation state."""
        self.fault_overrides.clear()

    def get_simulated_pricing_records(
        self,
        tier_key: str = "tier_2vcpu_8gb",
        macro_region: str = "us-east",
        operating_system: str = "Linux"
    ) -> List[CloudPricingRecord]:
        """Generate standardized CloudPricingRecords with data_status = 'simulated'."""
        tier_data = BASELINE_SIMULATED_PRICING.get(tier_key, BASELINE_SIMULATED_PRICING["tier_2vcpu_8gb"])
        reg_map = REGION_NAMES.get(macro_region, REGION_NAMES["us-east"])

        records = []
        for pid in ["aws", "azure", "gcp"]:
            p_spec = tier_data[pid]
            region_code = reg_map[pid]
            fault = self.fault_overrides.get(pid, {})
            is_outage = fault.get("outage", False)

            status = "unavailable" if is_outage else "simulated"
            price = 0.0 if is_outage else p_spec["hourly_price"]
            err_msg = "Simulated provider outage triggered" if is_outage else None

            rec = CloudPricingRecord(
                provider=pid,
                service_name=SERVICE_NAMES[pid],
                instance_type=p_spec["instance_type"],
                region=region_code,
                v_cpu=p_spec["v_cpu"],
                memory_gb=p_spec["memory_gb"],
                hourly_price=price,
                currency="USD",
                pricing_model="OnDemand",
                operating_system=operating_system,
                source="simulation_engine",
                fetched_at=get_utc_iso(),
                data_status=status,
                error_message=err_msg
            )
            records.append(rec)
        return records

    def get_simulated_telemetry(self, macro_region: str = "us-east") -> Dict[str, Dict[str, float]]:
        """Return latency, availability, and reliability telemetry with any active fault deltas."""
        base_telemetry = BASELINE_SIMULATED_TELEMETRY.get(macro_region, BASELINE_SIMULATED_TELEMETRY["us-east"])
        result = {}

        for pid in ["aws", "azure", "gcp"]:
            base = dict(base_telemetry[pid])
            fault = self.fault_overrides.get(pid, {})
            if fault.get("outage", False):
                result[pid] = {
                    "latency_ms": 999.0,
                    "availability_pct": 0.0,
                    "reliability_pct": 0.0,
                    "is_outage": True
                }
            else:
                lat = base["latency_ms"] + fault.get("latency_delta", 0.0)
                avail = max(0.0, min(100.0, base["availability_pct"] + fault.get("avail_delta", 0.0)))
                result[pid] = {
                    "latency_ms": round(lat, 1),
                    "availability_pct": round(avail, 2),
                    "reliability_pct": base["reliability_pct"],
                    "is_outage": False
                }
        return result
