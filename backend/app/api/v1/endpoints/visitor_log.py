"""
Endpoints for the live visitor log dashboard workflow.
"""

from fastapi import APIRouter

from app.schemas.visitor_log import VisitorLogResponse
from app.services.visitor_log_service import refresh_live_visitor_log


router = APIRouter()


@router.get(
    "/refresh",
    response_model=VisitorLogResponse,
    summary="Fetch and parse the live visitor log",
)
def refresh_visitor_log() -> VisitorLogResponse:
    """
    Refresh the dashboard from the live visitor log source.
    """

    return refresh_live_visitor_log()
