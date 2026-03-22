"""
Utility helpers for validating and normalizing searched URLs.
"""

from urllib.parse import urlparse


def normalize_search_url(raw_url: str) -> tuple[str, str]:
    """
    Convert a full URL into a stable normalized path representation.

    We preserve the query string because some sites route important content
    through URL parameters. If later you want to ignore `utm_*` or similar
    tracking values, this is the right function to evolve.
    """

    parsed = urlparse(raw_url.strip())
    path = parsed.path or "/"
    normalized = path if path.startswith("/") else f"/{path}"

    if parsed.query:
        normalized = f"{normalized}?{parsed.query}"

    return parsed.netloc.lower(), normalized
