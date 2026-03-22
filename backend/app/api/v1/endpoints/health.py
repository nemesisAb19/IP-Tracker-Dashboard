"""
Health-check endpoints.

Health endpoints are the safest place to begin because they let us verify the
backend wiring before adding databases, caches, or third-party services.
"""

from datetime import UTC, datetime

from fastapi import APIRouter

from app.core.config import settings


# This router owns only health-related endpoints.
router = APIRouter()


@router.get("/health", summary="Basic backend health check")
def health_check() -> dict[str, str]:
    """
    Return a small status payload for liveness checks.

    We will extend this later with database, Redis, Celery, and MaxMind health
    information as the backend gets more capabilities.
    """

    return {
        "status": "ok",
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "timestamp_utc": datetime.now(UTC).isoformat(),
    }


@router.get("/config-debug", summary="Safe configuration debug info")
def config_debug() -> dict[str, str | bool]:
    """
    Return non-secret runtime configuration hints for debugging.

    This endpoint intentionally avoids returning any raw secret values. It only
    reports which env file was loaded, which database URL mode is active, and
    which Cloudflare auth path the backend selected.
    """

    return {
        "status": "ok",
        "env_file_path": settings.ENV_FILE_PATH,
        "env_file_exists": settings.ENV_FILE_EXISTS,
        "database_url_source": settings.DATABASE_URL_SOURCE,
        "cloudflare_auth_mode": settings.CLOUDFLARE_AUTH_MODE,
        "cloudflare_api_token_set": bool(settings.CLOUDFLARE_API_TOKEN),
        "cloudflare_auth_email_set": bool(settings.CLOUDFLARE_AUTH_EMAIL),
        "cloudflare_global_api_key_set": bool(settings.CLOUDFLARE_GLOBAL_API_KEY),
        "cloudflare_zone_id_set": bool(settings.CLOUDFLARE_ZONE_ID),
        "cloudflare_ruleset_id_set": bool(settings.CLOUDFLARE_RULESET_ID),
        "cloudflare_rule_id_set": bool(settings.CLOUDFLARE_RULE_ID),
    }
