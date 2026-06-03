"""Aggregate v1 API router."""
from __future__ import annotations

from fastapi import APIRouter

from app.api.v1.endpoints import imports, recommendations, tracks

api_router = APIRouter()
api_router.include_router(tracks.router)
api_router.include_router(imports.router)
api_router.include_router(recommendations.router)
