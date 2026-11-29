"""
Base Cloud Provider Interface
==============================
Defines the standard contract that all cloud provider connectors must implement.
Ensures AWS, Azure, GCP, and future providers can be plugged in independently.
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from datetime import datetime

class BaseCloudProvider(ABC):
    """Abstract base class for cloud provider connectors."""

    def __init__(self, provider_id: str, name: str, data_source: str):
        self.provider_id = provider_id
        self.name = name
        self.data_source = data_source
        self.last_updated: Optional[datetime] = None
        self.status: str = "disconnected"  # 'connected', 'disconnected', 'error', 'pending'
        self.error_details: Optional[str] = "Integration skeleton initialized. Real API connector not yet executed."

    @abstractmethod
    def get_available_regions(self) -> List[str]:
        """Return list of supported cloud regions."""
        pass

    @abstractmethod
    def get_compute_instances(self, region: str) -> List[Dict[str, Any]]:
        """Fetch compute instances (vCPU, Memory, OS) available in the given region."""
        pass

    @abstractmethod
    def fetch_pricing(self, region: str, instance_type: str) -> Optional[Dict[str, Any]]:
        """Retrieve real pricing information for a specified instance type and region."""
        pass

    @abstractmethod
    def check_health(self) -> Dict[str, Any]:
        """Verify API connectivity and credentials without pulling full datasets."""
        pass

    def get_status_summary(self) -> Dict[str, Any]:
        """Return dictionary summary of provider connectivity and freshness."""
        return {
            "provider_id": self.provider_id,
            "name": self.name,
            "status": self.status,
            "data_source": self.data_source,
            "last_updated": self.last_updated.isoformat() if self.last_updated else None,
            "error_details": self.error_details,
            "available_regions": self.get_available_regions(),
        }
