# Guía de trabajo — Backend, IA y API

**Rama:** `feature/epp-backend`
**Commits obligatorios (en este orden):**

1. `feat(ai-core): integracion de modelo preentrenado y logica de procesamiento de imagen`
2. `feat(api): implementacion de endpoints rest y documentacion detallada en swagger`

**No modifiques** `frontend/`. El contrato con Farid está en
`docs/contrato_api.md` y **es obligatorio**.

---

## 0. Preparación (una sola vez)

```powershell
git clone https://github.com/AlejoMgz/Taller4-EPP-Detector.git
cd Taller4-EPP-Detector
git checkout feature/epp-backend

py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r backend\requirements-dev.txt
cd backend
Copy-Item .env.example .env
python scripts\download_model.py
```

Verifica el modelo antes de escribir código:

```powershell
python -c "from ultralytics import YOLO; m=YOLO('models/best.pt'); print(m.names)"
```

Debes ver `Worker`, `Hard_hat`, `Vest`, `No-Helmet`, `No-Vest` entre las clases.

---

## 1. Primer commit — núcleo de IA (Etapa 2)

Crea estos archivos **sin** tocar todavía los endpoints:

### `backend/app/models/epp_detector.py`

Requisitos:

- Clase `EPPDetector` que reciba la ruta del modelo.
- Cargar `YOLO(path)` **una sola vez** en `__init__`.
- Método `predict(image: PIL.Image | np.ndarray) -> list[Detection]`.
- `is_ready` como propiedad (`True` si el modelo cargó).
- Parámetros desde `settings` (`conf`, `iou`, `imgsz`, `device="cpu"`).
- Mapa de clases:

```python
RAW_TO_CANONICAL = {
    "Worker": "person",
    "Hard_hat": "helmet",
    "Vest": "vest",
    "No-Helmet": "no_helmet",
    "No-Vest": "no_vest",
    "Glove": "gloves", "No-Glove": "no_gloves",
    "Glass": "goggles", "No-Glass": "no_goggles",
    "Mask": "mask", "No-Mask": "no_mask",
    "Boots": "shoes", "No-Boots": "no_shoes",
    "Ear-Protection": "ear_protection",
    "No-Ear-Protection": "no_ear_protection",
}
```

- Ignorar `Circular_Saw`, `Fire_Extinguisher`, `Fire_prevention_Net`,
  `Welding_Equipment` (no se devuelven).
- Devolver `bbox` como **enteros** `[x1, y1, x2, y2]` de la imagen procesada.

### `backend/app/services/image_processor.py`

- Validar `content_type` ∈ `{image/jpeg, image/png, image/webp}`.
- Validar tamaño ≤ `settings.max_upload_bytes`.
- Decodificar con Pillow; si falla → error `invalid_image`.
- `ImageOps.exif_transpose` y convertir a RGB.
- Redimensionar si el lado mayor > `settings.max_image_side` (1920),
  conservando proporción.
- Devolver la imagen y sus dimensiones finales.

### `backend/app/services/compliance.py`

Implementa **exactamente** la sección 7 de `docs/contrato_api.md`:

1. Normalizar y filtrar por `MODEL_CONFIDENCE`.
2. Asignar cada EPP a la persona **más pequeña** que contiene su centro
   (tolerancia 5 %).
3. Conflictos `Vest` + `No-Vest` → `uncertain`.
4. Faltantes → `non_compliant`.
5. EPP con confianza < 0.55 → `uncertain`.
6. **Sin `Worker` → siempre `uncertain`**, nunca `compliant`.
7. Estado global y `missing` según la tabla del contrato.

> Ya existe una implementación de referencia **probada con inferencia real** en
> `backend/scripts/validate_model.py`. Puedes reutilizar y limpiar esa lógica;
> está validada contra las cuatro imágenes de `docs/evidencias/`.

### `backend/app/services/stats_store.py`

- Contadores en memoria, protegidos con `threading.Lock`.
- `register(status: str, missing: list[str])`.
- `snapshot() -> dict` con el esquema de la sección 5 del contrato.
- `missing_counts` **siempre** tiene `helmet` y `vest` (en 0 si no hay casos).
- `compliance_rate` redondeado a 1 decimal.

### `backend/app/schemas/epp.py`

Modelos Pydantic v2:

```python
class Detection(BaseModel):
    label: str
    raw_label: str
    bbox: tuple[int, int, int, int]
    confidence: float = Field(ge=0, le=1)
    color: Literal["green", "red", "yellow"]
    person_id: int | None = None

class Person(BaseModel):
    person_id: int
    bbox: tuple[int, int, int, int]
    has_helmet: bool
    has_vest: bool
    missing: list[str]
    status: Literal["compliant", "non_compliant", "uncertain"]
    color: Literal["green", "red", "yellow"]
    confidence: float = Field(ge=0, le=1)
    helmet_confidence: float | None = None
    vest_confidence: float | None = None

class DetectionResponse(BaseModel):
    compliant: bool
    status: Literal["compliant", "non_compliant", "uncertain"]
    missing: list[str]
    detections: list[Detection]
    persons: list[Person]
    message: str
    processed_at: datetime
    image: ImageSize
    model: ModelInfo
```

Configura `json_schema_extra` con ejemplos reales para Swagger.

