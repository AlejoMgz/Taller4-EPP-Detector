"""Pruebas básicas del frontend (Etapa 1)."""

from __future__ import annotations

from django.test import SimpleTestCase


class FrontendBaseTests(SimpleTestCase):
    def test_pagina_principal_responde_200(self) -> None:
        response = self.client.get("/")

        assert response.status_code == 200
        self.assertContains(response, "Verificador Inteligente de EPP")
        self.assertContains(response, "epp-config")

    def test_healthz_responde_json(self) -> None:
        response = self.client.get("/healthz")

        assert response.status_code == 200
        assert response.json()["status"] == "ok"
