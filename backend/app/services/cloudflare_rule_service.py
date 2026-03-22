"""
Cloudflare rule-patch integration for the dashboard BLOCK button workflow.

This service updates one existing Cloudflare custom rule by appending the
clicked IP address into the existing `ip.src in {...}` set that your mentor
already configured in Cloudflare.
"""

from datetime import UTC, datetime
from ipaddress import ip_address as parse_ip_address
import json
import re
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from fastapi import HTTPException, status

from app.core.config import settings
from app.schemas.blocking import BlockIpRequest, BlockIpResponse


# This pattern finds the IP set inside expressions such as:
# `(ip.src in {1.2.3.4 5.6.7.8} and http.request.uri.path contains "/feed")`
IP_SET_PATTERN = re.compile(r"ip\.src\s+in\s+\{(?P<entries>[^}]*)\}")


def _ensure_cloudflare_is_configured() -> None:
    """
    Fail fast when required Cloudflare rule settings are missing.
    """

    has_api_token = bool(settings.CLOUDFLARE_API_TOKEN.strip())
    has_global_api_key_auth = bool(
        settings.CLOUDFLARE_AUTH_EMAIL.strip()
        and settings.CLOUDFLARE_GLOBAL_API_KEY.strip()
    )

    missing_fields = []

    if not has_api_token and not has_global_api_key_auth:
        missing_fields.append(
            "CLOUDFLARE_API_TOKEN or CLOUDFLARE_AUTH_EMAIL + CLOUDFLARE_GLOBAL_API_KEY"
        )

    missing_fields.extend(
        field_name
        for field_name, field_value in (
            ("CLOUDFLARE_ZONE_ID", settings.CLOUDFLARE_ZONE_ID),
            ("CLOUDFLARE_RULESET_ID", settings.CLOUDFLARE_RULESET_ID),
            ("CLOUDFLARE_RULE_ID", settings.CLOUDFLARE_RULE_ID),
        )
        if not field_value
    )

    if missing_fields:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Cloudflare rule blocking is not configured yet. Missing: "
                + ", ".join(missing_fields)
            ),
        )


def _cloudflare_headers() -> dict[str, str]:
    """
    Build the authenticated headers shared by every Cloudflare API request.
    """

    # Prefer API token auth when available because it is the safer, scoped
    # Cloudflare authentication model. We still support Global API Key auth as
    # a fallback because some dashboards are provisioned that way.
    if settings.CLOUDFLARE_API_TOKEN.strip():
        return {
            "Authorization": f"Bearer {settings.CLOUDFLARE_API_TOKEN.strip()}",
            "Content-Type": "application/json",
        }

    return {
        "X-Auth-Email": settings.CLOUDFLARE_AUTH_EMAIL.strip(),
        "X-Auth-Key": settings.CLOUDFLARE_GLOBAL_API_KEY.strip(),
        "Content-Type": "application/json",
    }


def _extract_cloudflare_error_message(payload: dict[str, Any]) -> str:
    """
    Convert Cloudflare's error array into one readable string for the UI.
    """

    errors = payload.get("errors") or []

    if not errors:
        return "Cloudflare returned an unknown API error."

    normalized_messages = []

    for error in errors:
        error_code = error.get("code")
        error_message = error.get("message", "Unknown Cloudflare error")

        if error_code in {9103, 10000}:
            normalized_messages.append(
                f"{error_message}. The Cloudflare credentials loaded from "
                "backend/.env are not being accepted. If you are using a "
                "Global API Key, double-check CLOUDFLARE_AUTH_EMAIL and "
                "CLOUDFLARE_GLOBAL_API_KEY. If you are using an API Token, "
                "put it in CLOUDFLARE_API_TOKEN and leave the email/key "
                "fields empty."
            )
        else:
            normalized_messages.append(error_message)

    return "; ".join(normalized_messages)


