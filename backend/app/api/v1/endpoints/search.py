"""
Search endpoints for URL-based IP investigations.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.search import URLSearchRequest, URLSearchResponse
from app.services.search_service import search_url_activity


router = APIRouter()


@router.post("/url", response_model=URLSearchResponse, summary="Search IP activity for a URL")
def search_url(
    payload: URLSearchRequest,
    db: Session = Depends(get_db),
) -> URLSearchResponse:
    """
    Return grouped IP activity for one searched company URL.

    This is the first real dashboard endpoint and is designed to feed the
    React results table directly.
    """

    return search_url_activity(
        db=db,
        raw_url=payload.url,
        time_range=payload.time_range,
    )
