"""
Latency and Availability Monitoring Skeletons
==============================================
Interfaces and collectors for measuring live network latency and endpoint uptime.
"""

from typing import Dict, Any, Optional
from cloud_command_center.utils.timestamps import get_utc_iso

class LatencyMonitor:
    """Measures round-trip latency to cloud provider endpoints."""

    def __init__(self, timeout_seconds: float = 3.0):
        self.timeout = timeout_seconds

    def measure_latency_ms(self, endpoint_url: str) -> Optional[float]:
        """Placeholder for real HTTP/TCP latency measurement in Phase 2."""
        # Returns None to avoid faking data
        return None

class AvailabilityMonitor:
    """Monitors endpoint uptime and SLA status."""

    def __init__(self):
        pass

    def check_availability(self, endpoint_url: str) -> Dict[str, Any]:
        """Placeholder for real availability polling."""
        return {
            "status": "unverified",
            "uptime_pct": None,
            "checked_at": get_utc_iso(),
        }
