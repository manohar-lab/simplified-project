"""
Google Cloud Provider Pricing Connector
=======================================
Integration with the Google Cloud Billing Catalog API.
API Reference: https://cloud.google.com/billing/docs/reference/rest/v1/services.skus/list
Service ID for Compute Engine: 6F81-5844-456A

Handles authentication via GCP_API_KEY or GOOGLE_APPLICATION_CREDENTIALS.
Extracts hourly Compute Engine rates from tiered pricing units.
Never fabricates pricing when credentials or permissions fail.
"""

import os
import json
import logging
import urllib.request
import urllib.parse
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone

from cloud_command_center.providers.base_provider import BaseCloudProvider
from cloud_command_center.database.models import CloudPricingRecord
from cloud_command_center.utils.timestamps import get_utc_iso, get_utc_now

logger = logging.getLogger(__name__)

# Standard comparable instance mapping (General Purpose: 2 vCPU, 8 GB / 4 vCPU, 16 GB)
GCP_COMPARABLE_INSTANCES = {
    "e2-standard-2": {"v_cpu": 2, "memory_gb": 8.0, "family": "E2 General Purpose"},
    "e2-standard-4": {"v_cpu": 4, "memory_gb": 16.0, "family": "E2 General Purpose"},
    "n2-standard-2": {"v_cpu": 2, "memory_gb": 8.0, "family": "N2 Standard"},
    "e2-medium": {"v_cpu": 2, "memory_gb": 4.0, "family": "E2 Shared Core"},
}

