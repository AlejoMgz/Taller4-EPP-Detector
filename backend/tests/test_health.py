"""Pruebas de los endpoints de salud."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_health_responde_200(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] in {"ok", "degraded"}
    assert isinstance(data["model_loaded"], bool)
    assert isinstance(data["model_file_present"], bool)
    assert data["version"]
    assert data["uptime_seconds"] >= 0


def test_readiness_refleja_el_estado_del_modelo(client: TestClient) -> None:
    response = client.get("/health/ready")
    data = response.json()

    if data["ready"]:
        assert response.status_code == 200
    else:
        assert response.status_code == 503


def test_raiz_y_documentacion_disponibles(client: TestClient) -> None:
    assert client.get("/").status_code == 200
    assert client.get("/docs").status_code == 200
    assert client.get("/openapi.json").status_code == 200


def test_cors_permite_el_frontend_local(client: TestClient) -> None:
    response = client.options(
        "/health",
        headers={
            "Origin": "http://localhost:8001",
            "Access-Control-Request-Method": "GET",
        },
    )

    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:8001"
