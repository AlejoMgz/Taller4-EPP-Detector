"""Validación del modelo y prototipo de la lógica de cumplimiento (Etapa 1).

Este script NO forma parte de la API: es una herramienta de verificación usada
por el líder para comprobar que los pesos descargados funcionan en CPU y que la
regla de asociación persona–EPP descrita en docs/contrato_api.md produce
resultados coherentes sobre imágenes reales.

Uso (desde la raíz del repositorio):

    .venv\Scripts\python backend\scripts\validate_model.py

Salidas en docs/evidencias/:
    resultado_*.json   respuesta con la estructura del contrato
    anotado_*.jpg      imagen con las cajas dibujadas
"""

from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path

import cv2
import numpy as np
import psutil
from PIL import Image, ImageOps
from ultralytics import YOLO

REPO_ROOT = Path(__file__).resolve().parents[2]
MODEL_PATH = REPO_ROOT / "backend" / "models" / "best.pt"
EVIDENCE_DIR = REPO_ROOT / "docs" / "evidencias"

CONF = 0.35
UNCERTAIN_CONF = 0.55
IOU = 0.45
IMG_SIZE = 640
MAX_SIDE = 1920

REQUIRED = ("helmet", "vest")

RAW_TO_CANONICAL = {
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

ABSENCE_OF = {
    "no_helmet": "helmet",
    "no_vest": "vest",
    "no_gloves": "gloves",
    "no_goggles": "goggles",
    "no_mask": "mask",
    "no_shoes": "shoes",
    "no_ear_protection": "ear_protection",
}


def load_image(path: Path) -> tuple[Image.Image, tuple[int, int]]:
    with Image.open(path) as img:
        img = ImageOps.exif_transpose(img).convert("RGB")
        width, height = img.size
        if max(width, height) > MAX_SIDE:
            scale = MAX_SIDE / max(width, height)
            img = img.resize((round(width * scale), round(height * scale)), Image.Resampling.LANCZOS)
        return img.copy(), img.size


def center(box: list[int]) -> tuple[float, float]:
    return ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2)


def contains(outer: list[int], point: tuple[float, float], tolerance: float = 0.05) -> bool:
    w = outer[2] - outer[0]
    h = outer[3] - outer[1]
    return (
        outer[0] - w * tolerance <= point[0] <= outer[2] + w * tolerance
        and outer[1] - h * tolerance <= point[1] <= outer[3] + h * tolerance
    )


def area(box: list[int]) -> int:
    return max(0, box[2] - box[0]) * max(0, box[3] - box[1])


def map_detections(result) -> list[dict]:
    detections = []
    if result.boxes is None:
        return detections
    names = result.names
    for box in result.boxes:
        raw = names[int(box.cls.item())]
        canonical = RAW_TO_CANONICAL.get(raw)
        if canonical is None:
            continue
        confidence = round(float(box.conf.item()), 4)
        if confidence < CONF:
            continue
        bbox = [int(round(v)) for v in box.xyxy[0].tolist()]
        detections.append(
            {
                "label": canonical,
                "raw_label": raw,
                "bbox": bbox,
                "confidence": confidence,
                "person_id": None,
            }
        )
    return detections


