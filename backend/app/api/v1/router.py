"""
Version 1 route registry.

All first-generation API endpoints are collected here. As we add URL search,
IP history, and blocking workflows, their routers will be included here.
"""

from fastapi import APIRouter

from app.api.v1.endpoints.blocking import router as blocking_router
from app.api.v1.endpoints.health import router as health_router
from app.api.v1.endpoints.search import router as search_router
from app.api.v1.endpoints.visitor_log import router as visitor_log_router


# Create the router for all v1 endpoints.
router = APIRouter()

# Register the health-check endpoints.
router.include_router(health_router, tags=["Health"])

# Register the URL investigation search endpoints.
router.include_router(search_router, prefix="/search", tags=["Search"])

# Register the live visitor log refresh endpoint used by the dashboard.
router.include_router(visitor_log_router, prefix="/visitor-log", tags=["Visitor Log"])

# Register the analyst-triggered blocking endpoint backed by Cloudflare Lists.
router.include_router(blocking_router, prefix="/security", tags=["Security"])
