"""Endpoints de salud (liveness y readiness)."""

from __future__ import annotations

import time
from typing import Any

from fastapi import APIRouter, Request, Response, status

from app.config import settings

router = APIRouter()


def _uptime_seconds(request: Request) -> float:
    started_at = getattr(request.app.state, "started_at", None)
    if started_at is None:
        return 0.0
    return round(max(0.0, time.monotonic() - started_at), 1)


def _model_loaded(request: Request) -> bool:
    """El servicio de inferencia expone ``is_ready`` en app.state."""
    service: Any = getattr(request.app.state, "epp_service", None)
    return bool(getattr(service, "is_ready", False))


@router.get(
    "/health",
    summary="Estado del servicio",
    description=(
        "Comprueba que el proceso FastAPI esté vivo. Devuelve `status=ok` "
        "cuando el modelo está cargado y `status=degraded` cuando el servidor "
        "responde pero el modelo aún no está disponible. Siempre responde 200 "
        "para no reiniciar el contenedor durante el arranque; usa "
        "`/health/ready` para saber si puede atender inferencias."
    ),
    responses={200: {"description": "Servicio consultado correctamente"}},
)
def health(request: Request) -> dict[str, Any]:
    model_loaded = _model_loaded(request)
    return {
        "status": "ok" if model_loaded else "degraded",
        "service": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
        "model_loaded": model_loaded,
        "model_file_present": settings.model_file.is_file(),
        "model_name": settings.model_repo_id,
        "device": settings.model_device,
        "uptime_seconds": _uptime_seconds(request),
    }


@router.get(
    "/health/ready",
    summary="Disponibilidad para inferencia",
    description=(
        "Devuelve 200 únicamente cuando el modelo está cargado y la API puede "
        "procesar imágenes. Se usa como readiness probe en el despliegue."
    ),
    responses={
        200: {"description": "Modelo cargado y listo"},
        503: {"description": "Modelo todavía no disponible"},
    },
)
def readiness(request: Request, response: Response) -> dict[str, Any]:
    model_loaded = _model_loaded(request)
    if not model_loaded:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return {
        "ready": model_loaded,
        "model_loaded": model_loaded,
        "model_file_present": settings.model_file.is_file(),
        "uptime_seconds": _uptime_seconds(request),
    }
