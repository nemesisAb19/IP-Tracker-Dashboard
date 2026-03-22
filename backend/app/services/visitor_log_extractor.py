"""
Raw IP extraction layer for the live visitor log workflow.

This module is responsible only for:
- fetching the text log
- parsing raw lines
- grouping them by IP

It intentionally avoids external enrichment and analyst-facing scoring so the
raw-source step stays clean and testable.
"""

from collections import defaultdict
from datetime import UTC, datetime, timedelta, timezone
import re
from urllib.request import Request, urlopen

from fastapi import HTTPException, status

from app.core.config import settings
from app.services.visitor_log_types import AggregatedIPActivity, RawVisitorLogEntry


# The visitor log timestamps are written in India Standard Time.
IST = timezone(timedelta(hours=5, minutes=30), name="IST")


LOG_LINE_PATTERN = re.compile(
    r"^(?P<timestamp>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) \| "
    r"IP: (?P<ip>[^|]+) \| "
    r"Country: (?P<country>[^|]+) \| "
    r"Device: (?P<device>[^|]+) \| "
    r"Bot: (?P<bot>[^|]+) \| "
    r"URL: (?P<url>.+)$"
)


def _browser_headers() -> dict[str, str]:
    """
    Use a browser-like user agent because the live text log rejects the default
    Python user agent with a 403 response.
    """

    return {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/122.0.0.0 Safari/537.36"
        )
    }


def fetch_live_visitor_log_text() -> str:
    """
    Download the raw visitor log text from the configured source.
    """

    request = Request(settings.VISITOR_LOG_URL, headers=_browser_headers())

    try:
        with urlopen(request, timeout=30) as response:
            return response.read().decode("utf-8", errors="replace")
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to fetch the live visitor log source.",
        ) from exc


def parse_raw_visitor_entries(raw_text: str) -> list[RawVisitorLogEntry]:
    """
    Convert the text stream into raw structured log entries.

    Invalid or malformed lines are skipped so one bad line does not break the
    entire dashboard refresh.
    """

    parsed_entries: list[RawVisitorLogEntry] = []

    for raw_line in raw_text.splitlines():
        line = raw_line.strip()

        if not line:
            continue

        match = LOG_LINE_PATTERN.match(line)

        if not match:
            continue

        # Parse the source timestamp as IST because the mentor clarified that
        # the raw visitor log already stores local India Standard Time values.
        timestamp_ist = datetime.strptime(
            match.group("timestamp").strip(),
            "%Y-%m-%d %H:%M:%S",
        ).replace(tzinfo=IST)

        parsed_entries.append(
            RawVisitorLogEntry(
                timestamp_ist=timestamp_ist,
                timestamp_utc=timestamp_ist.astimezone(UTC),
                ip_address=match.group("ip").strip(),
                country=match.group("country").strip(),
                device=match.group("device").strip(),
                bot_label=match.group("bot").strip().lower(),
                url=match.group("url").strip(),
            )
        )

    return parsed_entries


def aggregate_ip_activity(entries: list[RawVisitorLogEntry]) -> list[AggregatedIPActivity]:
    """
    Group raw visitor log entries into one record per unique IP.

    Only source-derived facts are computed here: counts, latest timestamps, and
    bot/human tallies directly visible in the raw log stream.
    """

    grouped_data: dict[str, AggregatedIPActivity] = {}
    hit_counters: dict[str, dict[str, int]] = defaultdict(
        lambda: {"total": 0, "bot": 0, "human": 0}
    )

    for entry in entries:
        hit_counters[entry.ip_address]["total"] += 1

        if entry.bot_label == "bot":
            hit_counters[entry.ip_address]["bot"] += 1
        else:
            hit_counters[entry.ip_address]["human"] += 1

        existing_record = grouped_data.get(entry.ip_address)

        if existing_record is None or entry.timestamp_utc > existing_record.latest_access_utc:
            grouped_data[entry.ip_address] = AggregatedIPActivity(
                ip_address=entry.ip_address,
                hit_frequency=hit_counters[entry.ip_address]["total"],
                latest_access_utc=entry.timestamp_utc,
                latest_access_ist=entry.timestamp_ist,
                latest_country=entry.country,
                bot_hits=hit_counters[entry.ip_address]["bot"],
                human_hits=hit_counters[entry.ip_address]["human"],
                latest_access_url=entry.url,
            )
        else:
            existing_record.hit_frequency = hit_counters[entry.ip_address]["total"]
            existing_record.bot_hits = hit_counters[entry.ip_address]["bot"]
            existing_record.human_hits = hit_counters[entry.ip_address]["human"]

    return sorted(
        grouped_data.values(),
        key=lambda record: record.latest_access_utc,
        reverse=True,
    )
