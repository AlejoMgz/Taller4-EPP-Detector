# Taller4-EPP-Detector

Verificador inteligente de **Elementos de Protección Personal (EPP)** en obra.
El usuario activa la cámara desde el navegador y el sistema comprueba, con visión
artificial, si se detectan **casco de seguridad** y **chaleco reflectivo**.

> **Aviso académico:** el sistema es una herramienta de apoyo visual. No
> certifica el cumplimiento de normas de seguridad laboral ni reemplaza una
> inspección humana.

- 🌐 **Repositorio:** <https://github.com/AlejoMgz/Taller4-EPP-Detector>
- 🚀 **Backend desplegado:** pendiente de elegir un host gratuito con al menos 1 GB de RAM (ver [`docs/despliegue.md`](docs/despliegue.md)).
- 🖥️ **Frontend desplegado:** pendiente de publicar; el commit 4 ya está en `feature/epp-frontend` (ver [`docs/despliegue.md`](docs/despliegue.md)).

---

## 1. Descripción del problema

En las obras de construcción, verificar que cada trabajador use casco y chaleco
reflectivo se hace normalmente de forma manual. Es una tarea repetitiva, difícil
de cubrir en todos los frentes y dependiente del criterio de quien observa.

## 2. Objetivo general

Construir una aplicación web que use un modelo preentrenado de detección de
objetos para identificar casco y chaleco reflectivo en imágenes capturadas desde
la cámara, y que presente el resultado de forma clara como apoyo a la inspección
de seguridad.

## 3. Objetivos específicos

1. Integrar un modelo YOLOv8 preentrenado de EPP y ejecutarlo en CPU.
2. Exponer una API REST documentada con FastAPI y Swagger.
3. Capturar fotogramas desde la cámara del navegador y enviarlos al backend.
4. Dibujar las detecciones sobre un `<canvas>` y mostrar el estado de cumplimiento.
5. Llevar estadísticas básicas de la sesión (verificaciones, cumplimiento e infracciones).
6. Documentar el contrato de API, el despliegue y el trabajo de cada integrante.
7. Preparar el sistema para ejecutarse en local y desplegarse en un host gratuito con al menos 1 GB de RAM.

## 4. Tecnologías

| Capa | Tecnología |
|---|---|
| Backend | Python 3.11, FastAPI, Uvicorn, Pydantic v2 |
| Visión artificial | Ultralytics YOLOv8, PyTorch (CPU), OpenCV, Pillow, NumPy |
| Frontend | Django 5.2, HTML5, CSS3, Bootstrap 5, JavaScript |
| Cámara | `navigator.mediaDevices.getUserMedia()` + `<canvas>` |
| Pruebas | pytest, httpx, Django TestCase |
| Despliegue | Frontend en Render Free; backend en Modal Starter, Oracle Always Free o túnel Cloudflare (ver [`docs/despliegue.md`](docs/despliegue.md)) |
| Control de versiones | Git + GitHub (ramas por integrante y Pull Requests) |

## 5. Arquitectura

```text
┌──────────────────────────────┐        HTTP/JSON        ┌───────────────────────────┐
│  Navegador (Django + JS)     │  ───────────────────▶   │  FastAPI (CPU)            │
│  · cámara getUserMedia       │   multipart/form-data   │  · valida la imagen       │
│  · canvas + cajas            │   POST /api/v1/epp/...  │  · YOLOv8 (una carga)     │
│  · panel de estadísticas     │  ◀───────────────────   │  · reglas de cumplimiento │
└──────────────────────────────┘        JSON             └───────────────────────────┘
             │                                                     │
             └──────────── GET /api/v1/epp/stats ──────────────────┘
```

El frontend **no ejecuta el modelo**: solo captura imágenes y dibuja resultados.
El backend es el único que carga los pesos y ejecuta la inferencia.

Detalle completo en [`docs/arquitectura.md`](docs/arquitectura.md).

## 6. Estructura de carpetas

