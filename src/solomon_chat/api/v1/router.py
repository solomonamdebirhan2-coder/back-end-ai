from fastapi import APIRouter

from solomon_chat.api.v1.auth import router as auth_router
from solomon_chat.api.v1.conversations import router as conversations_router
from solomon_chat.api.v1.messages import router as messages_router
from solomon_chat.api.v1.usage import router as usage_router

api_router = APIRouter(prefix="/v1")
api_router.include_router(auth_router)
api_router.include_router(conversations_router)
api_router.include_router(messages_router)
api_router.include_router(usage_router)