### Conectar en `lifespan` (`backend/app/main.py`)

```python
from app.models.epp_detector import EPPDetector

@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.started_at = time.monotonic()
    try:
        app.state.epp_service = EPPDetector(settings.model_file)
    except Exception:
        logger.exception("No se pudo cargar el modelo")
        app.state.epp_service = None
    yield
```

**Commit 2:**

```powershell
git add backend/app/models backend/app/services backend/app/schemas backend/app/main.py
git commit -m "feat(ai-core): integracion de modelo preentrenado y logica de procesamiento de imagen"
git push origin feature/epp-backend
```

---

## 2. Segundo commit — endpoints y Swagger (Etapa 3)

### `backend/app/api/routes/epp.py`

```python
router = APIRouter(prefix="/epp", tags=["epp"])

@router.post("/detect", response_model=DetectionResponse, ...)
async def detect(file: UploadFile = File(...), request: Request = None): ...

@router.get("/stats", response_model=StatsResponse, ...)
async def stats(): ...
```

Reglas:

- Registrar el router con prefijo `/api/v1` en `main.py`
  (`app.include_router(epp.router, prefix=settings.api_v1_prefix)`).
- Inferencia en hilo aparte:
  ```python
  from fastapi.concurrency import run_in_threadpool
  detections = await run_in_threadpool(service.predict, image)
  ```
- Errores con `HTTPException` y `detail={"code": ..., "message": ...}`.
- Si `service is None` → `503 model_unavailable`.
- `processed_at` en UTC con sufijo `Z`.
- `model.inference_ms` medido con `time.perf_counter()`.

### Documentación Swagger (obligatoria)

Cada endpoint debe tener:

- `summary` corto en español.
- `description` con el paso a paso y una advertencia metodológica.
- `response_description`.
- `responses={400: ..., 413: ..., 415: ..., 503: ...}` con ejemplos.
- `openapi_extra` o `examples` en el `Body` para que Swagger muestre un archivo.

### Pruebas

```powershell
cd backend
python -m pytest -v
```

Los cuatro tests de `backend/tests/test_contract.py` dejan de omitirse cuando
los endpoints existen. **Deben pasar todos** (13 pruebas en total con el modelo
real; las que dependen de `best.pt` se omiten si el archivo no está).

Prueba manual:

```powershell
uvicorn app.main:app --reload --port 8000
# otra terminal
curl -X POST http://localhost:8000/api/v1/epp/detect -F "file=@../docs/evidencias/entrada_02_via.jpg"
curl http://localhost:8000/api/v1/epp/stats
```

**Commit 3:**

```powershell
git add backend/
git commit -m "feat(api): implementacion de endpoints rest y documentacion detallada en swagger"
git push origin feature/epp-backend
```

---

## 3. Checklist antes del Pull Request

- [ ] `python -m pytest -v` → 13 passed (0 skipped con `best.pt` presente).
- [ ] `GET /health` responde `status=ok` con el modelo cargado.
- [ ] `GET /health/ready` responde `200`.
- [ ] `POST /api/v1/epp/detect` con una imagen real devuelve los campos del contrato.
- [ ] `bbox` son enteros y caben dentro de `image.width/height`.
- [ ] `missing` solo contiene `helmet` / `vest`.
- [ ] Sin persona detectada → `uncertain` (probar con una foto sin personas).
- [ ] `GET /api/v1/epp/stats` cumple `total = compliant + non_compliant + uncertain`.
- [ ] El `OPTIONS` de CORS responde al origen `http://localhost:8001`.
- [ ] Swagger (`/docs`) muestra descripciones y errores.
- [ ] No subiste `models/best.pt`, `.env` ni `__pycache__/`.
- [ ] No tocaste `frontend/`.

Abre el Pull Request hacia `main` con:

- Qué implementaste.
- Cómo lo probaste (comandos y resultados).
- Captura de Swagger.
- **No fusiones.** El líder revisa y fusiona.

---

## 4. Errores comunes

| Síntoma | Causa probable | Solución |
|---|---|---|
| `ModuleNotFoundError: ultralytics` | Entorno sin instalar | `pip install -r requirements-dev.txt` |
| `torch` con CUDA de 2 GB | Se instaló el wheel por defecto | `pip install --index-url https://download.pytorch.org/whl/cpu torch torchvision` |
| Primera inferencia de 4–8 s | Calentamiento de PyTorch | Normal; las siguientes bajan a < 1 s |
| `model_unavailable` | `models/best.pt` no existe | `python scripts/download_model.py` |
| CORS bloqueado en el navegador | `CORS_ORIGINS` no incluye `http://localhost:8001` | Ajusta `backend/.env` |
| `422 validation_error` en `/detect` | El campo no se llama `file` | Usa exactamente `file` |
| Swagger sin ejemplos | Falta `json_schema_extra` | Agrega ejemplos a los esquemas |

---

## 5. Reglas de convivencia

- Un solo modelo cargado por proceso; no recargues pesos por petición.
- No inventes resultados de inferencia ni métricas. Si algo falla, se documenta.
- No cambies el contrato sin actualizar `docs/contrato_api.md` y avisar al líder.
- Commits pequeños y con mensaje claro; los dos mensajes reglamentarios son
  exactos, sin tildes, tal como aparecen arriba.
