from fastapi import FastAPI

from solomon_chat.api.health import router as health_router

app = FastAPI(title="Solomon Chat")
app.include_router(health_router)