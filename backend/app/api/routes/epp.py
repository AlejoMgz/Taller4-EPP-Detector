"""Endpoints de detección de EPP y estadísticas de la sesión."""

from __future__ import annotations

import logging
import time
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, File, HTTPException, Request, UploadFile
from starlette.concurrency import run_in_threadpool

from app.config import settings
from app.schemas.epp import (
    DetectionResponse,
    ErrorResponse,
    ImageSize,
    ModelInfo,
    StatsResponse,
)
from app.services.compliance import evaluate
from app.services.image_processor import ImageValidationError, prepare_image

logger = logging.getLogger("epp.api")

router = APIRouter()


def _http_error(code: str, message: str, status_code: int) -> HTTPException:
    return HTTPException(
        status_code=status_code,
        detail={"code": code, "message": message},
    )


@router.post(
    "/epp/detect",
    response_model=DetectionResponse,
    summary="Detectar EPP en una imagen",
    description=(
        "Recibe una imagen JPEG, PNG o WEBP en el campo `file`, ejecuta el "
        "modelo en CPU y devuelve las detecciones junto con el estado de "
        "cumplimiento por persona. El resultado es `compliant` solo cuando se "
        "detecta al menos una persona con casco y chaleco reflectivo; si no se "
        "detecta una persona, el estado es `uncertain`. Es una herramienta de "
        "apoyo visual y no certifica el cumplimiento de normas de seguridad."
    ),
    responses={
        200: {"description": "Imagen procesada correctamente"},
        400: {"model": ErrorResponse, "description": "Archivo vacío o imagen inválida"},
        413: {"model": ErrorResponse, "description": "La imagen supera el límite de tamaño"},
        415: {"model": ErrorResponse, "description": "Formato de imagen no soportado"},
        422: {"model": ErrorResponse, "description": "Falta el campo `file` o está mal formado"},
        500: {"model": ErrorResponse, "description": "Fallo inesperado durante la inferencia"},
        503: {"model": ErrorResponse, "description": "El modelo todavía no está cargado"},
    },
)
async def detect(
    request: Request,
    file: UploadFile = File(..., description="Imagen JPEG, PNG o WEBP de hasta 5 MB"),
) -> DetectionResponse:
    data = await file.read()
    await file.close()

    try:
        prepared = prepare_image(data, file.content_type)
    except ImageValidationError as exc:
        raise _http_error(exc.code, exc.message, exc.status_code) from exc

    service: Any = getattr(request.app.state, "epp_service", None)
    if service is None or not getattr(service, "is_ready", False):
        raise _http_error(
            "model_unavailable",
            "El modelo de detección aún no está disponible. Intenta de nuevo en unos segundos.",
            503,
        )

    started = time.perf_counter()
    try:
        detections = await run_in_threadpool(service.predict, prepared.image)
    except Exception as exc:  # noqa: BLE001 - se traduce al sobre de error del contrato
        logger.exception("Fallo durante la inferencia de EPP")
        raise _http_error(
            "inference_error",
            "No se pudo procesar la imagen. Intenta con otra fotografía.",
            500,
        ) from exc
    inference_ms = max(0, int(round((time.perf_counter() - started) * 1000)))

    result = evaluate(detections)

    store: Any = getattr(request.app.state, "stats_store", None)
    if store is not None:
        store.register(result["status"], result["missing"])

    return DetectionResponse(
        compliant=result["status"] == "compliant",
        status=result["status"],
        missing=result["missing"],
        detections=result["detections"],
        persons=result["persons"],
        message=result["message"],
        processed_at=datetime.now(timezone.utc),
        image=ImageSize(width=prepared.width, height=prepared.height),
        model=ModelInfo(
            name=settings.model_repo_id,
            device=settings.model_device,
            inference_ms=inference_ms,
        ),
    )


@router.get(
    "/epp/stats",
    response_model=StatsResponse,
    summary="Estadísticas de la sesión",
    description=(
        "Devuelve los contadores acumulados desde el arranque del proceso. Se "
        "guardan en memoria: se reinician cuando el backend se reinicia."
    ),
    responses={
        200: {"description": "Contadores de la sesión"},
        503: {"model": ErrorResponse, "description": "Los contadores no están disponibles"},
    },
)
def stats(request: Request) -> StatsResponse:
    store: Any = getattr(request.app.state, "stats_store", None)
    if store is None:
        raise _http_error(
            "stats_unavailable",
            "Las estadísticas todavía no están disponibles.",
            503,
        )
    return StatsResponse(**store.snapshot())
