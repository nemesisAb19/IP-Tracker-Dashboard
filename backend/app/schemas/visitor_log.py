"""
Schemas for the live visitor log dashboard workflow.
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class VisitorLogResultItem(BaseModel):
    """
    One unique IP row derived from the live visitor log stream.
    """

    ip_address: str
    hit_frequency: int
    access_time_utc: datetime
    access_time_ist: str
    access_url: str
    geolocation: str
    entity_type: Literal["Human", "Bot"]
    status_label: Literal["Normal", "Suspicious", "Recommended Block"]


class VisitorLogResponse(BaseModel):
    """
    Response returned when the dashboard refreshes from the live visitor log.
    """

    log_source: str
    fetched_at_utc: datetime
    total_unique_ips: int
    results: list[VisitorLogResultItem]
