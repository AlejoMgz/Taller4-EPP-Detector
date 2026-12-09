"""Despliegue opcional del backend FastAPI en Modal (CPU).

Modal Starter incluye 30 USD de cómputo al mes y permite exponer una app ASGI
con URL pública. El servicio escala a cero cuando no se usa, así que una
demostración académica cabe de sobra en el crédito gratuito.

Requisitos:
    pip install modal
    modal setup

Despliegue (desde la raíz del repositorio):
    $env:EPP_FRONTEND_URL = "https://tu-frontend.onrender.com"
    modal deploy modal_app.py

La variable EPP_FRONTEND_URL se usa para CORS. Si todavía no tienes la URL del
frontend, puedes desplegar primero con el valor local y volver a desplegar
después de publicarlo.

Nota: Modal exige un método de pago en la cuenta, pero no cobra mientras el
consumo se mantenga dentro de los 30 USD mensuales incluidos. Configura un
presupuesto de 30 USD en el panel para evitar cargos accidentales.
"""

from __future__ import annotations

import os
from pathlib import Path

import modal

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / "backend"

FRONTEND_URL = os.getenv("EPP_FRONTEND_URL", "http://localhost:8001").rstrip("/")

image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("libgl1", "libglib2.0-0")
    .pip_install(
        "torch==2.15.0",
        "torchvision==0.29.2",
        index_url="https://download.pytorch.org/whl/cpu",
    )
    .pip_install_from_requirements(str(BACKEND / "requirements.txt"))
    # copy=True: los archivos deben existir durante el build para descargar el modelo.
    .add_local_dir(str(BACKEND / "app"), remote_path="/root/app", copy=True)
    .add_local_dir(str(BACKEND / "scripts"), remote_path="/root/scripts", copy=True)
    .run_commands("cd /root && python scripts/download_model.py")
)

app = modal.App("epp-detector-api", image=image)

runtime_secret = modal.Secret.from_dict(
    {
        "ENVIRONMENT": "production",
        "LOG_LEVEL": "INFO",
        "MODEL_DEVICE": "cpu",
        "CORS_ORIGINS": FRONTEND_URL,
        "FRONTEND_URL": FRONTEND_URL,
        "MODEL_CONFIDENCE": "0.35",
        "MODEL_UNCERTAIN_CONFIDENCE": "0.55",
        "MODEL_IOU": "0.45",
        "MODEL_IMG_SIZE": "640",
        "MAX_UPLOAD_MB": "5",
        "MAX_IMAGE_SIDE": "1920",
    }
)


@app.function(
    cpu=1.0,
    memory=2048,
    timeout=180,
    scaledown_window=180,
    secrets=[runtime_secret],
)
@modal.concurrent(max_inputs=5)
@modal.asgi_app()
def api():
    """Devuelve la misma app FastAPI que se ejecuta en local."""
    from app.main import app as fastapi_app

    return fastapi_app
