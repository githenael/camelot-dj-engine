"""Aggregate v1 API router."""
from __future__ import annotations

from fastapi import APIRouter

from app.api.v1.endpoints import (
    exports,
    imports,
    live,
    meta,
    recommendations,
    sets,
    tracks,
)

api_router = APIRouter()
api_router.include_router(meta.router)
api_router.include_router(tracks.router)
api_router.include_router(imports.router)
api_router.include_router(recommendations.router)
api_router.include_router(exports.router)
api_router.include_router(sets.router)
api_router.include_router(live.router)