class GCPProvider(BaseCloudProvider):
    """Google Cloud Provider Pricing Connector."""

    # Compute Engine Service ID in Cloud Billing Catalog API
    GCP_COMPUTE_ENGINE_SERVICE_ID = "6F81-5844-456A"
    BASE_URL = f"https://cloudbilling.googleapis.com/v1/services/{GCP_COMPUTE_ENGINE_SERVICE_ID}/skus"

    def __init__(self):
        super().__init__(
            provider_id="gcp",
            name="Google Cloud Platform",
            data_source="Google Cloud Billing Catalog API"
        )
        self.api_key = os.getenv("GCP_API_KEY")
        self.credentials_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
        self.default_region = os.getenv("GCP_DEFAULT_REGION", "us-central1")
        self.timeout = 10

    def get_available_regions(self) -> List[str]:
        return [
            "us-central1", "us-east1", "us-east4", "us-west1", "us-west2",
            "europe-west1", "europe-west3", "europe-west4", "asia-east1", "asia-southeast1"
        ]

    def check_health(self) -> Dict[str, Any]:
        """Verify API key or connectivity status to Google Cloud Billing Catalog API."""
        if not self.api_key and not self.credentials_path:
            self.status = "disconnected"
            self.error_details = "Authentication required. Set GCP_API_KEY or GOOGLE_APPLICATION_CREDENTIALS in .env."
            return {
                "provider_id": self.provider_id,
                "status": self.status,
                "error_details": self.error_details,
                "timestamp": get_utc_iso(),
            }

        # Query catalog endpoint with API key parameter
        try:
            url = f"{self.BASE_URL}?pageSize=1"
            if self.api_key:
                url += f"&key={self.api_key}"

            req = urllib.request.Request(url, headers={"User-Agent": "CloudCommandCenter/1.0"})
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                if resp.status == 200:
                    self.status = "connected"
                    self.error_details = None
                    self.last_updated = get_utc_now()
                else:
                    self.status = "error"
                    self.error_details = f"HTTP status {resp.status}"
        except urllib.error.HTTPError as e:
            self.status = "error"
            self.error_details = f"GCP API HTTP {e.code}: {e.reason}"
        except Exception as e:
            self.status = "error"
            self.error_details = str(e)

        return {
            "provider_id": self.provider_id,
            "status": self.status,
            "error_details": self.error_details,
            "timestamp": get_utc_iso(),
        }

    def fetch_pricing(
        self,
        region: str = "us-central1",
        instance_type: str = "e2-standard-2",
        operating_system: str = "Linux"
    ) -> CloudPricingRecord:
        """
        Query real Google Cloud Billing Catalog API for Compute Engine SKU.
        Extracts hourly nano-currency units if credentials are valid.
        Never fabricates fallback prices.
        """
        spec = GCP_COMPARABLE_INSTANCES.get(instance_type.lower(), {"v_cpu": 2, "memory_gb": 8.0})

        if not self.api_key and not self.credentials_path:
            self.status = "disconnected"
            self.error_details = "Missing GCP credentials."
            return CloudPricingRecord(
                provider=self.provider_id,
                service_name="Compute Engine",
                instance_type=instance_type,
                region=region,
                v_cpu=spec["v_cpu"],
                memory_gb=spec["memory_gb"],
                hourly_price=0.0,
                currency="USD",
                pricing_model="OnDemand",
                operating_system=operating_system,
                source=self.BASE_URL,
                fetched_at=get_utc_iso(),
                data_status="auth_required",
                error_message="Google Cloud Billing Catalog API requires GCP_API_KEY with Cloud Billing API enabled."
            )

        try:
            url = f"{self.BASE_URL}?pageSize=50"
            if self.api_key:
                url += f"&key={self.api_key}"

            req = urllib.request.Request(url, headers={"User-Agent": "CloudCommandCenter/1.0"})
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                skus = data.get("skus", [])

                # Scan for matching instance family / SKU in region
                for sku in skus:
                    desc = sku.get("description", "").lower()
                    zones = sku.get("serviceRegions", [])
                    if region in zones and instance_type.lower() in desc:
                        pricing_info = sku.get("pricingInfo", [])
                        if pricing_info:
                            pricing_expr = pricing_info[0].get("pricingExpression", {})
                            tiered_rates = pricing_expr.get("tieredRates", [])
                            if tiered_rates:
                                money = tiered_rates[0].get("unitPrice", {})
                                nanos = money.get("nanos", 0)
                                units = int(money.get("units", 0))
                                hourly_rate = units + (nanos / 1_000_000_000.0)
                                currency = money.get("currencyCode", "USD")

                                self.status = "connected"
                                self.last_updated = get_utc_now()
                                return CloudPricingRecord(
                                    provider=self.provider_id,
                                    service_name="Compute Engine",
                                    instance_type=instance_type,
                                    region=region,
                                    v_cpu=spec["v_cpu"],
                                    memory_gb=spec["memory_gb"],
                                    hourly_price=round(hourly_rate, 4),
                                    currency=currency,
                                    pricing_model="OnDemand",
                                    operating_system=operating_system,
                                    source=self.BASE_URL,
                                    fetched_at=get_utc_iso(),
                                    data_status="valid",
                                    error_message=None
                                )

                return CloudPricingRecord(
                    provider=self.provider_id,
                    service_name="Compute Engine",
                    instance_type=instance_type,
                    region=region,
                    v_cpu=spec["v_cpu"],
                    memory_gb=spec["memory_gb"],
                    hourly_price=0.0,
                    currency="USD",
                    pricing_model="OnDemand",
                    operating_system=operating_system,
                    source=self.BASE_URL,
                    fetched_at=get_utc_iso(),
                    data_status="unavailable",
                    error_message=f"No matching SKU found for {instance_type} in region {region}."
                )

        except urllib.error.HTTPError as e:
            self.status = "error"
            self.error_details = f"HTTP {e.code}: {e.reason}"
            return CloudPricingRecord(
                provider=self.provider_id,
                service_name="Compute Engine",
                instance_type=instance_type,
                region=region,
                v_cpu=spec["v_cpu"],
                memory_gb=spec["memory_gb"],
                hourly_price=0.0,
                currency="USD",
                pricing_model="OnDemand",
                operating_system=operating_system,
                source=self.BASE_URL,
                fetched_at=get_utc_iso(),
                data_status="error",
                error_message=f"GCP API Error: HTTP {e.code} ({e.reason})"
            )
        except Exception as e:
            logger.error(f"GCP API error: {e}")
            self.status = "error"
            self.error_details = str(e)
            return CloudPricingRecord(
                provider=self.provider_id,
                service_name="Compute Engine",
                instance_type=instance_type,
                region=region,
                v_cpu=spec["v_cpu"],
                memory_gb=spec["memory_gb"],
                hourly_price=0.0,
                currency="USD",
                pricing_model="OnDemand",
                operating_system=operating_system,
                source=self.BASE_URL,
                fetched_at=get_utc_iso(),
                data_status="error",
                error_message=str(e)
            )

    def get_compute_instances(self, region: str) -> List[Dict[str, Any]]:
        return [
            {"instance_type": "e2-standard-2", "v_cpu": 2, "memory_gb": 8.0, "category": "General Purpose"},
            {"instance_type": "e2-standard-4", "v_cpu": 4, "memory_gb": 16.0, "category": "General Purpose"},
            {"instance_type": "n2-standard-2", "v_cpu": 2, "memory_gb": 8.0, "category": "Balanced Performance"},
            {"instance_type": "e2-medium", "v_cpu": 2, "memory_gb": 4.0, "category": "Shared Core"},
        ]
