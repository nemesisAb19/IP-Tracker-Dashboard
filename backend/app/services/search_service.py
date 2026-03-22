"""
Business logic for URL-based request log investigations.
"""

from datetime import UTC, datetime, timedelta

from fastapi import HTTPException, status
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.request_log import RequestLog
from app.schemas.search import URLSearchResponse, URLSearchResultItem
from app.utils.url_helpers import normalize_search_url


TIME_RANGE_WINDOWS = {
    "15m": timedelta(minutes=15),
    "1h": timedelta(hours=1),
    "24h": timedelta(hours=24),
    "7d": timedelta(days=7),
}


SUSPICIOUS_THRESHOLDS = {
    "15m": 10,
    "1h": 20,
    "24h": 50,
    "7d": 100,
}


def _format_geolocation(country: str | None, region: str | None, city: str | None) -> str:
    """
    Build a compact location string for the frontend table.
    """

    parts = [part for part in [city, region, country] if part]
    return ", ".join(parts) if parts else "Unknown"


def _build_suspicious_flag(frequency: int, time_range: str) -> str:
    """
    Convert a raw access count into a simple analyst-friendly risk label.
    """

    high_risk_threshold = SUSPICIOUS_THRESHOLDS[time_range]
    review_threshold = max(3, high_risk_threshold // 2)

    if frequency >= high_risk_threshold:
        return "High Risk"
    if frequency >= review_threshold:
        return "Review"
    return "Normal"


def search_url_activity(db: Session, raw_url: str, time_range: str) -> URLSearchResponse:
    """
    Search grouped IP activity for one company URL within a selected time window.
    """

    host, normalized_url = normalize_search_url(raw_url)

    # Only allow investigations for the approved company domains.
    if host not in settings.ALLOWED_SEARCH_HOSTS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only approved company domain URLs can be searched.",
        )

    time_window_start = datetime.now(UTC) - TIME_RANGE_WINDOWS[time_range]

    # Group request logs by IP and basic geolocation fields. The query returns a
    # compact investigation result set tailored to the frontend table.
    statement = (
        select(
            RequestLog.ip_address,
            func.count(RequestLog.id).label("frequency_of_access"),
            RequestLog.country,
            RequestLog.region,
            RequestLog.city,
            func.max(RequestLog.accessed_at).label("access_time"),
        )
        .where(
            RequestLog.normalized_url == normalized_url,
            RequestLog.accessed_at >= time_window_start,
        )
        .group_by(
            RequestLog.ip_address,
            RequestLog.country,
            RequestLog.region,
            RequestLog.city,
        )
        .order_by(desc("frequency_of_access"), desc("access_time"))
    )

    grouped_rows = db.execute(statement).all()

    results = [
        URLSearchResultItem(
            ip_address=row.ip_address,
            frequency_of_access=row.frequency_of_access,
            suspicious_activity_flag=_build_suspicious_flag(
                row.frequency_of_access,
                time_range,
            ),
            geolocation_information=_format_geolocation(row.country, row.region, row.city),
            access_time=row.access_time,
        )
        for row in grouped_rows
    ]

    return URLSearchResponse(
        searched_url=raw_url,
        normalized_url=normalized_url,
        time_range=time_range,
        total_unique_ips=len(results),
        results=results,
    )
