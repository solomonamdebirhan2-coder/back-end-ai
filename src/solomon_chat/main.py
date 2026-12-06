from contextlib import asynccontextmanager

from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware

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
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=settings.allowed_hosts
)
if settings.cors_allowed_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

app.include_router(health_router)
app.include_router(api_router)
