from __future__ import annotations

import logging
import sys
from typing import Any, Dict

from fastapi import FastAPI
from loguru import logger
from starlette.middleware.cors import CORSMiddleware

from app.api import chat, upload
from app.config import settings


def setup_logging() -> None:
    """
    Configure Loguru to play nicely with the standard logging system so that
    logs are emitted in a CloudWatch-friendly JSON format.
    """

    class InterceptHandler(logging.Handler):
        def emit(self, record: logging.LogRecord) -> None:  # pragma: no cover - glue code
            level = record.levelname
            logger_opt = logger.opt(depth=6, exception=record.exc_info)
            logger_opt.log(level, record.getMessage())

    logging.basicConfig(handlers=[InterceptHandler()], level=settings.log_level)
    logger.remove()
    logger.add(
        sys.stdout,
        level=settings.log_level,
        serialize=True,  # JSON output for CloudWatch Logs
        backtrace=False,
        diagnose=False,
    )


def create_app() -> FastAPI:
    """Application factory used by both local and Lambda deployments."""

    setup_logging()

    app = FastAPI(title=settings.app_name)

    # Basic CORS policy; tighten for production.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Register routers.
    app.include_router(chat.router)
    app.include_router(upload.router)

    @app.get("/health", tags=["health"])
    async def health() -> Dict[str, Any]:
        """Simple health check endpoint."""

        return {
            "status": "ok",
            "environment": settings.environment,
            "region": settings.aws_region,
        }

    return app


app = create_app()

