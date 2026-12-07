# Despliegue — Render y evaluación de Vercel

**Objetivo:** publicar el backend FastAPI y el frontend Django sin cambiar la
arquitectura local.

---

## 1. Resumen de la decisión

| Servicio | Host recomendado | Runtime | Motivo |
|---|---|---|---|
| Backend FastAPI + YOLOv8 | **Render** | Docker | Necesita Python 3.11, PyTorch y el modelo; Render soporta Docker y `$PORT` |
| Frontend Django | **Render** | Python | Es un servidor WSGI (gunicorn); Render lo ejecuta de forma nativa |
| Frontend Django en Vercel | ❌ **No compatible de forma nativa** | — | Vercel no ejecuta un proceso WSGI persistente (ver sección 6) |

Ambos servicios se definen en [`render.yaml`](../render.yaml).

---

## 2. Requisitos previos

1. Cuenta en <https://render.com> conectada a GitHub.
2. Repositorio `AlejoMgz/Taller4-EPP-Detector` con `main` actualizado.
3. Los cuatro commits reglamentarios ya integrados (Etapa 4).
4. Plan de pago (Starter o superior) para el backend por la RAM.

> **RAM:** el modelo + PyTorch usan **~0.5 GB** solo en la prueba de humo y
> **≥ 1 GB** con el servidor completo. El plan **Free (512 MB)** provoca
> *out of memory* al cargar el modelo.

---

## 3. Despliegue con Blueprint

1. Render → **New +** → **Blueprint**.
2. Autorizar GitHub y elegir `Taller4-EPP-Detector`.
3. Render detecta `render.yaml` y muestra dos servicios:
   - `epp-detector-api` (Docker, `backend/Dockerfile`)
   - `epp-detector-web` (Python, `rootDir: frontend`)
4. Pulsar **Apply**.
5. Completar las variables `sync: false` (el panel las marca en rojo):

### Backend (`epp-detector-api`)

| Variable | Valor |
|---|---|
| `CORS_ORIGINS` | `https://epp-detector-web.onrender.com` (tu URL real) |
| `FRONTEND_URL` | `https://epp-detector-web.onrender.com` |

### Frontend (`epp-detector-web`)

| Variable | Valor |
|---|---|
| `DJANGO_ALLOWED_HOSTS` | `epp-detector-web.onrender.com` |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | `https://epp-detector-web.onrender.com` |
| `EPP_API_URL` | `https://epp-detector-api.onrender.com` |

> `DJANGO_ALLOWED_HOSTS` va **sin** `https://` ni barra final.
> `EPP_API_URL` y `CORS_ORIGINS` van **con** `https://` y **sin** barra final.

6. Render construye y despliega. El backend tarda varios minutos porque descarga
   PyTorch y el modelo durante el build.

---

## 4. Verificación del despliegue

```bash
# Backend
curl https://epp-detector-api.onrender.com/health
curl -i https://epp-detector-api.onrender.com/health/ready
curl -X POST https://epp-detector-api.onrender.com/api/v1/epp/detect \
  -F "file=@docs/evidencias/entrada_02_via.jpg"
curl https://epp-detector-api.onrender.com/api/v1/epp/stats
```

- `/health` → `200` con `"status": "ok"`.
- `/health/ready` → `200` con `"ready": true`.
- Swagger: <https://epp-detector-api.onrender.com/docs>

```bash
# Frontend
curl -I https://epp-detector-web.onrender.com/
curl https://epp-detector-web.onrender.com/healthz
```

- `/` → `200` con el HTML.
- `/healthz` → `{"status": "ok"}`.

En el navegador: abrir la página del frontend, activar la cámara y comprobar que
las peticiones a la API **no** dan error de CORS. Si el navegador bloquea CORS:

1. Revisa que `CORS_ORIGINS` tenga exactamente el origen del frontend.
2. Redeploy del backend.
3. Vuelve a probar el preflight `OPTIONS`.

---

## 5. Variables de entorno completas

### Backend

