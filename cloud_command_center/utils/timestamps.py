"""
Timestamp Utilities
===================
Provides standard ISO-8601 UTC timestamp generation and formatting.
"""

from datetime import datetime, timezone
from typing import Optional

def get_utc_now() -> datetime:
    """Return current timezone-aware UTC datetime."""
    return datetime.now(timezone.utc)

def get_utc_iso() -> str:
    """Return formatted ISO-8601 UTC timestamp string."""
    return datetime.now(timezone.utc).isoformat()

def format_timestamp(ts: Optional[datetime]) -> str:
    """Safely format a datetime object for user display."""
    if not ts:
        return "Never"
    return ts.strftime("%Y-%m-%d %H:%M:%S UTC")
