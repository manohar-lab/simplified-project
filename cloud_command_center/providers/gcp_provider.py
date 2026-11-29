"""
GCP Provider Connector
======================
Connector skeleton for Google Cloud Platform.
Targets: Cloud Billing Catalog API / GCP Cloud Monitoring.
"""

import os
from typing import List, Dict, Any, Optional
from cloud_command_center.providers.base_provider import BaseCloudProvider
from cloud_command_center.utils.timestamps import get_utc_now

class GCPProvider(BaseCloudProvider):
    """GCP Provider Connector implementation."""

    def __init__(self):
        super().__init__(
            provider_id="gcp",
            name="Google Cloud Platform",
            data_source="Google Cloud Billing Catalog API"
        )
        self.credentials_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
        self.project_id = os.getenv("GCP_PROJECT_ID")
        self.default_region = os.getenv("GCP_DEFAULT_REGION", "us-central1")

    def get_available_regions(self) -> List[str]:
        return [
            "us-central1", "us-east1", "us-west1",
            "europe-west1", "europe-west3", "asia-east1", "asia-southeast1"
        ]

    def get_compute_instances(self, region: str) -> List[Dict[str, Any]]:
        return []

    def fetch_pricing(self, region: str, instance_type: str) -> Optional[Dict[str, Any]]:
        return None

    def check_health(self) -> Dict[str, Any]:
        if not self.credentials_path and not os.getenv("GCP_API_KEY"):
            self.status = "disconnected"
            self.error_details = "Missing GOOGLE_APPLICATION_CREDENTIALS or GCP_API_KEY environment variable."
        else:
            self.status = "pending"
            self.error_details = "Credentials detected. Ready for Google Cloud Billing Catalog integration."
            
        return {
            "provider_id": self.provider_id,
            "status": self.status,
            "error_details": self.error_details,
            "timestamp": get_utc_now().isoformat(),
        }