def _cloudflare_request_json(
    method: str,
    path: str,
    payload: Any | None = None,
    operation_label: str = "calling the Cloudflare API",
) -> dict[str, Any]:
    """
    Execute one Cloudflare API request and return the parsed JSON body.
    """

    request_body = None

    if payload is not None:
        request_body = json.dumps(payload).encode("utf-8")

    request = Request(
        url=f"{settings.CLOUDFLARE_API_BASE_URL}{path}",
        data=request_body,
        headers=_cloudflare_headers(),
        method=method,
    )

    try:
        with urlopen(request, timeout=30) as response:
            response_payload = json.loads(
                response.read().decode("utf-8", errors="replace")
            )
    except HTTPError as exc:
        error_body = exc.read().decode("utf-8", errors="replace")

        try:
            error_payload = json.loads(error_body)
            error_message = _extract_cloudflare_error_message(error_payload)
        except json.JSONDecodeError:
            error_message = error_body or "Cloudflare request failed."

        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=(
                f"Cloudflare API error while {operation_label} "
                f"({exc.code}): {error_message}. Check whether you are using "
                "the correct Cloudflare credential type: API Token with "
                "Bearer auth, or Global API Key with X-Auth-Email/X-Auth-Key."
            ),
        ) from exc
    except URLError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=(
                f"Unable to reach the Cloudflare API from the backend while "
                f"{operation_label}."
            ),
        ) from exc

    if not response_payload.get("success", False):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=(
                f"Cloudflare API error while {operation_label}: "
                f"{_extract_cloudflare_error_message(response_payload)}"
            ),
        )

    return response_payload


def _get_ruleset_path() -> str:
    """
    Build the Cloudflare API path for the configured ruleset.

    We use this for GET requests because Cloudflare documents token-authenticated
    ruleset reads at the ruleset level, and the ruleset response includes the
    full `rules` array we need to inspect.
    """

    return (
        f"/zones/{settings.CLOUDFLARE_ZONE_ID}/rulesets/"
        f"{settings.CLOUDFLARE_RULESET_ID}"
    )


def _get_rule_path() -> str:
    """
    Build the exact Cloudflare API path for the configured custom rule.
    """

    return (
        f"/zones/{settings.CLOUDFLARE_ZONE_ID}/rulesets/"
        f"{settings.CLOUDFLARE_RULESET_ID}/rules/{settings.CLOUDFLARE_RULE_ID}"
    )


def _fetch_existing_rule() -> dict[str, Any]:
    """
    Fetch the current Cloudflare rule so we can append one IP safely.

    Instead of calling a single-rule GET endpoint, we fetch the full ruleset and
    then select the configured rule from the returned `rules` array. This aligns
    with Cloudflare's documented token-authenticated ruleset read operations.
    """

    payload = _cloudflare_request_json(
        "GET",
        _get_ruleset_path(),
        operation_label="fetching the existing block ruleset",
    )
    ruleset = payload["result"]

    for rule in ruleset.get("rules", []):
        if rule.get("id") == settings.CLOUDFLARE_RULE_ID:
            return rule

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=(
            "The configured Cloudflare rule ID was not found inside the "
            "configured ruleset."
        ),
    )


def _parse_existing_ip_entries(expression: str) -> list[str]:
    """
    Extract the existing entries from the `ip.src in {...}` set.

    The expression may contain additional conditions after the IP set, such as
    the `/feed` path clause your mentor configured. This helper only touches the
    IP set and leaves the rest of the expression intact.
    """

    match = IP_SET_PATTERN.search(expression)

    if not match:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=(
                "The configured Cloudflare rule expression does not contain "
                "an `ip.src in {...}` set that the backend can update."
            ),
        )

    raw_entries = match.group("entries").strip()

    if not raw_entries:
        return []

    return [entry for entry in raw_entries.split() if entry]


