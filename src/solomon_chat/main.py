from contextlib import asynccontextmanager

from fastapi import FastAPI

from solomon_chat.api.health import router as health_router
from solomon_chat.api.v1.router import api_router
from solomon_chat.config.settings import get_settings
from solomon_chat.data.database import create_tables

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Local convenience only. Production schema changes are applied with Alembic.
    if settings.environment.lower() == "development":
        create_tables()
    yield


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="A modular AI chat backend built with FastAPI.",
    lifespan=lifespan,
)
app.include_router(health_router)
app.include_router(api_router)
