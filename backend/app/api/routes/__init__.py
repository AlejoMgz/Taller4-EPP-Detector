"""Rutas HTTP de la API v1."""

from fastapi import APIRouter

from app.api.routes import health

api_router = APIRouter()
api_router.include_router(health.router, tags=["salud"])

__all__ = ["api_router"]
