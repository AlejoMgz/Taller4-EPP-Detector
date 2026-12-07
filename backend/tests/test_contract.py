"""Pruebas del contrato de la API de EPP.

Se activan automáticamente cuando se agregan los endpoints de la Etapa 3
(commit 3). Mientras no existan, se marcan como omitidas: no se simula que
hayan pasado.
"""

from __future__ import annotations

import io
from datetime import datetime

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.main import app

ROUTES = {getattr(route, "path", "") for route in app.routes}
DETECT_PATH = "/api/v1/epp/detect"
STATS_PATH = "/api/v1/epp/stats"

pytestmark = pytest.mark.skipif(
    DETECT_PATH not in ROUTES or STATS_PATH not in ROUTES,
    reason="Endpoints /api/v1/epp/* pendientes (Etapa 3)",
)

REQUIRED_DETECTION_KEYS = {"label", "bbox", "confidence", "color"}


def _png_bytes() -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (96, 96), color=(240, 240, 240)).save(buffer, format="PNG")
    return buffer.getvalue()


def test_detect_sin_archivo_devuelve_422(client: TestClient) -> None:
    response = client.post(DETECT_PATH)

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "validation_error"


def test_detect_rechaza_archivo_que_no_es_imagen(client: TestClient) -> None:
    response = client.post(
        DETECT_PATH,
        files={"file": ("nota.txt", b"esto no es una imagen", "text/plain")},
    )

    assert response.status_code in {400, 415, 422}
    assert response.json()["detail"]["code"] in {"invalid_image", "validation_error"}


def test_detect_cumple_el_contrato(client: TestClient) -> None:
    response = client.post(
        DETECT_PATH,
        files={"file": ("foto.png", _png_bytes(), "image/png")},
    )

    assert response.status_code == 200
    data = response.json()

    assert isinstance(data["compliant"], bool)
    assert data["status"] in {"compliant", "non_compliant", "uncertain"}
    assert isinstance(data["missing"], list)
    assert set(data["missing"]).issubset({"helmet", "vest"})
    assert isinstance(data["detections"], list)
    assert data["message"]
    assert data["processed_at"]
    datetime.fromisoformat(data["processed_at"].replace("Z", "+00:00"))

    for detection in data["detections"]:
        assert REQUIRED_DETECTION_KEYS.issubset(detection)
        assert len(detection["bbox"]) == 4
        assert all(isinstance(value, int) for value in detection["bbox"])
        assert detection["color"] in {"green", "red", "yellow"}
        assert 0.0 <= float(detection["confidence"]) <= 1.0


def test_stats_cumple_el_contrato(client: TestClient) -> None:
    # Se hace al menos una verificación para que las estadísticas tengan datos.
    client.post(DETECT_PATH, files={"file": ("foto.png", _png_bytes(), "image/png")})

    response = client.get(STATS_PATH)
    assert response.status_code == 200
    data = response.json()

    assert data["total_checks"] >= 1
    assert data["compliant_checks"] >= 0
    assert data["non_compliant_checks"] >= 0
    assert data["uncertain_checks"] >= 0
    assert 0.0 <= data["compliance_rate"] <= 100.0
    assert set(data["missing_counts"]).issuperset({"helmet", "vest"})
    assert data["total_checks"] == (
        data["compliant_checks"] + data["non_compliant_checks"] + data["uncertain_checks"]
    )