def evaluate(detections: list[dict]) -> tuple[str, list[str], list[dict], list[dict]]:
    persons = []
    for index, det in enumerate(detections):
        if det["label"] == "person":
            persons.append(
                {
                    "person_id": len(persons) + 1,
                    "bbox": det["bbox"],
                    "confidence": det["confidence"],
                    "index": index,
                    "missing": [],
                    "status": "uncertain",
                    "color": "yellow",
                    "helmet_confidence": None,
                    "vest_confidence": None,
                }
            )

    # Asignación: para cada EPP, la persona más pequeña que contiene su centro.
    ordered_persons = sorted(persons, key=lambda p: area(p["bbox"]))
    for det in detections:
        if det["label"] == "person":
            continue
        point = center(det["bbox"])
        for person in ordered_persons:
            if contains(person["bbox"], point):
                det["person_id"] = person["person_id"]
                break

    assigned: dict[int, list[dict]] = {}
    for det in detections:
        if det["person_id"] is not None:
            assigned.setdefault(det["person_id"], []).append(det)

    for person in persons:
        mine = assigned.get(person["person_id"], [])
        absent = {ABSENCE_OF[d["label"]] for d in mine if d["label"] in ABSENCE_OF}
        conflict = False
        for item in REQUIRED:
            present = [d for d in mine if d["label"] == item]
            if item in absent and present:
                conflict = True
                continue
            if item in absent or not present:
                person["missing"].append(item)
                continue
            best = max(d["confidence"] for d in present)
            person[f"{item}_confidence"] = round(best, 4)

        if conflict:
            person["status"] = "uncertain"
        elif person["missing"]:
            person["status"] = "non_compliant"
        elif any(
            (person[f"{item}_confidence"] or 0) < UNCERTAIN_CONF for item in REQUIRED
        ):
            person["status"] = "uncertain"
        else:
            person["status"] = "compliant"

        person["color"] = {
            "compliant": "green",
            "non_compliant": "red",
            "uncertain": "yellow",
        }[person["status"]]

    # Color de cada detección.
    person_status = {p["person_id"]: p["status"] for p in persons}
    for det in detections:
        if det["label"] == "person":
            det["color"] = person_status.get(det["person_id"], "yellow")
        elif det["label"] in ABSENCE_OF:
            det["color"] = "red"
        else:
            det["color"] = "green" if det["confidence"] >= UNCERTAIN_CONF else "yellow"

    if persons:
        statuses = [p["status"] for p in persons]
        if "non_compliant" in statuses:
            global_status = "non_compliant"
        elif all(s == "compliant" for s in statuses):
            global_status = "compliant"
        else:
            global_status = "uncertain"
        missing = sorted({m for p in persons for m in p["missing"]}, key=REQUIRED.index)
    else:
        global_status = "uncertain"
        image_level = {d["label"] for d in detections}
        missing = [item for item in REQUIRED if item not in image_level]

    for person in persons:
        person.pop("index", None)

    return global_status, missing, persons, detections


def message_for(status: str, missing: list[str], persons: list[dict]) -> str:
    if not persons:
        return "No se pudo identificar una persona; el resultado es incierto."
    if status == "compliant":
        return "La persona detectada cuenta con casco y chaleco reflectivo."
    if status == "uncertain":
        return "Detecciones con baja confianza o contradictorias; se requiere revisión manual."
    if set(missing) == {"helmet", "vest"}:
        return "No se detectaron el casco ni el chaleco reflectivo."
    if missing == ["helmet"]:
        return "No se detectó el casco de seguridad."
    if missing == ["vest"]:
        return "No se detectó el chaleco reflectivo."
    return "No se detectaron todos los elementos requeridos."


def main() -> int:
    if not MODEL_PATH.is_file():
        raise SystemExit(f"No existe el modelo: {MODEL_PATH}")

    print(f"Cargando modelo: {MODEL_PATH}")
    model = YOLO(str(MODEL_PATH))
    print("Clases:", model.names)

    images = sorted(EVIDENCE_DIR.glob("entrada_*.jpg"))
    if not images:
        raise SystemExit("No hay imágenes de entrada en docs/evidencias/")

    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    summary = []

    for path in images:
        image, (width, height) = load_image(path)
        started = time.perf_counter()
        result = model.predict(
            source=np.array(image)[:, :, ::-1],
            imgsz=IMG_SIZE,
            conf=CONF,
            iou=IOU,
            device="cpu",
            max_det=100,
            verbose=False,
        )[0]
        inference_ms = int((time.perf_counter() - started) * 1000)

        detections = map_detections(result)
        status, missing, persons, detections = evaluate(detections)

        payload = {
            "compliant": status == "compliant",
            "status": status,
            "missing": missing,
            "detections": detections,
            "persons": persons,
            "message": message_for(status, missing, persons),
            "processed_at": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
            "image": {"width": width, "height": height},
            "model": {
                "name": "killuminati1/construction-ppe-yolov8",
                "device": "cpu",
                "inference_ms": inference_ms,
            },
        }

        out_json = EVIDENCE_DIR / f"resultado_{path.stem.removeprefix('entrada_')}.json"
        out_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

        annotated = result.plot(labels=True, conf=True)
        cv2.imwrite(str(EVIDENCE_DIR / f"anotado_{path.stem.removeprefix('entrada_')}.jpg"), annotated)

        summary.append(
            {
                "imagen": path.name,
                "status": status,
                "missing": missing,
                "personas": len(persons),
                "detecciones": len(detections),
                "inferencia_ms": inference_ms,
                "clases": sorted({d["raw_label"] for d in detections}),
            }
        )

        print(f"\n=== {path.name}")
        print(f"  estado={status} faltantes={missing} personas={len(persons)} ms={inference_ms}")
        for det in detections:
            print(
                f"  - {det['raw_label']:<20} conf={det['confidence']:.3f} "
                f"color={det['color']:<6} person={det['person_id']} bbox={det['bbox']}"
            )

    print("\n=== RESUMEN ===")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"\nRAM del proceso: {psutil.Process().memory_info().rss / 1e6:.0f} MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
