"""
Application Configuration
=========================
Loads environment variables and sets global defaults.
"""

import os
from typing import Dict

# Database path (defaults to local SQLite file)
DATABASE_PATH = os.getenv("DATABASE_PATH", "cloud_command_center.db")

# Default QoS Weights (must sum to 1.0)
DEFAULT_QOS_WEIGHTS: Dict[str, float] = {
    "latency": 0.35,
    "availability": 0.30,
    "cost": 0.20,
    "reliability": 0.15,
}

# Supported Initial Providers
SUPPORTED_PROVIDERS = ["aws", "azure", "gcp"]

# Default Comparison Regions
DEFAULT_REGIONS = {
    "aws": "us-east-1",
    "azure": "eastus",
    "gcp": "us-central1",
}