| Variable | Ejemplo | Obligatoria |
|---|---|---|
| `ENVIRONMENT` | `production` | Sí |
| `CORS_ORIGINS` | `https://epp-detector-web.onrender.com` | Sí |
| `FRONTEND_URL` | `https://epp-detector-web.onrender.com` | Recomendada |
| `MODEL_REPO_ID` | `killuminati1/construction-ppe-yolov8` | Sí (build) |
| `MODEL_FILENAME` | `best.pt` | Sí (build) |
| `MODEL_CONFIDENCE` | `0.35` | No |
| `MODEL_UNCERTAIN_CONFIDENCE` | `0.55` | No |
| `MODEL_IOU` | `0.45` | No |
| `MODEL_IMG_SIZE` | `640` | No |
| `MODEL_DEVICE` | `cpu` | No |
| `MAX_UPLOAD_MB` | `5` | No |
| `MAX_IMAGE_SIDE` | `1920` | No |

### Frontend

| Variable | Ejemplo | Obligatoria |
|---|---|---|
| `DJANGO_DEBUG` | `False` | Sí |
| `DJANGO_SECRET_KEY` | generada por Render | Sí |
| `DJANGO_ALLOWED_HOSTS` | `epp-detector-web.onrender.com` | Sí |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | `https://epp-detector-web.onrender.com` | Sí |
| `EPP_API_URL` | `https://epp-detector-api.onrender.com` | Sí |
| `EPP_API_TIMEOUT_MS` | `20000` | No |

---

## 6. ¿Se puede desplegar Django en Vercel? (evaluación)

**Conclusión: no de forma nativa para este proyecto.**

Motivos técnicos:

1. **Vercel está orientado a funciones serverless** (`api/*.py`), no a un proceso
   WSGI/ASGI persistente como `gunicorn config.wsgi:application`.
2. Django necesita un servidor que atienda todas las rutas con un único
   `application`; en Vercel cada archivo de `api/` es una función independiente.
3. Los archivos estáticos (`/static/`) requieren configuración especial; Vercel
   no los sirve automáticamente desde Django.
4. Las **Web APIs de Vercel** (adaptadores no oficiales) existen, pero cambian
   con frecuencia y no son soporte oficial de Django.
5. El proyecto ya usa **Docker + Render** para el backend; meter Django en otro
   proveedor agrega CORS, dominios y variables duplicadas sin beneficio.

**Alternativas si se exigiera Vercel:**

- Reescribir el frontend como Next.js/React (fuera del alcance: el taller pide
  Django).
- Usar un adaptador comunitario WSGI para Vercel (frágil, no recomendado para
  una entrega académica).
- Mantener Django en Render y usar Vercel solo para el backend (tampoco aplica:
  FastAPI/YOLO necesita más RAM de la que da el plan serverless).

**Decisión documentada:** Render para ambos servicios.

---

## 7. Problemas frecuentes en Render

| Síntoma | Causa | Solución |
|---|---|---|
| El backend muere al arrancar | RAM insuficiente (plan Free) | Subir a Starter (2 GB) |
| `model_unavailable` tras deploy | Falló la descarga en el build | Revisar logs del Docker build; reintentar |
| CORS bloqueado | `CORS_ORIGINS` no coincide | Corregir y redeploy |
| `DisallowedHost` en Django | Falta el host en `DJANGO_ALLOWED_HOSTS` | Agregar el dominio sin `https://` |
| `CSRF verification failed` | Falta el origen en `DJANGO_CSRF_TRUSTED_ORIGINS` | Agregar `https://...` |
| El primer análisis tarda | Contenedor dormido / arranque en frío | Esperar; el plan Free duerme tras inactividad |
| `413` al subir | Imagen > 5 MB | Reducir calidad del JPEG en el frontend |

---

## 8. Actualizar el README con las URLs reales

Cuando el despliegue funcione, reemplaza los "pendiente" de
`README.md` (secciones 0 y 15) por las URLs verificadas. **Solo** si responden
`200`; si no, se deja "pendiente" con el motivo.