```text
Taller4-EPP-Detector/
├── backend/
│   ├── app/
│   │   ├── main.py              # App FastAPI, CORS, manejadores de error
│   │   ├── config.py            # Configuración por variables de entorno
│   │   ├── api/routes/          # Routers (salud, EPP)
│   │   ├── models/              # Carga única del modelo YOLO
│   │   ├── schemas/             # Modelos Pydantic del contrato
│   │   └── services/            # Inferencia, cumplimiento y estadísticas
│   ├── scripts/download_model.py
│   ├── tests/
│   ├── requirements.txt
│   ├── requirements-dev.txt
│   ├── Dockerfile
│   └── .env.example
├── frontend/
│   ├── manage.py
│   ├── config/                  # settings, urls, wsgi
│   ├── detector/                # vista, rutas y pruebas
│   ├── templates/detector/      # HTML
│   ├── static/                  # CSS y JS
│   ├── requirements.txt
│   └── .env.example
├── docs/
│   ├── arquitectura.md
│   ├── contrato_api.md
│   ├── endpoints.md
│   ├── modelo_ia.md
│   ├── guia_frontend.md
│   ├── guia_backend.md
│   ├── guia_lider.md
│   ├── despliegue.md
│   ├── plan_entrega.md
│   ├── ejemplos/
│   └── evidencias/              # Inferencias reales (JSON + imágenes anotadas)
├── render.yaml                  # frontend Django en Render Free
├── modal_app.py                 # backend FastAPI en Modal (opcional)
├── requirements.txt             # conveniencia (backend + frontend)
├── .gitignore
└── README.md
```

## 7. Instalación local

Requisitos: **Python 3.11**, Git y conexión a internet (para descargar los pesos
del modelo la primera vez).

Se recomienda **un entorno virtual por servicio**.

### Backend

```powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
python scripts\download_model.py
```

> Si PowerShell bloquea la activación:
> `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`

### Frontend

```powershell
cd frontend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 8. Variables de entorno

Cada servicio lee su `.env` (no se versiona):

```powershell
cd backend
Copy-Item .env.example .env
notepad .env

