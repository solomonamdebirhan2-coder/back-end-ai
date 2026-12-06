from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from solomon_chat.data.database import get_db

router = APIRouter()


@router.get("/health")
def health() -> dict[str, str]:
    """Liveness check: the API process is responding."""
    return {"status": "ok"}


@router.get("/ready")
def readiness(db: Session = Depends(get_db)) -> dict[str, str]:
    """Readiness check: the API can reach its configured database."""
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=503, detail="Database is unavailable"
        ) from exc
    return {"status": "ready", "database": "ok"}


@router.get("/")
def root() -> dict[str, str]:
    return {"name": "Solomon Chat", "docs": "/docs"}
