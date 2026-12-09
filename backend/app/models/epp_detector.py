"""Envoltura del modelo YOLOv8 de EPP.

El modelo se carga **una sola vez** al iniciar el proceso. La inferencia se
ejecuta en CPU y se llama desde un hilo aparte para no bloquear el event loop.
"""

from __future__ import annotations

import logging
from pathlib import Path

import numpy as np
from PIL import Image

from app.config import settings

logger = logging.getLogger("epp.detector")

# Clases del modelo -> etiquetas canónicas del contrato.
RAW_TO_CANONICAL: dict[str, str] = {
    "Worker": "person",
    "Hard_hat": "helmet",
    "Vest": "vest",
    "No-Helmet": "no_helmet",
    "No-Vest": "no_vest",
    "Glove": "gloves",
    "No-Glove": "no_gloves",
    "Glass": "goggles",
    "No-Glass": "no_goggles",
    "Mask": "mask",
    "No-Mask": "no_mask",
    "Boots": "shoes",
    "No-Boots": "no_shoes",
    "Ear-Protection": "ear_protection",
    "No-Ear-Protection": "no_ear_protection",
}


class EPPDetector:
    """Carga los pesos y devuelve detecciones normalizadas."""

    def __init__(self, model_path: str | Path) -> None:
        from ultralytics import YOLO  # import diferido: solo al cargar el modelo

        resolved = Path(model_path)
        if not resolved.is_file():
            raise FileNotFoundError(f"No existe el archivo de pesos: {resolved}")

        self._model = YOLO(str(resolved))
        self._names: dict[int, str] = dict(self._model.names)
        logger.info(
            "Modelo cargado (%d clases) desde %s", len(self._names), resolved
        )

    @property
    def is_ready(self) -> bool:
        return self._model is not None

    @property
    def model_name(self) -> str:
        return settings.model_repo_id

    def predict(self, image: Image.Image) -> list[dict]:
        """Ejecuta la inferencia y devuelve detecciones del contrato.

        Cada elemento contiene ``label``, ``raw_label``, ``bbox`` (enteros) y
        ``confidence``. Las clases ajenas al veredicto se descartan.
        """

        source = np.asarray(image, dtype=np.uint8)[:, :, ::-1]  # RGB -> BGR
        result = self._model.predict(
            source=source,
            imgsz=settings.model_img_size,
            conf=settings.model_confidence,
            iou=settings.model_iou,
            device=settings.model_device,
            max_det=100,
            verbose=False,
        )[0]

        detections: list[dict] = []
        boxes = result.boxes
        if boxes is None:
            return detections

        for box in boxes:
            raw_label = self._names[int(box.cls.item())]
            label = RAW_TO_CANONICAL.get(raw_label)
            if label is None:
                continue
            confidence = round(float(box.conf.item()), 4)
            if confidence < settings.model_confidence:
                continue
            x1, y1, x2, y2 = (int(round(value)) for value in box.xyxy[0].tolist())
            detections.append(
                {
                    "label": label,
                    "raw_label": raw_label,
                    "bbox": [x1, y1, x2, y2],
                    "confidence": confidence,
                }
            )

        return detections
