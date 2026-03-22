"""
Final response builder for the live visitor log workflow.

This layer converts the reviewed backend records into the exact response schema
the frontend consumes.
"""

from datetime import UTC, datetime, timedelta, timezone

from app.core.config import settings
from app.schemas.visitor_log import VisitorLogResponse, VisitorLogResultItem
from app.services.visitor_log_types import ReviewedIPActivity


IST = timezone(timedelta(hours=5, minutes=30), name="IST")


def build_visitor_log_response(records: list[ReviewedIPActivity]) -> VisitorLogResponse:
    """
    Build the API response object returned to the React dashboard.

    This builder is the final translation layer between backend processing and
    frontend rendering. It is also the place where we standardize timestamp
    presentation, including the IST companion string requested by the project.
    """

    # Convert each reviewed backend record into the public response schema the
    # dashboard already knows how to render.
    results = [
        VisitorLogResultItem(
            ip_address=record.ip_address,
            hit_frequency=record.hit_frequency,
            access_time_utc=record.latest_access_utc,
            access_time_ist=record.latest_access_ist.astimezone(IST).strftime(
                "%Y-%m-%d %H:%M:%S IST"
            ),
            access_url=record.latest_access_url,
            geolocation=record.geolocation,
            entity_type=record.entity_type,
            status_label=record.status_label,
        )
        for record in records
    ]

    # Wrap the table rows with refresh metadata so the frontend can show the
    # current source and refresh time without performing extra calculations.
    return VisitorLogResponse(
        log_source=settings.VISITOR_LOG_URL,
        fetched_at_utc=datetime.now(UTC),
        total_unique_ips=len(results),
        results=results,
    )
