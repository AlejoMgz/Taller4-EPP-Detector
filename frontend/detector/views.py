"""Vistas del frontend.

La vista `index` entrega la configuración mínima que el JavaScript necesita
para hablar con FastAPI. La lógica de cámara, canvas y estadísticas se
implementa en la rama `feature/epp-frontend` (commit 4 - Farid).
"""

from __future__ import annotations

from django.conf import settings
from django.http import HttpRequest, JsonResponse
from django.shortcuts import render


def index(request: HttpRequest):
    epp_config = {
        "apiUrl": settings.EPP_API_URL,
        "timeoutMs": settings.EPP_API_TIMEOUT_MS,
    }
    return render(
        request,
        "detector/index.html",
        {
            "epp_api_url": settings.EPP_API_URL,
            "epp_config": epp_config,
        },
    )


def healthz(request: HttpRequest) -> JsonResponse:
    """Endpoint liviano para el healthcheck del frontend en Render."""
    return JsonResponse({"status": "ok", "service": "epp-detector-web"})
