"""Esquemas Pydantic de la API de EPP (contrato v1.0.0)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, Field, field_serializer

Status = Literal["compliant", "non_compliant", "uncertain"]
Color = Literal["green", "red", "yellow"]


def _iso_z(value: datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).replace(microsecond=0).isoformat().replace(
        "+00:00", "Z"
    )


class ImageSize(BaseModel):
    width: int = Field(ge=1, examples=[1280])
    height: int = Field(ge=1, examples=[720])


class ModelInfo(BaseModel):
    name: str = Field(examples=["killuminati1/construction-ppe-yolov8"])
    device: str = Field(examples=["cpu"])
    inference_ms: int = Field(ge=0, examples=[412])


class Detection(BaseModel):
    label: str = Field(examples=["vest"])
    raw_label: str = Field(examples=["Vest"])
    bbox: tuple[int, int, int, int] = Field(examples=[[120, 80, 210, 300]])
    confidence: float = Field(ge=0.0, le=1.0, examples=[0.89])
    color: Color = Field(examples=["green"])
    person_id: int | None = Field(default=None, examples=[1])


class Person(BaseModel):
    person_id: int = Field(ge=1, examples=[1])
    bbox: tuple[int, int, int, int] = Field(examples=[[100, 60, 260, 340]])
    has_helmet: bool = Field(examples=[True])
    has_vest: bool = Field(examples=[True])
    missing: list[str] = Field(examples=[[]])
    status: Status = Field(examples=["compliant"])
    color: Color = Field(examples=["green"])
    confidence: float = Field(ge=0.0, le=1.0, examples=[0.91])
    helmet_confidence: float | None = Field(default=None, examples=[0.93])
    vest_confidence: float | None = Field(default=None, examples=[0.89])


class DetectionResponse(BaseModel):
    compliant: bool = Field(examples=[False])
    status: Status = Field(examples=["non_compliant"])
    missing: list[str] = Field(examples=[["helmet"]])
    detections: list[Detection]
    persons: list[Person]
    message: str = Field(examples=["No se detectó el casco de seguridad."])
    processed_at: datetime
    image: ImageSize
    model: ModelInfo

    @field_serializer("processed_at")
    def _serialize_processed_at(self, value: datetime) -> str:
        return _iso_z(value)

    model_config = {
        "json_schema_extra": {
            "example": {
                "compliant": False,
                "status": "non_compliant",
                "missing": ["helmet"],
                "detections": [
                    {
                        "label": "vest",
                        "raw_label": "Vest",
                        "bbox": [120, 80, 210, 300],
                        "confidence": 0.89,
                        "color": "green",
                        "person_id": 1,
                    }
                ],
                "persons": [
                    {
                        "person_id": 1,
                        "bbox": [100, 60, 260, 340],
                        "has_helmet": False,
                        "has_vest": True,
                        "missing": ["helmet"],
                        "status": "non_compliant",
                        "color": "red",
                        "confidence": 0.91,
                        "helmet_confidence": None,
                        "vest_confidence": 0.89,
                    }
                ],
                "message": "No se detectó el casco de seguridad.",
                "processed_at": "2026-12-07T15:04:05Z",
                "image": {"width": 1280, "height": 720},
                "model": {
                    "name": "killuminati1/construction-ppe-yolov8",
                    "device": "cpu",
                    "inference_ms": 412,
                },
            }
        }
    }


class StatsResponse(BaseModel):
    total_checks: int = Field(ge=0, examples=[12])
    compliant_checks: int = Field(ge=0, examples=[7])
    non_compliant_checks: int = Field(ge=0, examples=[4])
    uncertain_checks: int = Field(ge=0, examples=[1])
    compliance_rate: float = Field(ge=0.0, le=100.0, examples=[58.3])
    missing_counts: dict[str, int] = Field(examples=[{"helmet": 3, "vest": 2}])
    session_started_at: datetime
    updated_at: datetime

    @field_serializer("session_started_at", "updated_at")
    def _serialize_dates(self, value: datetime) -> str:
        return _iso_z(value)

    model_config = {
        "json_schema_extra": {
            "example": {
                "total_checks": 12,
                "compliant_checks": 7,
                "non_compliant_checks": 4,
                "uncertain_checks": 1,
                "compliance_rate": 58.3,
                "missing_counts": {"helmet": 3, "vest": 2},
                "session_started_at": "2026-12-07T14:00:00Z",
                "updated_at": "2026-12-07T15:04:05Z",
            }
        }
    }


class ErrorDetail(BaseModel):
    code: str = Field(examples=["invalid_image"])
    message: str = Field(examples=["El archivo no es una imagen válida."])


class ErrorResponse(BaseModel):
    detail: ErrorDetail
