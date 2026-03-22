"""
Endpoints for analyst-triggered IP blocking workflows.
"""

from fastapi import APIRouter

from app.schemas.blocking import BlockIpRequest, BlockIpResponse
from app.services.cloudflare_rule_service import update_cloudflare_rule_with_blocked_ip


router = APIRouter()


@router.post(
    "/block-ip",
    response_model=BlockIpResponse,
    summary="Add an IP to the configured Cloudflare block rule",
)
def block_ip(payload: BlockIpRequest) -> BlockIpResponse:
    """
    Accept a dashboard block action and forward it to the Cloudflare rule API.

    The frontend sends the unique IP from the clicked table row plus the acting
    admin ID. The backend then updates the existing WAF rule expression.
    """

    return update_cloudflare_rule_with_blocked_ip(payload)
