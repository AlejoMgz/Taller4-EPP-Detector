"""Pruebas unitarias de la lógica de cumplimiento (sin cargar el modelo)."""

from __future__ import annotations

from app.services.compliance import evaluate


def _detection(label: str, bbox: list[int], confidence: float = 0.9) -> dict:
    return {
        "label": label,
        "raw_label": label,
        "bbox": bbox,
        "confidence": confidence,
    }


def test_sin_persona_nunca_es_compliant() -> None:
    result = evaluate(
        [
            _detection("helmet", [10, 10, 30, 30]),
            _detection("vest", [30, 30, 60, 60]),
        ]
    )

    assert result["status"] == "uncertain"
    assert result["persons"] == []


def test_persona_con_casco_y_chaleco_es_compliant() -> None:
    result = evaluate(
        [
            _detection("person", [0, 0, 100, 100]),
            _detection("helmet", [10, 10, 30, 30]),
            _detection("vest", [30, 30, 60, 60]),
        ]
    )

    assert result["status"] == "compliant"
    assert result["missing"] == []
    assert result["persons"][0]["has_helmet"] is True
    assert result["persons"][0]["has_vest"] is True


def test_persona_sin_chaleco_es_non_compliant() -> None:
    result = evaluate(
        [
            _detection("person", [0, 0, 100, 100]),
            _detection("helmet", [10, 10, 30, 30]),
        ]
    )

    assert result["status"] == "non_compliant"
    assert result["missing"] == ["vest"]
    assert result["persons"][0]["missing"] == ["vest"]


def test_conflicto_entre_presencia_y_ausencia_es_uncertain() -> None:
    result = evaluate(
        [
            _detection("person", [0, 0, 100, 100]),
            _detection("helmet", [10, 10, 30, 30]),
            _detection("vest", [30, 30, 60, 60]),
            _detection("no_vest", [40, 40, 50, 50]),
        ]
    )

    assert result["status"] == "uncertain"
    assert result["persons"][0]["status"] == "uncertain"


def test_confianza_baja_es_uncertain() -> None:
    result = evaluate(
        [
            _detection("person", [0, 0, 100, 100]),
            _detection("helmet", [10, 10, 30, 30], confidence=0.45),
            _detection("vest", [30, 30, 60, 60], confidence=0.45),
        ]
    )

    assert result["status"] == "uncertain"
