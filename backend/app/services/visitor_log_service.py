"""
Orchestration layer for the live visitor log dashboard workflow.

This module is intentionally thin. It coordinates the four explicit layers:

1. raw IP extraction layer
2. enrichment layer
3. manual rule engine
4. final response builder
"""

from app.core.config import settings
from app.schemas.visitor_log import VisitorLogResponse
from app.services.ip_enrichment_service import enrich_ip_activity
from app.services.visitor_log_extractor import (
    aggregate_ip_activity,
    fetch_live_visitor_log_text,
    parse_raw_visitor_entries,
)
from app.services.visitor_log_response_builder import build_visitor_log_response
from app.services.visitor_log_rule_engine import apply_manual_rules


def refresh_live_visitor_log() -> VisitorLogResponse:
    """
    Run the full live visitor log pipeline and return the final API response.

    Pipeline order:
    1. fetch the raw visitor log text
    2. parse raw log entries
    3. aggregate by unique IP
    4. enrich with project-owned metadata only
    5. apply manual rules
    6. build the final API response
    """

    # Step 1: fetch the raw text stream from the configured visitor log source.
    raw_text = fetch_live_visitor_log_text()

    # Step 2: parse each line into a structured raw log record.
    raw_entries = parse_raw_visitor_entries(raw_text)

    # Step 3: collapse many log lines into one record per unique IP. We also
    # cap the number of results here so refreshes stay responsive on large logs.
    extracted_records = aggregate_ip_activity(raw_entries)[: settings.VISITOR_LOG_MAX_RESULTS]

    # Step 4: enrich the extracted records with project-owned metadata only.
    # For now this means internal geolocation placeholders rather than
    # third-party geo lookups.
    enriched_records = enrich_ip_activity(extracted_records)

    # Step 5: apply manual heuristics to decide entity type and status label.
    reviewed_records = apply_manual_rules(enriched_records)

    # Step 6: convert the reviewed records into the public API response.
    return build_visitor_log_response(reviewed_records)
