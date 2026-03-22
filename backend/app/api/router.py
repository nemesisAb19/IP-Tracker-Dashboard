"""
Top-level API router.

This module acts like a central traffic controller for the API layer. Instead of
registering every endpoint directly inside `main.py`, we keep the route wiring
in dedicated router modules.
"""

from fastapi import APIRouter

from app.api.v1.router import router as v1_router


# This router collects every versioned route set.
api_router = APIRouter()

# Mount version 1 routes under `/v1`.
# This keeps the API clean and prepares us for future versions if needed.
api_router.include_router(v1_router, prefix="/v1")
