from __future__ import annotations

import logging
import os

from fastapi import FastAPI

from src.api.errors import register_error_handlers
from src.api.middleware.logging import RequestLoggingMiddleware
from src.api.routes.health import router as health_router
from src.api.routes.projects import router as projects_router


def create_app() -> FastAPI:
    logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))

    app = FastAPI(title=os.getenv("APP_NAME", "GameBudget Project Lifecycle API"))
    app.add_middleware(RequestLoggingMiddleware)
    register_error_handlers(app)

    app.include_router(health_router)
    app.include_router(projects_router)
    return app


app = create_app()
