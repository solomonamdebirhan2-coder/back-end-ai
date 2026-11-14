from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
@router.get("/")
def root() -> dict[str, str]:
    return {"name": "Solomon Chat", "docs": "/docs"}