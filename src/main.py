"""FastAPI application entry point."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api import chat, webhook, admin
from src.utils.logger import logger
from src.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown events."""
    logger.info(f"Starting H&C Chatbot API ({settings.ENVIRONMENT})")
    # Initialize Sentry in production
    if settings.is_production and settings.SENTRY_DSN:
        import sentry_sdk
        sentry_sdk.init(dsn=settings.SENTRY_DSN, traces_sample_rate=0.1)
        logger.info("Sentry initialized")
    yield
    logger.info("Shutting down H&C Chatbot API")


app = FastAPI(
    title="H&C Chatbot API",
    version="1.0.0",
    description="AI-powered chatbot for Hair & Compounds (haircompounds.com)",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://www.haircompounds.com",
        "https://haircompounds.com",
        "http://localhost:3000",
        "http://localhost:8501",  # Streamlit
    ],
    allow_methods=["POST", "GET", "OPTIONS"],
    allow_headers=["*"],
)

# Routers
app.include_router(chat.router, prefix="/api")
app.include_router(webhook.router, prefix="/api/webhooks")
app.include_router(admin.router, prefix="/api/admin")


@app.get("/health")
async def health():
    return {"status": "ok", "environment": settings.ENVIRONMENT}
