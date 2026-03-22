"""
Schemas for the Cloudflare rule-backed IP blocking workflow.
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class BlockIpRequest(BaseModel):
    """
    Payload sent by the dashboard when an analyst confirms a block action.

    The frontend already knows which table row was clicked, so it sends the
    unique IP address from that row along with the acting admin identifier.
    """

    ip_address: str = Field(..., description="The unique visitor IP to block.")
    admin_user_id: int = Field(
        ...,
        ge=1,
        description="Internal identifier for the admin taking the action.",
    )


class BlockIpResponse(BaseModel):
    """
    Final response returned after the backend updates the Cloudflare WAF rule.
    """

    success: bool
    action: Literal["blocked", "already_blocked"]
    ip_address: str
    admin_user_id: int
    message: str
    blocked_at_utc: datetime
    cloudflare_zone_id: str
    cloudflare_ruleset_id: str
    cloudflare_rule_id: str
    rule_enabled: bool
    updated_expression: str
