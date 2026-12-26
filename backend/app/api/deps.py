"""Shared FastAPI dependencies."""
from __future__ import annotations

import re

from fastapi import Depends, Header, HTTPException
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.workspace import LOCAL_WORKSPACE, set_workspace
from app.db.session import get_db

_WORKSPACE_ID = re.compile(r"[A-Za-z0-9_-]{20,64}")


def get_workspace_db(
    x_camelot_workspace: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> Session:
    """A session that can only see the caller's own libraries.

    Local installs have one user, so the header is ignored there. On the hosted
    version the id is an unguessable random value made by the visitor's browser,
    and it is the only thing that opens their workspace.
    """
    if not get_settings().hosted:
        set_workspace(db, LOCAL_WORKSPACE)
        return db
    if not x_camelot_workspace or not _WORKSPACE_ID.fullmatch(x_camelot_workspace):
        raise HTTPException(status_code=400, detail="Missing or invalid workspace id.")
    set_workspace(db, x_camelot_workspace)
    return db


def local_only() -> None:
    """Guard for endpoints that read the disk of the machine they run on."""
    if get_settings().hosted:
        raise HTTPException(
            status_code=403, detail="Not available online. Run Camelot on your computer for this."
        )


__all__ = ["get_db", "get_workspace_db", "local_only"]
