"""What this server can do, so the page only offers what will work."""
from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from app.core.config import get_settings

router = APIRouter(tags=["meta"])


class MetaOut(BaseModel):
    hosted: bool
    retention_days: int | None = None


@router.get("/meta", response_model=MetaOut)
def meta() -> MetaOut:
    settings = get_settings()
    return MetaOut(
        hosted=settings.hosted,
        retention_days=settings.workspace_retention_days if settings.hosted else None,
    )
