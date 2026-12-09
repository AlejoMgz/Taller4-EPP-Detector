# syntax=docker/dockerfile:1
# Backend FastAPI con YOLOv8 en CPU para cualquier host Docker con >= 1 GB de RAM.
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# OpenCV necesita estas librerías del sistema aunque se use la versión headless.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# 1) PyTorch CPU (evita wheels con CUDA de ~2 GB).
RUN pip install --index-url https://download.pytorch.org/whl/cpu torch torchvision

# 2) Dependencias del proyecto.
COPY requirements.txt ./requirements.txt
RUN pip install -r requirements.txt

# 3) Código y herramientas.
COPY app ./app
COPY scripts ./scripts

# 4) Pesos del modelo dentro de la imagen (no se descargan en cada petición).
RUN python scripts/download_model.py

EXPOSE 8000

# El host inyecta $PORT. En local se usa 8000 por defecto.
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
