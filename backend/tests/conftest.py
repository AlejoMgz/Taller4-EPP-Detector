"""Fixtures compartidas de las pruebas del backend."""

from __future__ import annotations

import os

import pytest
from fastapi.testclient import TestClient

# Debe definirse antes de importar la app para que la configuración lo lea.
os.environ.setdefault("ENVIRONMENT", "test")

from app.main import app  # noqa: E402


@pytest.fixture()
def client() -> TestClient:
    with TestClient(app) as test_client:
        yield test_client
