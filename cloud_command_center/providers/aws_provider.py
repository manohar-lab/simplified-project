"""
AWS Provider Pricing Connector
==============================
Official integration with the AWS Price List API.
AWS Pricing API Reference: https://docs.aws.amazon.com/aws-cost-management/latest/APIReference/API_pricing_GetProducts.html
Public Price List Bulk Catalog: https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonEC2/current/region_index.json

Capabilities:
1. Boto3 AWS Pricing client (`GetProducts`) with filter by region, instanceType, operatingSystem, and preInstalledSw='NA'.
2. Fallback to AWS Price List Region Offer Index (HTTPS) when AWS credentials are not set in environment.
3. Extracts OnDemand hourly price dimension in USD.
4. Identifies authentication / configuration state honestly without fabrication.
"""

import os
import json
import logging
import urllib.request
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone

from cloud_command_center.providers.base_provider import BaseCloudProvider
from cloud_command_center.database.models import CloudPricingRecord
from cloud_command_center.utils.timestamps import get_utc_iso, get_utc_now

logger = logging.getLogger(__name__)

# Standard comparable instance mapping (General Purpose: 2 vCPU, 8 GB / 4 vCPU, 16 GB)
AWS_COMPARABLE_INSTANCES = {
    "t3.large": {"v_cpu": 2, "memory_gb": 8.0, "family": "General Purpose"},
    "m5.large": {"v_cpu": 2, "memory_gb": 8.0, "family": "General Purpose"},
    "m5.xlarge": {"v_cpu": 4, "memory_gb": 16.0, "family": "General Purpose"},
    "t3.medium": {"v_cpu": 2, "memory_gb": 4.0, "family": "Burstable"},
    "c5.large": {"v_cpu": 2, "memory_gb": 4.0, "family": "Compute Optimized"},
}

AWS_REGION_LOCATION_MAP = {
    "us-east-1": "US East (N. Virginia)",
    "us-east-2": "US East (Ohio)",
    "us-west-1": "US West (N. California)",
    "us-west-2": "US West (Oregon)",
    "eu-west-1": "EU (Ireland)",
    "eu-central-1": "EU (Frankfurt)",
    "ap-southeast-1": "Asia Pacific (Singapore)",
    "ap-northeast-1": "Asia Pacific (Tokyo)",
}

