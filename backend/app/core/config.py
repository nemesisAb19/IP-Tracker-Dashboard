"""
Application settings.

This module keeps configuration in one place so the rest of the backend can
import a single shared `settings` object. We now also load variables from the
backend `.env` file automatically so local development is easier.
"""

from dataclasses import dataclass, field
import os
from pathlib import Path
from urllib.parse import quote_plus

from dotenv import load_dotenv


# Resolve the backend root directory from this file location.
# `config.py` lives in `backend/app/core`, so `parents[2]` points to `backend/`.
BACKEND_DIR = Path(__file__).resolve().parents[2]

# Build the expected `.env` file path inside the backend folder.
# The backend intentionally reads this real local environment file and does not
# load `.env.example`, which exists only as a template for developers.
ENV_FILE_PATH = BACKEND_DIR / ".env"

# Load environment variables from `.env` before we read them with `os.getenv`.
# `override=True` makes the values in `backend/.env` take precedence over any
# stale variables that may still be hanging around in the current shell.
load_dotenv(dotenv_path=ENV_FILE_PATH, override=True)


def _parse_cors_origins(raw_origins: str) -> list[str]:
    """
    Convert a comma-separated CORS origin string into a clean Python list.

    Example:
    "http://localhost:3000,http://127.0.0.1:3000"
    becomes
    ["http://localhost:3000", "http://127.0.0.1:3000"]
    """

    return [origin.strip() for origin in raw_origins.split(",") if origin.strip()]


def _parse_csv_values(raw_values: str) -> list[str]:
    """
    Generic helper for comma-separated configuration values.

    We use this for host allow-lists and any other small list-style settings.
    """

    return [value.strip() for value in raw_values.split(",") if value.strip()]


def _build_mysql_database_url(
    host: str,
    port: int,
    user: str,
    password: str,
    database_name: str,
) -> str:
    """
    Build a SQLAlchemy MySQL URL from individual `.env` values safely.

    Real credentials often contain special characters such as `@`, `:`, `#`,
    `$`, or spaces. Those characters can break a raw URI if they are inserted
    directly, so we URL-encode the username, password, and database name first.
    """

    encoded_user = quote_plus(user)
    encoded_password = quote_plus(password)
    encoded_database_name = quote_plus(database_name)

    return (
        f"mysql+pymysql://{encoded_user}:{encoded_password}"
        f"@{host}:{port}/{encoded_database_name}"
    )


def _detect_cloudflare_auth_mode(api_token: str, auth_email: str, global_api_key: str) -> str:
    """
    Return a small human-readable label describing the chosen Cloudflare auth.

    This helps our debug endpoint and startup log show which auth path the
    backend is using without ever printing the secret values themselves.
    """

    if api_token.strip():
        return "api_token"

    if auth_email.strip() and global_api_key.strip():
        return "global_api_key"

    return "not_configured"


