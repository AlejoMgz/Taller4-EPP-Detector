"""Rutas HTTP de la API v1."""

from fastapi import APIRouter

from app.api.routes import epp, health
from app.config import settings

api_router = APIRouter()
api_router.include_router(health.router, tags=["salud"])
api_router.include_router(epp.router, prefix=settings.api_v1_prefix, tags=["epp"])

__all__ = ["api_router"]
