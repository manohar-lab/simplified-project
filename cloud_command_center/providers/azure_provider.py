"""
Azure Provider Connector
========================
Official integration with Microsoft Azure Retail Prices REST API.
API Reference: https://learn.microsoft.com/en-us/rest/api/cost-management/retail-prices/azure-retail-prices
Endpoint: https://prices.azure.com/api/retail/prices

Does not require secret API keys for public retail prices.
Supports region, SKU name, operating system, and pricing model (Consumption / OnDemand).
"""

import urllib.request
import urllib.parse
import json
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone

from cloud_command_center.providers.base_provider import BaseCloudProvider
from cloud_command_center.database.models import CloudPricingRecord
from cloud_command_center.utils.timestamps import get_utc_iso, get_utc_now

logger = logging.getLogger(__name__)

# Standard comparable instance mapping (General Purpose: 2 vCPU, 8 GB / 4 vCPU, 16 GB)
AZURE_COMPARABLE_INSTANCES = {
    "standard_d2s_v5": {"v_cpu": 2, "memory_gb": 8.0, "family": "Dsv5"},
    "standard_d4s_v5": {"v_cpu": 4, "memory_gb": 16.0, "family": "Dsv5"},
    "standard_b2s": {"v_cpu": 2, "memory_gb": 4.0, "family": "Bs"},
    "standard_d2as_v5": {"v_cpu": 2, "memory_gb": 8.0, "family": "Dasv5"},
}

class AzureProvider(BaseCloudProvider):
    """Azure Provider Pricing Connector."""

    BASE_URL = "https://prices.azure.com/api/retail/prices"

    def __init__(self):
        super().__init__(
            provider_id="azure",
            name="Microsoft Azure",
            data_source="Azure Retail Prices REST API"
        )
        self.timeout = 10

    def get_available_regions(self) -> List[str]:
        return [
            "eastus", "eastus2", "westus", "westus2", "centralus",
            "northeurope", "westeurope", "southeastasia", "eastasia", "uksouth"
        ]

    def check_health(self) -> Dict[str, Any]:
        """Verify real connectivity to Azure Retail Prices API."""
        try:
            # Query a single lightweight item from public endpoint
            query = "$filter=serviceName eq 'Virtual Machines' and armRegionName eq 'eastus' and priceType eq 'Consumption'&$top=1"
            url = f"{self.BASE_URL}?{urllib.parse.quote(query, safe='=&')}"
            req = urllib.request.Request(url, headers={"User-Agent": "CloudCommandCenter/1.0"})
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                if resp.status == 200:
                    self.status = "connected"
                    self.error_details = None
                    self.last_updated = get_utc_now()
                else:
                    self.status = "error"
                    self.error_details = f"HTTP status {resp.status}"
        except Exception as e:
            self.status = "error"
            self.error_details = f"Connection failed: {str(e)}"

        return {
            "provider_id": self.provider_id,
            "status": self.status,
            "error_details": self.error_details,
            "timestamp": get_utc_iso(),
        }

    def fetch_pricing(
        self,
        region: str = "eastus",
        instance_type: str = "Standard_D2s_v5",
        operating_system: str = "Linux"
    ) -> Optional[CloudPricingRecord]:
        """
        Retrieve real hourly on-demand retail price for a specific Azure VM in a region.
        Filters out Spot, Low Priority, and Reservations.
        """
        spec = AZURE_COMPARABLE_INSTANCES.get(instance_type.lower(), {"v_cpu": 2, "memory_gb": 8.0})

        # Construct official OData filter query
        filter_expr = (
            f"serviceName eq 'Virtual Machines' and "
            f"armRegionName eq '{region}' and "
            f"armSkuName eq '{instance_type}'"
        )
        encoded_query = urllib.parse.quote(filter_expr, safe="=&")
        url = f"{self.BASE_URL}?$filter={encoded_query}"

        try:
            req = urllib.request.Request(url, headers={"User-Agent": "CloudCommandCenter/1.0"})
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                items = data.get("Items", [])

                # Filter items:
                # 1. type == 'Consumption' (OnDemand retail rate)
                # 2. reservationTerm is None (not 1-year or 3-year commitment)
                # 3. Not 'Spot' or 'Low Priority'
                # 4. OS match: productName doesn't contain Windows if Linux requested
                matched = None
                for it in items:
                    sku_type = it.get("type", "")
                    term = it.get("reservationTerm")
                    sku_name = it.get("skuName", "")
                    meter = it.get("meterName", "")
                    prod_name = it.get("productName", "")

                    if sku_type == "Consumption" and not term:
                        if "spot" in sku_name.lower() or "low priority" in sku_name.lower() or "spot" in meter.lower():
                            continue
                        if operating_system.lower() == "linux" and "windows" in prod_name.lower():
                            continue
                        if operating_system.lower() == "windows" and "windows" not in prod_name.lower():
                            continue
                        matched = it
                        break

                if matched:
                    unit_price = float(matched.get("unitPrice", 0.0))
                    currency = matched.get("currencyCode", "USD")
                    self.status = "connected"
                    self.last_updated = get_utc_now()
                    self.error_details = None

                    return CloudPricingRecord(
                        provider=self.provider_id,
                        service_name=matched.get("serviceName", "Virtual Machines"),
                        instance_type=instance_type,
                        region=region,
                        v_cpu=spec["v_cpu"],
                        memory_gb=spec["memory_gb"],
                        hourly_price=unit_price,
                        currency=currency,
                        pricing_model="OnDemand",
                        operating_system=operating_system,
                        source=self.BASE_URL,
                        fetched_at=get_utc_iso(),
                        data_status="valid",
                        error_message=None
                    )
                else:
                    return CloudPricingRecord(
                        provider=self.provider_id,
                        service_name="Virtual Machines",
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
                        error_message=f"No active on-demand pricing found for {instance_type} in {region}."
                    )
        except Exception as e:
            logger.error(f"Error fetching Azure pricing: {e}")
            self.status = "error"
            self.error_details = str(e)
            return CloudPricingRecord(
                provider=self.provider_id,
                service_name="Virtual Machines",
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
                error_message=f"API Request failed: {str(e)}"
            )

    def get_compute_instances(self, region: str) -> List[Dict[str, Any]]:
        """Return list of supported comparable instance definitions."""
        return [
            {"instance_type": "Standard_D2s_v5", "v_cpu": 2, "memory_gb": 8.0, "category": "General Purpose"},
            {"instance_type": "Standard_D4s_v5", "v_cpu": 4, "memory_gb": 16.0, "category": "General Purpose"},
            {"instance_type": "Standard_B2s", "v_cpu": 2, "memory_gb": 4.0, "category": "Burstable"},
            {"instance_type": "Standard_D2as_v5", "v_cpu": 2, "memory_gb": 8.0, "category": "AMD General Purpose"},
        ]
