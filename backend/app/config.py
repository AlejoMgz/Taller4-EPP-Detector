"""Configuración central del backend.

Todas las variables se leen del entorno o de ``backend/.env`` (ver
``.env.example``). Ningún valor sensible debe quedar escrito en el código.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Parámetros de ejecución del servicio FastAPI."""

    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # --- Aplicación -----------------------------------------------------
    app_name: str = "Verificador Inteligente de EPP"
    app_version: str = "0.1.0"
    environment: str = "development"
    log_level: str = "INFO"

    # --- API ------------------------------------------------------------
    api_v1_prefix: str = "/api/v1"

    # Orígenes permitidos por CORS, separados por coma. En producción debe
    # contener únicamente el dominio del frontend (nunca "*").
    cors_origins: str = "http://localhost:8001,http://127.0.0.1:8001"

    # --- Modelo ---------------------------------------------------------
    model_repo_id: str = "killuminati1/construction-ppe-yolov8"
    model_filename: str = "best.pt"
    model_path: str = str(BACKEND_DIR / "models" / "best.pt")
    model_confidence: float = Field(default=0.35, ge=0.01, le=0.99)
    model_uncertain_confidence: float = Field(default=0.55, ge=0.01, le=0.99)
    model_iou: float = Field(default=0.45, ge=0.01, le=0.99)
    model_img_size: int = Field(default=640, ge=320, le=1280)
    model_device: str = "cpu"

    # --- Imágenes -------------------------------------------------------
    max_upload_mb: float = Field(default=5.0, gt=0, le=25)
    max_image_side: int = Field(default=1920, ge=320, le=4096)

    # --- Frontend (solo informativo para /health y la documentación) -----
    frontend_url: str = "http://localhost:8001"

    @field_validator("environment")
    @classmethod
    def _valid_environment(cls, value: str) -> str:
        allowed = {"development", "production", "test"}
        normalized = value.strip().lower()
        if normalized not in allowed:
            raise ValueError(f"environment debe ser uno de {sorted(allowed)}")
        return normalized

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @property
    def allowed_origins(self) -> list[str]:
        """Convierte la cadena de CORS en una lista limpia de orígenes."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def model_file(self) -> Path:
        path = Path(self.model_path).expanduser()
        if not path.is_absolute():
            path = BACKEND_DIR / path
        return path.resolve()

    @property
    def max_upload_bytes(self) -> int:
        return int(self.max_upload_mb * 1024 * 1024)


@lru_cache
def get_settings() -> Settings:
    """Devuelve una única instancia de configuración por proceso."""
    return Settings()


settings = get_settings()
