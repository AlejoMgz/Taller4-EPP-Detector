"""Validación y preparación de las imágenes recibidas."""

from __future__ import annotations

import io
from dataclasses import dataclass

from PIL import Image, ImageOps, UnidentifiedImageError

from app.config import settings

ALLOWED_CONTENT_TYPES = {
    "image/jpeg": "JPEG",
    "image/jpg": "JPEG",
    "image/png": "PNG",
    "image/webp": "WEBP",
}


class ImageValidationError(Exception):
    """Error de validación con el código y estado HTTP del contrato."""

    def __init__(self, code: str, message: str, status_code: int) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


@dataclass
class PreparedImage:
    image: Image.Image
    width: int
    height: int


def prepare_image(data: bytes, content_type: str | None) -> PreparedImage:
    """Valida los bytes, corrige orientación EXIF y limita el tamaño.

    Las coordenadas que devuelva el modelo corresponden a la imagen devuelta
    aquí, no al archivo original.
    """

    normalized_type = (content_type or "").split(";")[0].strip().lower()
    if normalized_type not in ALLOWED_CONTENT_TYPES:
        raise ImageValidationError(
            "unsupported_media_type",
            "Formato no soportado. Usa JPEG, PNG o WEBP.",
            415,
        )

    if not data:
        raise ImageValidationError(
            "empty_file", "El archivo llegó vacío.", 400
        )

    if len(data) > settings.max_upload_bytes:
        raise ImageValidationError(
            "image_too_large",
            f"La imagen supera el límite de {settings.max_upload_mb:g} MB.",
            413,
        )

    try:
        with Image.open(io.BytesIO(data)) as raw:
            raw.load()
            image = ImageOps.exif_transpose(raw).convert("RGB")
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise ImageValidationError(
            "invalid_image",
            "El archivo no es una imagen válida.",
            400,
        ) from exc

    if max(image.size) > settings.max_image_side:
        image.thumbnail(
            (settings.max_image_side, settings.max_image_side),
            Image.Resampling.LANCZOS,
        )

    width, height = image.size
    if width < 1 or height < 1:
        raise ImageValidationError(
            "invalid_image", "La imagen no tiene dimensiones válidas.", 400
        )

    return PreparedImage(image=image, width=width, height=height)
