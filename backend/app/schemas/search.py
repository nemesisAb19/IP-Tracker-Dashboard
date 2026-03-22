"""
Schemas for the URL investigation search API.
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class URLSearchRequest(BaseModel):
    """
    Payload sent by the dashboard when an analyst searches a company URL.
    """

    url: str = Field(..., min_length=1, examples=["https://www.travelandtourworld.com/news/article"])
    time_range: Literal["15m", "1h", "24h", "7d"] = "24h"


class URLSearchResultItem(BaseModel):
    """
    One grouped row in the results table.
    """

    ip_address: str
    frequency_of_access: int
    suspicious_activity_flag: str
    geolocation_information: str
    access_time: datetime


class URLSearchResponse(BaseModel):
    """
    Response returned to the dashboard after a successful search.
    """

    searched_url: str
    normalized_url: str
    time_range: str
    total_unique_ips: int
    results: list[URLSearchResultItem]
