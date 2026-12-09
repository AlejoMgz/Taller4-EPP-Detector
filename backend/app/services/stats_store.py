"""Contadores de la sesión, en memoria y protegidos por un lock."""

from __future__ import annotations

import threading
from datetime import datetime, timezone

VALID_STATUSES = ("compliant", "non_compliant", "uncertain")


def _now() -> datetime:
    return datetime.now(timezone.utc)


class StatsStore:
    """Estadísticas del proceso. Se reinician al reiniciar el servicio."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._started_at = _now()
        self._updated_at = self._started_at
        self._counts = {status: 0 for status in VALID_STATUSES}
        self._missing = {"helmet": 0, "vest": 0}

    def register(self, status: str, missing: list[str]) -> None:
        if status not in self._counts:
            return
        with self._lock:
            self._counts[status] += 1
            for item in missing:
                if item in self._missing:
                    self._missing[item] += 1
            self._updated_at = _now()

    @property
    def total(self) -> int:
        with self._lock:
            return sum(self._counts.values())

    def snapshot(self) -> dict:
        with self._lock:
            total = sum(self._counts.values())
            compliant = self._counts["compliant"]
            rate = round(compliant / total * 100, 1) if total else 0.0
            return {
                "total_checks": total,
                "compliant_checks": compliant,
                "non_compliant_checks": self._counts["non_compliant"],
                "uncertain_checks": self._counts["uncertain"],
                "compliance_rate": rate,
                "missing_counts": dict(self._missing),
                "session_started_at": self._started_at,
                "updated_at": self._updated_at,
            }
