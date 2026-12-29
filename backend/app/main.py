"""FastAPI application entrypoint for SpamShield AI."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.app.config import settings
from backend.app.database.sqlite import SqliteHistoryRepository
from backend.app.routes import analytics, health, history, predict
from backend.app.services.classifier import SpamClassifierService
from backend.app.services.history_service import HistoryRepository

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("spamshield.api")


def create_app(history_repository: HistoryRepository | None = None) -> FastAPI:
    """Create and configure the FastAPI application instance."""

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        classifier = SpamClassifierService(
            model_path=settings.model_path,
            metrics_path=settings.metrics_path,
            dataset_summary_path=settings.dataset_summary_path,
            model_metadata_path=settings.model_metadata_path,
            project_root=settings.project_root,
        )
        try:
            classifier.load()
        except Exception:
            logger.exception("Failed to load SpamShield ML model on startup.")

        app.state.classifier = classifier
        app.state.history_repo = history_repository or SqliteHistoryRepository(
            db_path=settings.database_path,
            max_records=settings.max_history_records,
        )
        logger.info("SpamShield AI API initialized.")
        yield
        logger.info("SpamShield AI API shutting down.")

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "REST API for SpamShield AI — intelligent NLP and Machine Learning "
            "email spam classification with confidence scoring and analytics."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization"],
    )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled exception while serving %s %s", request.method, request.url.path)
        return JSONResponse(
            status_code=500,
            content={"detail": "An internal server error occurred. Please try again later."},
        )

    app.include_router(health.router, prefix="/api")
    app.include_router(predict.router, prefix="/api")
    app.include_router(analytics.router, prefix="/api")
    app.include_router(history.router, prefix="/api")

    return app


app = create_app()
