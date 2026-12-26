"""Which visitor a database session is acting for."""
from __future__ import annotations

from sqlalchemy.orm import Session

LOCAL_WORKSPACE = "local"


def set_workspace(db: Session, workspace: str) -> None:
    db.info["workspace"] = workspace


def workspace_of(db: Session) -> str:
    return db.info.get("workspace", LOCAL_WORKSPACE)
