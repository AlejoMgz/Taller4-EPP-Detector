"""Lógica de cumplimiento de EPP.

Reglas (docs/contrato_api.md, sección 7):

1. Asociar cada EPP a la persona **más pequeña** que contenga su centro.
2. Un conflicto ``vest`` + ``no_vest`` (o casco) hace el resultado incierto.
3. Si el EPP asociado tiene confianza < ``MODEL_UNCERTAIN_CONFIDENCE``, incierto.
4. Si no se detecta ninguna persona, el resultado es **siempre** incierto: nunca
   se declara cumplimiento por ver un casco o un chaleco sueltos.
"""

from __future__ import annotations

from app.config import settings

REQUIRED: tuple[str, ...] = ("helmet", "vest")

ABSENCE_OF: dict[str, str] = {
    "no_helmet": "helmet",
    "no_vest": "vest",
    "no_gloves": "gloves",
    "no_goggles": "goggles",
    "no_mask": "mask",
    "no_shoes": "shoes",
    "no_ear_protection": "ear_protection",
}

STATUS_COLOR = {
    "compliant": "green",
    "non_compliant": "red",
    "uncertain": "yellow",
}

MESSAGES = {
    "compliant": "La persona detectada cuenta con casco y chaleco reflectivo.",
    "no_person": "No se pudo identificar una persona; el resultado es incierto.",
    "conflict": "Detecciones contradictorias; se requiere revisión manual.",
    "both_missing": "No se detectaron el casco ni el chaleco reflectivo.",
    "helmet_missing": "No se detectó el casco de seguridad.",
    "vest_missing": "No se detectó el chaleco reflectivo.",
    "low_confidence": "Detecciones con baja confianza; se requiere revisión manual.",
}


def _area(box: list[int]) -> int:
    return max(0, box[2] - box[0]) * max(0, box[3] - box[1])


def _center(box: list[int]) -> tuple[float, float]:
    return ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2)


def _contains(outer: list[int], point: tuple[float, float], tolerance: float = 0.05) -> bool:
    width = outer[2] - outer[0]
    height = outer[3] - outer[1]
    return (
        outer[0] - width * tolerance <= point[0] <= outer[2] + width * tolerance
        and outer[1] - height * tolerance <= point[1] <= outer[3] + height * tolerance
    )


def _message(status: str, missing: list[str], persons: list[dict], conflict: bool) -> str:
    if not persons:
        return MESSAGES["no_person"]
    if status == "compliant":
        return MESSAGES["compliant"]
    if status == "uncertain":
        return MESSAGES["conflict"] if conflict else MESSAGES["low_confidence"]
    if set(missing) == set(REQUIRED):
        return MESSAGES["both_missing"]
    if missing == ["helmet"]:
        return MESSAGES["helmet_missing"]
    if missing == ["vest"]:
        return MESSAGES["vest_missing"]
    return MESSAGES["both_missing"]


def evaluate(detections: list[dict]) -> dict:
    """Calcula estado, faltantes y personas a partir de las detecciones."""

    for detection in detections:
        detection["person_id"] = None
        detection["color"] = _detection_color(detection)

    persons: list[dict] = [
        {
            "person_id": index + 1,
            "bbox": detection["bbox"],
            "confidence": detection["confidence"],
            "has_helmet": False,
            "has_vest": False,
            "missing": [],
            "status": "uncertain",
            "color": "yellow",
            "helmet_confidence": None,
            "vest_confidence": None,
        }
        for index, detection in enumerate(d for d in detections if d["label"] == "person")
    ]

    ordered = sorted(persons, key=lambda person: _area(person["bbox"]))
    for detection in detections:
        if detection["label"] == "person":
            continue
        point = _center(detection["bbox"])
        for person in ordered:
            if _contains(person["bbox"], point):
                detection["person_id"] = person["person_id"]
                break

    by_person: dict[int, list[dict]] = {}
    for detection in detections:
        if detection["person_id"] is not None:
            by_person.setdefault(detection["person_id"], []).append(detection)

    any_conflict = False
    for person in persons:
        mine = by_person.get(person["person_id"], [])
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
            person[f"{item}_confidence"] = round(
                max(d["confidence"] for d in present), 4
            )
            person[f"has_{item}"] = True

        if conflict:
            person["status"] = "uncertain"
            any_conflict = True
        elif person["missing"]:
            person["status"] = "non_compliant"
        elif any(
            (person[f"{item}_confidence"] or 0) < settings.model_uncertain_confidence
            for item in REQUIRED
        ):
            person["status"] = "uncertain"
        else:
            person["status"] = "compliant"

        person["color"] = STATUS_COLOR[person["status"]]

    person_color = {p["person_id"]: p["color"] for p in persons}
    for detection in detections:
        if detection["label"] == "person":
            detection["color"] = person_color.get(detection["person_id"], "yellow")

    statuses = [person["status"] for person in persons]
    if not persons:
        status = "uncertain"
        present = {d["label"] for d in detections}
        missing = [item for item in REQUIRED if item not in present]
    else:
        if "non_compliant" in statuses:
            status = "non_compliant"
        elif all(value == "compliant" for value in statuses):
            status = "compliant"
        else:
            status = "uncertain"
        missing = [item for item in REQUIRED if any(item in p["missing"] for p in persons)]

    return {
        "status": status,
        "missing": missing,
        "persons": persons,
        "detections": detections,
        "message": _message(status, missing, persons, any_conflict),
    }


def _detection_color(detection: dict) -> str:
    label = detection["label"]
    if label == "person":
        return "yellow"  # se recalcula con el estado de la persona
    if label in ABSENCE_OF:
        return "red"
    if detection["confidence"] >= settings.model_uncertain_confidence:
        return "green"
    return "yellow"
