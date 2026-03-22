"""
Shared dataclasses for the live visitor log processing pipeline.

These types let us keep each pipeline layer focused on one job while still
passing structured data from one step to the next.
"""

from dataclasses import dataclass
from datetime import datetime


@dataclass
class RawVisitorLogEntry:
    """
    One raw line parsed from the live visitor log text stream.

    This is the closest structured representation of the original log source.
    At this layer we avoid scoring, enrichment, or presentation concerns.
    """

    # The raw log timestamp interpreted in IST, because the source log already
    # writes visitor times in India Standard Time.
    timestamp_ist: datetime

    # The same source timestamp converted to UTC so downstream layers can still
    # work with a canonical timezone when needed.
    timestamp_utc: datetime

    ip_address: str
    country: str
    device: str
    bot_label: str
    url: str


@dataclass
class AggregatedIPActivity:
    """
    Unique-IP activity derived from many raw visitor log entries.

    This is the output of the raw extraction layer. It still only contains
    source-derived facts and simple counters.
    """

    ip_address: str
    hit_frequency: int
    latest_access_utc: datetime
    latest_access_ist: datetime
    latest_country: str
    bot_hits: int
    human_hits: int
    latest_access_url: str


@dataclass
class EnrichedIPActivity:
    """
    Aggregated IP activity plus external enrichment data.

    The enrichment layer adds context such as region and city while preserving
    the raw counters and timestamps calculated earlier.
    """

    ip_address: str
    hit_frequency: int
    latest_access_utc: datetime
    latest_access_ist: datetime
    latest_country: str
    bot_hits: int
    human_hits: int
    geolocation: str
    latest_access_url: str


@dataclass
class ReviewedIPActivity:
    """
    Final internal representation after applying manual rules.

    This layer decides how the enriched record should be labeled for analysts.
    It still remains backend-oriented; the final response builder will format it
    for the API contract used by the React dashboard.
    """

    ip_address: str
    hit_frequency: int
    latest_access_utc: datetime
    latest_access_ist: datetime
    geolocation: str
    entity_type: str
    status_label: str
    latest_access_url: str