cd ..\frontend
Copy-Item .env.example .env
notepad .env
```

| Variable | Servicio | Para qué sirve |
|---|---|---|
| `ENVIRONMENT` | backend | `development` / `production` |
| `CORS_ORIGINS` | backend | Orígenes permitidos (coma). En producción solo el frontend |
| `MODEL_REPO_ID` / `MODEL_FILENAME` | backend | Origen y nombre de los pesos |
| `MODEL_PATH` | backend | Ruta local de `best.pt` |
| `MODEL_CONFIDENCE` | backend | Umbral mínimo de confianza |
| `MODEL_UNCERTAIN_CONFIDENCE` | backend | Umbral para marcar resultado incierto |
| `MODEL_IOU`, `MODEL_IMG_SIZE`, `MODEL_DEVICE` | backend | Parámetros de inferencia |
| `MAX_UPLOAD_MB`, `MAX_IMAGE_SIDE` | backend | Límites de la imagen recibida |
| `DJANGO_SECRET_KEY`, `DJANGO_DEBUG` | frontend | Seguridad de Django |
| `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS` | frontend | Dominios permitidos |
| `EPP_API_URL` | frontend | URL del backend FastAPI |

Nunca subas `.env` ni credenciales al repositorio.

## 9. Ejecución del backend

Desde `backend`:

```powershell
uvicorn app.main:app --reload --port 8000
```

- API: <http://localhost:8000>
- Swagger: <http://localhost:8000/docs>
- Healthcheck: <http://localhost:8000/health>

## 10. Ejecución del frontend

Desde `frontend` (con el backend ya corriendo):

```powershell
python manage.py runserver 8001
```

Abre <http://localhost:8001>.

> Se usa el puerto **8001** para no chocar con FastAPI (8000).

## 11. Endpoints disponibles

| Método | Ruta | Estado | Descripción |
|---|---|---|---|
| `GET` | `/health` | ✅ implementado | Estado del servicio y del modelo |
| `GET` | `/health/ready` | ✅ implementado | Disponibilidad para inferencia |
| `POST` | `/api/v1/epp/detect` | ✅ implementado | Detecta EPP en una imagen |
| `GET` | `/api/v1/epp/stats` | ✅ implementado | Estadísticas de la sesión |

El contrato obligatorio (campos, tipos, errores y CORS) está en
[`docs/contrato_api.md`](docs/contrato_api.md). Ejemplos en
[`docs/endpoints.md`](docs/endpoints.md).

## 12. Modelo preentrenado utilizado

**Modelo principal del proyecto:** `killuminati1/construction-ppe-yolov8`
(YOLOv8, `best.pt`, licencia Apache-2.0 en la tarjeta del modelo).

Clases relevantes: `Hard_hat`, `Vest`, `Worker`, `No-Helmet`, `No-Vest`, entre otras.

El modelo de referencia inicial, `keremberke/yolov8n-protective-equipment-detection`,
**no detecta chaleco reflectivo** (sus clases son `glove`, `goggles`, `helmet`,
`mask`, `no_glove`, `no_goggles`, `no_helmet`, `no_mask`, `no_shoes`, `shoes`).
Por eso se documentó el cambio a un modelo que sí incluye `Vest` y `Worker`.
El análisis completo, la licencia y las limitaciones están en
[`docs/modelo_ia.md`](docs/modelo_ia.md).

Los pesos **no se versionan**. Se descargan con:

```powershell
cd backend
python scripts\download_model.py
```

## 13. Limitaciones

1. **Asociación persona–EPP:** la asignación de casco/chaleco a cada trabajador se
   hace por contención de la caja del EPP dentro de la caja de la persona. Puede
   fallar con personas muy juntas, oclusiones o planos muy abiertos.
2. **Sin persona detectada no hay veredicto:** si el modelo no detecta una persona,
   el resultado es **incierto**, nunca "cumple".
3. **Precisión del modelo:** es un modelo de terceros con métricas declaradas por
   su autor; no fue entrenado ni validado por el equipo en obras reales.
4. **Iluminación y distancia:** la detección baja con poca luz, reflejos o personas
   muy lejanas.
5. **Estadísticas en memoria:** se reinician al reiniciar el backend. No hay base
   de datos ni historial.
6. **Uso académico:** no es un sistema de certificación de seguridad laboral.

## 14. Integrantes

| Rol | Integrante | Rama |
|---|---|---|
| Líder, backend/IA, integración y despliegue | Alejandro Mesa Gutiérrez | `feature/epp-backend` → PR a `main` |
| Frontend, cámara y UX | Farid Daniel Cotera Higuita | `feature/epp-frontend` → PR a `main` |

## 15. Enlaces

- Repositorio: <https://github.com/AlejoMgz/Taller4-EPP-Detector>
- Backend desplegado: **pendiente**. Render Free (512 MB) no alcanza para PyTorch + YOLO; las alternativas evaluadas están en [`docs/despliegue.md`](docs/despliegue.md).
- Frontend desplegado: **pendiente** de publicar; el commit 4 ya está en `feature/epp-frontend` y la integración local está verificada (ver [`docs/evidencias/integracion_frontend.md`](docs/evidencias/integracion_frontend.md)).

## 16. Evidencia de los cuatro commits reglamentarios

| # | Mensaje | Responsable | Rama | Estado |
|---|---|---|---|---|
| 1 | `feat(setup): estructura base del proyecto django y fastapi con configuracion de despliegue` | Alejandro | `main` | ✅ |
| 2 | `feat(ai-core): integracion de modelo preentrenado y logica de procesamiento de imagen` | Alejandro | `feature/epp-backend` | ✅ (push) |
| 3 | `feat(api): implementacion de endpoints rest y documentacion detallada en swagger` | Alejandro | `feature/epp-backend` | ✅ (push) |
| 4 | `feat(ui-cam): interfaz grafica en django con captura de camara web y consumo de api` | Farid | `feature/epp-frontend` | ✅ integrado (PR #1) |

Los hashes se verifican con `git log --oneline --all` al cerrar la Etapa 6.
El PR #1 integró el frontend en `feature/epp-backend`; después esa rama se
fusionó a `main` con el PR del backend.

## 17. Documentación del proyecto

| Documento | Contenido |
|---|---|
| [`docs/contrato_api.md`](docs/contrato_api.md) | Contrato obligatorio entre frontend y backend |
| [`docs/arquitectura.md`](docs/arquitectura.md) | Decisiones técnicas y flujo de datos |
| [`docs/modelo_ia.md`](docs/modelo_ia.md) | Modelo, clases, licencia y validación |
| [`docs/endpoints.md`](docs/endpoints.md) | Ejemplos de peticiones y respuestas |
| [`docs/guia_frontend.md`](docs/guia_frontend.md) | Guía de frontend y cámara |
| [`docs/guia_backend.md`](docs/guia_backend.md) | Guía de backend, IA y API |
| [`docs/guia_lider.md`](docs/guia_lider.md) | Guía del líder |
| [`docs/despliegue.md`](docs/despliegue.md) | Alternativas gratuitas, variables y verificación |
| [`docs/evidencias/integracion_frontend.md`](docs/evidencias/integracion_frontend.md) | Prueba local del flujo cámara → API → UI |
| [`docs/plan_entrega.md`](docs/plan_entrega.md) | Etapas, ramas y los cuatro commits |

## 18. Licencia y uso

Proyecto académico (ADSO, Ficha 3494620). El código se comparte con fines
educativos. El modelo de IA conserva la licencia de su autor (ver
`docs/modelo_ia.md`); Ultralytics YOLO se distribuye bajo AGPL-3.0.
