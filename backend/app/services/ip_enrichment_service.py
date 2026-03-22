"""
Enrichment layer for IP activity records.

This module adds project-owned context to already-extracted IP records.

Per the updated project requirement, geolocation should not depend on a
third-party service yet. So this layer currently builds a placeholder
geolocation value from the raw log itself and clearly marks richer geo
resolution as pending for a later integration.
"""

from app.services.visitor_log_types import AggregatedIPActivity, EnrichedIPActivity


def _build_internal_geolocation_placeholder(fallback_country: str) -> str:
    """
    Build the current geolocation display without third-party lookups.

    We intentionally keep this value honest:
    - if the log already provides a country, we show that as a log-derived fact
    - we explicitly note that richer region/city lookup is still pending
    - we avoid pretending we know more than the system actually knows today
    """

    if fallback_country:
        return f"{fallback_country} (region/city pending)"

    return "Pending third-party geolocation"


def enrich_ip_activity(records: list[AggregatedIPActivity]) -> list[EnrichedIPActivity]:
    """
    Add project-owned enrichment data to the extracted IP activity records.

    At the moment, this layer does not call any external API. That keeps the
    live dashboard fast and self-contained while the geolocation integration is
    still deferred.
    """

    enriched_records: list[EnrichedIPActivity] = []

    for record in records:
        # Create one enriched record per extracted IP. The raw fields are copied
        # forward, while geolocation is represented by an internal placeholder
        # derived from the visitor log's country field.
        enriched_records.append(
            EnrichedIPActivity(
                ip_address=record.ip_address,
                hit_frequency=record.hit_frequency,
                latest_access_utc=record.latest_access_utc,
                latest_access_ist=record.latest_access_ist,
                latest_country=record.latest_country,
                bot_hits=record.bot_hits,
                human_hits=record.human_hits,
                geolocation=_build_internal_geolocation_placeholder(
                    fallback_country=record.latest_country,
                ),
                latest_access_url=record.latest_access_url,
            )
        )

    return enriched_records