def _append_ip_to_expression(expression: str, target_ip: str) -> tuple[str, bool]:
    """
    Add the selected IP to the existing Cloudflare expression.

    Returns:
    - the updated expression string
    - whether the IP was already present before the update
    """

    existing_entries = _parse_existing_ip_entries(expression)

    if target_ip in existing_entries:
        return expression, True

    updated_entries = [*existing_entries, target_ip]
    updated_set = " ".join(updated_entries)
    updated_expression = IP_SET_PATTERN.sub(
        f"ip.src in {{{updated_set}}}",
        expression,
        count=1,
    )

    return updated_expression, False


def _build_patch_payload(existing_rule: dict[str, Any], updated_expression: str) -> dict[str, Any]:
    """
    Build the PATCH payload using the current rule metadata from Cloudflare.

    We preserve the mutable parts of the existing rule while forcing
    `enabled` to `true` as requested.

    Cloudflare may reject read-only response metadata such as `version`,
    `last_updated`, or `position` in a PATCH body, so we intentionally keep
    this payload minimal and only send fields that are safe to update.
    """

    patch_payload = {
        "action": existing_rule.get("action", "block"),
        "description": existing_rule.get("description", "Block IP"),
        "enabled": True,
        "expression": updated_expression,
    }

    # Only include mutable optional fields that Cloudflare can legitimately
    # preserve across a rule update.
    optional_fields = (
        "action_parameters",
        "ratelimit",
        "logging",
    )

    for field_name in optional_fields:
        if field_name in existing_rule and existing_rule[field_name] is not None:
            patch_payload[field_name] = existing_rule[field_name]

    return patch_payload


def update_cloudflare_rule_with_blocked_ip(payload: BlockIpRequest) -> BlockIpResponse:
    """
    Append one IP address into the configured Cloudflare block rule.
    """

    _ensure_cloudflare_is_configured()

    try:
        # Validate the selected row value before calling Cloudflare so the user
        # gets a fast, clear error if the IP is malformed.
        normalized_ip = str(parse_ip_address(payload.ip_address))
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="The selected value is not a valid IP address.",
        ) from exc

    existing_rule = _fetch_existing_rule()
    current_expression = existing_rule.get("expression", "")
    updated_expression, already_present = _append_ip_to_expression(
        current_expression,
        normalized_ip,
    )
    blocked_at_utc = datetime.now(UTC)

    if already_present and existing_rule.get("enabled", False):
        return BlockIpResponse(
            success=True,
            action="already_blocked",
            ip_address=normalized_ip,
            admin_user_id=payload.admin_user_id,
            message="IP already exists in the configured Cloudflare block rule.",
            blocked_at_utc=blocked_at_utc,
            cloudflare_zone_id=settings.CLOUDFLARE_ZONE_ID,
            cloudflare_ruleset_id=settings.CLOUDFLARE_RULESET_ID,
            cloudflare_rule_id=settings.CLOUDFLARE_RULE_ID,
            rule_enabled=True,
            updated_expression=updated_expression,
        )

    patch_payload = _build_patch_payload(existing_rule, updated_expression)
    patch_response = _cloudflare_request_json(
        "PATCH",
        _get_rule_path(),
        patch_payload,
        operation_label="patching the Cloudflare block rule",
    )
    updated_rule = patch_response["result"]

    return BlockIpResponse(
        success=True,
        action="already_blocked" if already_present else "blocked",
        ip_address=normalized_ip,
        admin_user_id=payload.admin_user_id,
        message=(
            "IP was already present, and the Cloudflare rule has been confirmed as enabled."
            if already_present
            else "IP successfully added to the configured Cloudflare block rule."
        ),
        blocked_at_utc=blocked_at_utc,
        cloudflare_zone_id=settings.CLOUDFLARE_ZONE_ID,
        cloudflare_ruleset_id=settings.CLOUDFLARE_RULESET_ID,
        cloudflare_rule_id=settings.CLOUDFLARE_RULE_ID,
        rule_enabled=bool(updated_rule.get("enabled", True)),
        updated_expression=updated_rule.get("expression", updated_expression),
    )
