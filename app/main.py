from app.logging_config import configure_logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import Base, engine
from app import models

from app.api import conversations, messages


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield
    engine.dispose()

configure_logging()
app = FastAPI(
    title="ConvoAI",
    description="AI-powered customer support system",
    version="1.0.0",
    lifespan=lifespan
)


app.include_router(conversations.router)
app.include_router(messages.router)


@app.get("/")
def home():
    return {
        "message": "Welcome to ConvoAI",
        "status": "running"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": "ConvoAI"
    }
