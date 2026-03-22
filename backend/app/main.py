"""
Main FastAPI application entrypoint.

This file is intentionally kept small and well-commented because it becomes the
central place where the backend app is assembled. As the project grows, we will
keep adding integrations here such as:

- CORS middleware
- database startup hooks
- Celery / Redis health checks
- global exception handlers
"""

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import settings


logger = logging.getLogger("ipicker.startup")


def create_application() -> FastAPI:
    """
    Build and configure the FastAPI application instance.

    We wrap app creation in a function instead of instantiating FastAPI inline
    because this pattern scales better for larger projects. It also makes the
    app easier to test later.
    """

    # Create the FastAPI app with human-friendly metadata.
    app = FastAPI(
        title=settings.PROJECT_NAME,
        description=(
            "Backend API for the IPicker dashboard. "
            "This service will power URL investigations, IP enrichment, "
            "suspicious activity analysis, and forensic search workflows."
        ),
        version=settings.VERSION,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )

    # Enable CORS so the CRA frontend running on localhost:3000 can call the
    # FastAPI backend during development.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.BACKEND_CORS_ORIGINS,
        allow_origin_regex=r"https?://(localhost|127\.0\.0\.1)(:\d+)?",
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Register all API routes under the main application.
    # Keeping route registration centralized makes the project easier to extend.
    app.include_router(api_router, prefix=settings.API_V1_PREFIX)

    # Print a compact startup hint that helps us debug `.env` loading without
    # exposing any raw secrets in the terminal.
    logger.info(
        "IPicker config loaded from %s | db_url_source=%s | cloudflare_auth_mode=%s",
        settings.ENV_FILE_PATH,
        settings.DATABASE_URL_SOURCE,
        settings.CLOUDFLARE_AUTH_MODE,
    )

    @app.get("/", tags=["Root"])
    def read_root() -> dict[str, str]:
        """
        Small root endpoint for quick sanity checks.

        This helps when you first boot the backend and want to verify the app is
        alive before testing versioned API routes.
        """

        return {
            "message": "Welcome to the IPicker FastAPI backend.",
            "docs": "/docs",
            "health": f"{settings.API_V1_PREFIX}/v1/health",
        }

    return app


# Create the application object that Uvicorn imports.
# The command `uvicorn app.main:app --reload` looks specifically for `app`.
app = create_application()