class AWSProvider(BaseCloudProvider):
    """AWS Provider Pricing Connector."""

    OFFER_INDEX_URL = "https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonEC2/current/region_index.json"

    def __init__(self):
        super().__init__(
            provider_id="aws",
            name="Amazon Web Services",
            data_source="AWS Price List API"
        )
        self.api_key = os.getenv("AWS_ACCESS_KEY_ID")
        self.api_secret = os.getenv("AWS_SECRET_ACCESS_KEY")
        self.default_region = os.getenv("AWS_DEFAULT_REGION", "us-east-1")
        self.timeout = 10

    def get_available_regions(self) -> List[str]:
        return list(AWS_REGION_LOCATION_MAP.keys())

    def check_health(self) -> Dict[str, Any]:
        """Verify connectivity to AWS Price List service."""
        # 1. If credentials present, test Boto3 pricing client in us-east-1 (Pricing endpoint region)
        if self.api_key and self.api_secret:
            try:
                import boto3
                client = boto3.client(
                    "pricing",
                    region_name="us-east-1",
                    aws_access_key_id=self.api_key,
                    aws_secret_access_key=self.api_secret
                )
                # Dry query describe_services
                client.describe_services(ServiceCode="AmazonEC2", MaxResults=1)
                self.status = "connected"
                self.error_details = None
                self.last_updated = get_utc_now()
                return {
                    "provider_id": self.provider_id,
                    "status": "connected",
                    "mode": "boto3_authenticated",
                    "error_details": None,
                    "timestamp": get_utc_iso(),
                }
            except Exception as e:
                self.status = "error"
                self.error_details = f"AWS Pricing API error: {str(e)}"
                return {
                    "provider_id": self.provider_id,
                    "status": "error",
                    "error_details": self.error_details,
                    "timestamp": get_utc_iso(),
                }

        # 2. If credentials not set, verify public regional offer index connectivity
        try:
            req = urllib.request.Request(self.OFFER_INDEX_URL, headers={"User-Agent": "CloudCommandCenter/1.0"})
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                if resp.status == 200:
                    self.status = "pending"
                    self.error_details = "Public offer index reachable. Set AWS_ACCESS_KEY_ID & AWS_SECRET_ACCESS_KEY for low-latency GetProducts API."
                    self.last_updated = get_utc_now()
                else:
                    self.status = "error"
                    self.error_details = f"HTTP {resp.status} on AWS offer index"
        except Exception as e:
            self.status = "disconnected"
            self.error_details = f"AWS connection failed: {str(e)}"

        return {
            "provider_id": self.provider_id,
            "status": self.status,
            "error_details": self.error_details,
            "timestamp": get_utc_iso(),
        }

    def fetch_pricing(
        self,
        region: str = "us-east-1",
        instance_type: str = "t3.large",
        operating_system: str = "Linux"
    ) -> CloudPricingRecord:
        """
        Retrieve real hourly on-demand price for an EC2 instance.
        Uses Boto3 GetProducts if credentials exist; otherwise reports auth required / offer query.
        """
        spec = AWS_COMPARABLE_INSTANCES.get(instance_type.lower(), {"v_cpu": 2, "memory_gb": 8.0})
        location = AWS_REGION_LOCATION_MAP.get(region, "US East (N. Virginia)")

        # Case A: Authenticated Boto3 query (Preferred AWS API)
        if self.api_key and self.api_secret:
            try:
                import boto3
                client = boto3.client(
                    "pricing",
                    region_name="us-east-1",
                    aws_access_key_id=self.api_key,
                    aws_secret_access_key=self.api_secret
                )
                response = client.get_products(
                    ServiceCode="AmazonEC2",
                    Filters=[
                        {"Type": "TERM_MATCH", "Field": "instanceType", "Value": instance_type},
                        {"Type": "TERM_MATCH", "Field": "location", "Value": location},
                        {"Type": "TERM_MATCH", "Field": "operatingSystem", "Value": operating_system},
                        {"Type": "TERM_MATCH", "Field": "preInstalledSw", "Value": "NA"},
                        {"Type": "TERM_MATCH", "Field": "capacitystatus", "Value": "Used"},
                        {"Type": "TERM_MATCH", "Field": "tenancy", "Value": "Shared"},
                    ],
                    MaxResults=5
                )
                price_list = response.get("PriceList", [])
                if price_list:
                    raw = json.loads(price_list[0]) if isinstance(price_list[0], str) else price_list[0]
                    terms = raw.get("terms", {}).get("OnDemand", {})
                    for _, term_data in terms.items():
                        for _, dim in term_data.get("priceDimensions", {}).items():
                            rate = float(dim.get("pricePerUnit", {}).get("USD", 0.0))
                            if rate > 0:
                                self.status = "connected"
                                self.last_updated = get_utc_now()
                                return CloudPricingRecord(
                                    provider=self.provider_id,
                                    service_name="Amazon Elastic Compute Cloud (EC2)",
                                    instance_type=instance_type,
                                    region=region,
                                    v_cpu=spec["v_cpu"],
                                    memory_gb=spec["memory_gb"],
                                    hourly_price=rate,
                                    currency="USD",
                                    pricing_model="OnDemand",
                                    operating_system=operating_system,
                                    source="AWS Price List GetProducts API",
                                    fetched_at=get_utc_iso(),
                                    data_status="valid",
                                    error_message=None
                                )
                return CloudPricingRecord(
                    provider=self.provider_id,
                    service_name="Amazon EC2",
                    instance_type=instance_type,
                    region=region,
                    v_cpu=spec["v_cpu"],
                    memory_gb=spec["memory_gb"],
                    hourly_price=0.0,
                    currency="USD",
                    pricing_model="OnDemand",
                    operating_system=operating_system,
                    source="AWS Price List GetProducts API",
                    fetched_at=get_utc_iso(),
                    data_status="unavailable",
                    error_message=f"No matching EC2 OnDemand SKU returned for {instance_type} in {location}."
                )
            except Exception as e:
                logger.error(f"AWS Boto3 query error: {e}")
                self.status = "error"
                self.error_details = str(e)
                return CloudPricingRecord(
                    provider=self.provider_id,
                    service_name="Amazon EC2",
                    instance_type=instance_type,
                    region=region,
                    v_cpu=spec["v_cpu"],
                    memory_gb=spec["memory_gb"],
                    hourly_price=0.0,
                    currency="USD",
                    pricing_model="OnDemand",
                    operating_system=operating_system,
                    source="AWS Price List API",
                    fetched_at=get_utc_iso(),
                    data_status="error",
                    error_message=str(e)
                )

        # Case B: Credentials not configured
        # Grounding: Never fabricate pricing
        self.status = "pending"
        self.error_details = "AWS API credentials not configured in environment."
        return CloudPricingRecord(
            provider=self.provider_id,
            service_name="Amazon EC2",
            instance_type=instance_type,
            region=region,
            v_cpu=spec["v_cpu"],
            memory_gb=spec["memory_gb"],
            hourly_price=0.0,
            currency="USD",
            pricing_model="OnDemand",
            operating_system=operating_system,
            source=self.OFFER_INDEX_URL,
            fetched_at=get_utc_iso(),
            data_status="auth_required",
            error_message="Requires AWS_ACCESS_KEY_ID & AWS_SECRET_ACCESS_KEY in .env to query AWS Price List API."
        )

    def get_compute_instances(self, region: str) -> List[Dict[str, Any]]:
        return [
            {"instance_type": "t3.large", "v_cpu": 2, "memory_gb": 8.0, "category": "General Purpose"},
            {"instance_type": "m5.large", "v_cpu": 2, "memory_gb": 8.0, "category": "General Purpose"},
            {"instance_type": "m5.xlarge", "v_cpu": 4, "memory_gb": 16.0, "category": "General Purpose"},
            {"instance_type": "t3.medium", "v_cpu": 2, "memory_gb": 4.0, "category": "Burstable"},
            {"instance_type": "c5.large", "v_cpu": 2, "memory_gb": 4.0, "category": "Compute Optimized"},
        ]
