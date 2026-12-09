"""Punto de entrada del backend FastAPI.

Arranque local:

    cd backend
    uvicorn app.main:app --reload --port 8000

Documentación interactiva: http://localhost:8000/docs
"""

from __future__ import annotations

import logging
import time
from contextlib import asynccontextmanager
from typing import Any, AsyncIterator

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.routes import api_router
from app.config import settings
from app.models import EPPDetector
from app.services.stats_store import StatsStore

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
logger = logging.getLogger("epp")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Carga el modelo una sola vez y prepara los contadores de la sesión."""
    app.state.started_at = time.monotonic()
    app.state.stats_store = StatsStore()
    app.state.epp_service = None

    logger.info(
        "Arrancando %s v%s (entorno=%s, modelo=%s)",
        settings.app_name,
        settings.app_version,
        settings.environment,
        settings.model_repo_id,
    )

    if settings.model_file.is_file():
        try:
            app.state.epp_service = EPPDetector(settings.model_file)
        except Exception:
            logger.exception(
                "No se pudo cargar el modelo desde %s", settings.model_file
            )
    else:
        logger.warning(
            "No se encontró el archivo de pesos en %s. "
            "Ejecuta: python scripts/download_model.py",
            settings.model_file,
        )

    yield
    logger.info("Deteniendo %s", settings.app_name)


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "API de apoyo visual para verificar el uso de elementos de "
            "protección personal (casco y chaleco reflectivo) en obra.\n\n"
            "**Aviso:** es una herramienta académica de asistencia visual; "
            "no certifica el cumplimiento de normas de seguridad laboral."
        ),
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", "Accept"],
        max_age=600,
    )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(
        _request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content=jsonable_encoder(
                {
                    "detail": {
                        "code": "validation_error",
                        "message": "La petición no cumple el contrato de la API.",
                        "errors": exc.errors(),
                    }
                }
            ),
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_error_handler(
        _request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        detail: Any = exc.detail
        if not (isinstance(detail, dict) and "code" in detail):
            detail = {"code": "http_error", "message": str(detail)}
        return JSONResponse(status_code=exc.status_code, content={"detail": detail})

    app.include_router(api_router)

    @app.get("/", tags=["raíz"], summary="Información del servicio")
    def root() -> dict[str, str]:
        return {
            "service": settings.app_name,
            "version": settings.app_version,
            "docs": "/docs",
            "health": "/health",
            "api": f"{settings.api_v1_prefix}/epp",
        }

    return app


app = create_app()
