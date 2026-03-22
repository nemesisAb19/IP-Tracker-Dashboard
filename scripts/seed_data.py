"""
Seed local development data for the IPicker backend.

This script inserts sample request log rows so the search API can be tested
immediately against a realistic URL and time-window pattern.
"""

from datetime import UTC, datetime, timedelta
from pathlib import Path
import sys


# Allow the script to import the backend application package when executed from
# the project root with `python scripts/seed_data.py`.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = PROJECT_ROOT / "backend"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.db.session import SessionLocal  # noqa: E402
from app.models.request_log import RequestLog  # noqa: E402


def build_sample_logs() -> list[RequestLog]:
    """
    Create deterministic seed rows for one Travel And Tour World URL.
    """

    now = datetime.now(UTC)
    article_url = "https://www.travelandtourworld.com/news/article/sample-story"
    normalized_url = "/news/article/sample-story"

    return [
        RequestLog(
            url=article_url,
            normalized_url=normalized_url,
            ip_address="103.45.87.201",
            country="India",
            region="West Bengal",
            city="Kolkata",
            user_agent="Mozilla/5.0",
            accessed_at=now - timedelta(minutes=4),
            created_at=now,
        ),
        RequestLog(
            url=article_url,
            normalized_url=normalized_url,
            ip_address="103.45.87.201",
            country="India",
            region="West Bengal",
            city="Kolkata",
            user_agent="Mozilla/5.0",
            accessed_at=now - timedelta(minutes=3),
            created_at=now,
        ),
        RequestLog(
            url=article_url,
            normalized_url=normalized_url,
            ip_address="103.45.87.201",
            country="India",
            region="West Bengal",
            city="Kolkata",
            user_agent="Mozilla/5.0",
            accessed_at=now - timedelta(minutes=2),
            created_at=now,
        ),
        RequestLog(
            url=article_url,
            normalized_url=normalized_url,
            ip_address="185.220.101.14",
            country="Germany",
            region="Berlin",
            city="Berlin",
            user_agent="Mozilla/5.0",
            accessed_at=now - timedelta(minutes=12),
            created_at=now,
        ),
        RequestLog(
            url=article_url,
            normalized_url=normalized_url,
            ip_address="52.91.144.33",
            country="United States",
            region="Virginia",
            city="Ashburn",
            user_agent="Mozilla/5.0",
            accessed_at=now - timedelta(hours=2),
            created_at=now,
        ),
        RequestLog(
            url="https://www.travelandtourworld.com/news/article/other-story",
            normalized_url="/news/article/other-story",
            ip_address="18.232.14.9",
            country="United States",
            region="Virginia",
            city="Ashburn",
            user_agent="Mozilla/5.0",
            accessed_at=now - timedelta(minutes=8),
            created_at=now,
        ),
    ]


def main() -> None:
    """
    Insert sample logs only if the request_logs table is currently empty.
    """

    session = SessionLocal()

    try:
        existing_count = session.query(RequestLog).count()

        if existing_count > 0:
            print("Seed skipped: request_logs already contains data.")
            return

        session.add_all(build_sample_logs())
        session.commit()
        print("Seed complete: sample request log data inserted.")
    finally:
        session.close()


if __name__ == "__main__":
    main()