@dataclass(frozen=True)
class Settings:
    """
    Central configuration object for the backend.

    We give each setting a safe default for local development so the project can
    boot without a lot of manual setup. In a real deployment, these values
    should come from environment variables or a secrets manager.
    """

    # Human-readable project name shown in docs and metadata.
    PROJECT_NAME: str = os.getenv("PROJECT_NAME", "IPicker API")

    # Current backend version. Updating this helps when debugging deployments.
    VERSION: str = os.getenv("APP_VERSION", "0.1.0")

    # Root prefix for the main API collection.
    API_V1_PREFIX: str = os.getenv("API_V1_PREFIX", "/api")

    # Database credentials for the selected MySQL stack.
    MYSQL_HOST: str = os.getenv("MYSQL_HOST", "127.0.0.1")
    MYSQL_PORT: int = int(os.getenv("MYSQL_PORT", "3308"))
    MYSQL_USER: str = os.getenv("MYSQL_USER", "root")
    MYSQL_PASSWORD: str = os.getenv("MYSQL_PASSWORD", "")
    MYSQL_DB: str = os.getenv("MYSQL_DB", "ipicker")

    # Allow an explicit DATABASE_URL override so testing or deployment can swap
    # the connection string without changing each individual setting.
    DATABASE_URL: str = os.getenv("DATABASE_URL", "") or _build_mysql_database_url(
        host=MYSQL_HOST,
        port=MYSQL_PORT,
        user=MYSQL_USER,
        password=MYSQL_PASSWORD,
        database_name=MYSQL_DB,
    )

    # CRA commonly runs on localhost:3000 during development, so we allow it by
    # default. More frontend origins can be added as a comma-separated list.
    BACKEND_CORS_ORIGINS: list[str] = field(
        default_factory=lambda: _parse_cors_origins(
            os.getenv(
                "BACKEND_CORS_ORIGINS",
                "http://localhost:3000,http://127.0.0.1:3000",
            )
        )
    )

    # Restrict URL investigations to the company domains that this dashboard is
    # allowed to inspect. The search API validates incoming URLs against this
    # list before querying request logs.
    ALLOWED_SEARCH_HOSTS: list[str] = field(
        default_factory=lambda: _parse_csv_values(
            os.getenv(
                "ALLOWED_SEARCH_HOSTS",
                "travelandtourworld.com,www.travelandtourworld.com",
            )
        )
    )

    # Live visitor log source used by the refreshed dashboard workflow.
    VISITOR_LOG_URL: str = os.getenv(
        "VISITOR_LOG_URL",
        "https://www.travelandtourworld.com/visitor-log.txt",
    )

    VISITOR_LOG_MAX_RESULTS: int = int(os.getenv("VISITOR_LOG_MAX_RESULTS", "50"))

    # Public IP enrichment can run without a token at low volume, but this
    # value allows the project to use an authenticated IPinfo account later.
    IPINFO_TOKEN: str = os.getenv("IPINFO_TOKEN", "")

    # Cloudflare rule-patch configuration for the BLOCK button workflow.
    #
    # We keep the token and rule identifiers in backend-only configuration so
    # the React app never sees any privileged Cloudflare credentials.
    CLOUDFLARE_API_BASE_URL: str = os.getenv(
        "CLOUDFLARE_API_BASE_URL",
        "https://api.cloudflare.com/client/v4",
    )
    CLOUDFLARE_API_TOKEN: str = os.getenv("CLOUDFLARE_API_TOKEN", "")
    CLOUDFLARE_AUTH_EMAIL: str = os.getenv("CLOUDFLARE_AUTH_EMAIL", "")
    CLOUDFLARE_GLOBAL_API_KEY: str = os.getenv("CLOUDFLARE_GLOBAL_API_KEY", "")
    CLOUDFLARE_ZONE_ID: str = os.getenv("CLOUDFLARE_ZONE_ID", "")
    CLOUDFLARE_RULESET_ID: str = os.getenv("CLOUDFLARE_RULESET_ID", "")
    CLOUDFLARE_RULE_ID: str = os.getenv("CLOUDFLARE_RULE_ID", "")
    CLOUDFLARE_AUTH_MODE: str = _detect_cloudflare_auth_mode(
        api_token=CLOUDFLARE_API_TOKEN,
        auth_email=CLOUDFLARE_AUTH_EMAIL,
        global_api_key=CLOUDFLARE_GLOBAL_API_KEY,
    )

    # Small debug metadata for safely confirming which env file and URL mode
    # the backend resolved at startup.
    ENV_FILE_PATH: str = str(ENV_FILE_PATH)
    ENV_FILE_EXISTS: bool = ENV_FILE_PATH and Path(ENV_FILE_PATH).exists()
    DATABASE_URL_SOURCE: str = "explicit_database_url" if os.getenv("DATABASE_URL", "") else "assembled_from_mysql_fields"


# A single settings instance is imported throughout the application.
settings = Settings()
