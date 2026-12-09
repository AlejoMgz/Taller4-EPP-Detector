# Despliegue — alternativas gratuitas (2026)

**Estado real:** el proyecto **no está desplegado** todavía. No hay URLs públicas
verificadas. Este documento reúne las opciones gratuitas que se revisaron y los
pasos exactos para publicar cuando haya una cuenta disponible.

**Requisito técnico que manda:** el backend carga PyTorch + YOLOv8 y necesita
**al menos 1 GB de RAM** (la prueba local usa ~0,5 GB solo para el modelo; el
servidor completo ronda 0,8–1,2 GB). El frontend Django es liviano y sí cabe en
**512 MB**.

**HTTPS es obligatorio para la cámara:** `getUserMedia()` solo funciona en
`localhost` o en un origen `https://`. Un host que solo dé HTTP no sirve para
probar la cámara desde otro equipo.

---

## 1. Comparación de opciones (verificada en diciembre de 2026)

| Opción | Backend YOLO | Frontend Django | Tarjeta | Costo real | Observación |
|---|---|---|---|---|---|
| **Render Free** | ❌ 512 MB, se queda sin memoria | ✅ 512 MB, HTTPS | No para el plan Free | $0 | El servicio Free se duerme por inactividad |
| **Modal Starter** | ✅ CPU, 2 GB, escala a cero | ✅ también puede servir ASGI | **Sí** (método de pago) | $0 dentro de los **30 USD/mes** de crédito | Ideal para el backend; arranque en frío |
| **Hugging Face Spaces** | ❌ Docker/Gradio exige plan PRO | ❌ | Sí (PRO) | Desde ~9 USD/mes | Los Spaces estáticos sí son gratis, pero Django no es estático |
| **Koyeb** | ✅ | ✅ | Sí | Ya no tiene plan gratis; Pro 29 USD/mes + cómputo | Descartado por costo |
| **Northflank Sandbox** | ✅ 1 GB | ✅ | **Sí** (verificación antiabuso) | Hasta 20 USD/mes de recursos | “Always on”, pero exige método de pago |
| **Oracle Cloud Always Free** | ✅ ARM/AMD según capacidad | ✅ | Sí, solo para verificar | $0 si no se sale de la capa gratuita | Más pasos: VM, Docker, TLS y dominio |
| **Cloudflare Quick Tunnel** | ✅ mientras el PC esté encendido | ✅ | No | $0 | URL temporal `*.trycloudflare.com`; no es hosting permanente |

**Conclusión honesta:** no existe un hosting **permanente, sin tarjeta y con
RAM suficiente** para PyTorch. Las dos alternativas reales son:

- **A. Modal + Render Free** si puedes registrar una tarjeta **solo para
  verificar** y mantener el consumo dentro de los 30 USD mensuales.
- **B. Túneles Cloudflare** si no puedes usar ninguna tarjeta; sirve para la
  demostración, pero depende de tu computador.

---

## 2. Opción A — Backend en Modal + frontend en Render Free

### 2.1 Backend en Modal

1. Instala el cliente y autentica:

   ```powershell
   pip install modal
   modal setup
   ```

2. En el panel de Modal, configura un **presupuesto de 30 USD** para que el
   servicio se detenga antes de generar cobros.

3. Desde la raíz del repositorio, despliega:

   ```powershell
   $env:EPP_FRONTEND_URL = "http://localhost:8001"   # se cambia luego por la URL real
   modal deploy modal_app.py
   ```

4. Modal imprime una URL parecida a
   `https://<workspace>--epp-detector-api-api.modal.run`. Verifícala:

   ```powershell
   curl https://<tu-url-modal>/health
   curl https://<tu-url-modal>/health/ready
   curl https://<tu-url-modal>/docs
   ```

5. El archivo [`modal_app.py`](../modal_app.py) construye la imagen, descarga
   `best.pt` durante el build y expone la misma app FastAPI. No cambia el
   código del backend.

> **Arranque en frío:** si nadie usó el servicio, la primera petición puede
> tardar 10–30 s (descarga de imagen en caché + carga del modelo). Después queda
> caliente ~3 minutos y responde en menos de 1 s. El frontend usa
> `EPP_API_TIMEOUT_MS=45000` para tolerarlo.

### 2.2 Frontend en Render Free

1. Render → **New +** → **Web Service** → conecta el repositorio.
2. Configura:

   | Campo | Valor |
   |---|---|
   | Root Directory | `frontend` |
   | Runtime | Python 3 |
   | Build Command | `pip install -r requirements.txt && python manage.py collectstatic --noinput` |
   | Start Command | `gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 2 --timeout 60` |
   | Instance Type | Free |

3. Variables de entorno:

   | Variable | Valor |
   |---|---|
   | `PYTHON_VERSION` | `3.11.9` |
   | `DJANGO_DEBUG` | `False` |
   | `DJANGO_SECRET_KEY` | valor largo y aleatorio (o “Generate”) |
   | `DJANGO_ALLOWED_HOSTS` | `<tu-frontend>.onrender.com` (sin `https://`) |
   | `DJANGO_CSRF_TRUSTED_ORIGINS` | `https://<tu-frontend>.onrender.com` |
   | `EPP_API_URL` | `https://<tu-url-modal>` (sin barra final) |
   | `EPP_API_TIMEOUT_MS` | `45000` |

4. Cuando Render termine, vuelve a desplegar el backend con el origen exacto:

   ```powershell
   $env:EPP_FRONTEND_URL = "https://<tu-frontend>.onrender.com"
   modal deploy modal_app.py
   ```

5. Abre la URL del frontend, activa la cámara y verifica que no haya errores de
   CORS en la consola del navegador.

> Render Free se duerme tras ~15 minutos sin tráfico. La primera visita puede
> tardar ~50 s; es normal. El plan Free no requiere tarjeta.

---

## 3. Opción B — Demostración pública sin tarjeta (túneles Cloudflare)

Esta opción no es un hosting permanente: publica tu equipo mientras esté
encendido. Es la única que no pide tarjeta ni cuenta.

1. Instala Cloudflare Tunnel:

   ```powershell
   winget install --id Cloudflare.cloudflared
   ```

   Cierra y abre la terminal para que `cloudflared` quede en el `PATH`.

2. Arranca backend y frontend en local (con los valores por defecto):

   ```powershell
   # Terminal 1
   cd backend
   ..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000

   # Terminal 2
   cd frontend
   ..\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8001
   ```

3. Abre dos túneles y anota las URLs que imprime cada uno:

   ```powershell
   # Terminal 3
   cloudflared tunnel --url http://localhost:8000

   # Terminal 4
   cloudflared tunnel --url http://localhost:8001
   ```

4. Detén los servidores de las terminales 1 y 2 y vuelve a arrancarlos con las
   URLs reales de los túneles:

   ```powershell
   # Terminal 1
   cd backend
   $env:CORS_ORIGINS = "https://<frontend>.trycloudflare.com"
   ..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000

   # Terminal 2
   cd frontend
   $env:EPP_API_URL = "https://<backend>.trycloudflare.com"
   $env:DJANGO_ALLOWED_HOSTS = "*"
   $env:DJANGO_DEBUG = "True"
   ..\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8001
   ```

5. Abre la URL `https://<frontend>.trycloudflare.com` y prueba la cámara.

> Las URLs cambian cada vez que reinicias los túneles. No las publiques en el
> README como si fueran definitivas. Al terminar, cierra las cuatro terminales.

---

## 4. Opción C — Oracle Cloud Always Free (permanente, requiere tarjeta)

Oracle ofrece una capa **Always Free** con una VM ARM (Ampere) y almacenamiento;
no cobra si te mantienes dentro de los límites. La tarjeta se usa para verificar
la identidad, no para un cobro mensual. Es la opción permanente más económica,
pero implica administrar un servidor:

1. Crear una VM Ubuntu en la capa Always Free (ARM Ampere A1 si hay capacidad).
2. Abrir los puertos 80/443 en la Security List y en `ufw`.
3. Instalar Docker y Docker Compose.
4. Clonar el repositorio y ejecutar backend y frontend en contenedores.
5. Publicar con HTTPS (Caddy o Nginx + Let's Encrypt) y un dominio o subdominio
   gratuito.

No se detalla aquí porque depende de la capacidad disponible en tu región y de
los pasos de la consola de Oracle. Si eliges esta opción, se puede preparar un
`docker-compose.yml` y una configuración de Caddy específicos.

---

## 5. Verificación del despliegue

```powershell
# Backend
curl https://<backend>/health
curl https://<backend>/health/ready
curl https://<backend>/docs
curl -X POST https://<backend>/api/v1/epp/detect -F "file=@docs/evidencias/entrada_02_via.jpg"
curl https://<backend>/api/v1/epp/stats

# Frontend
curl -I https://<frontend>/
curl https://<frontend>/healthz
```

Resultados esperados:

- `/health` → `200` con `"status": "ok"` y `"model_loaded": true`.
- `/health/ready` → `200` con `"ready": true`.
- `/docs` → Swagger con los dos endpoints de EPP.
- `detect` → `200` con `status`, `missing`, `detections`, `persons` y `model`.
- `/healthz` del frontend → `{"status": "ok"}`.

En el navegador: cámara encendida, una petición en vuelo, cajas alineadas y
colores verde/rojo/amarillo. Si falla CORS, revisa que `CORS_ORIGINS` tenga
**exactamente** el origen del frontend, sin barra final.

---

## 6. Variables de entorno

### Backend

| Variable | Ejemplo | Obligatoria |
|---|---|---|
| `ENVIRONMENT` | `production` | Sí |
| `CORS_ORIGINS` | `https://<frontend>` | Sí |
| `FRONTEND_URL` | `https://<frontend>` | Recomendada |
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
| `DJANGO_SECRET_KEY` | cadena larga y aleatoria | Sí |
| `DJANGO_ALLOWED_HOSTS` | `<frontend>.onrender.com` | Sí |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | `https://<frontend>.onrender.com` | Sí |
| `EPP_API_URL` | `https://<backend>` | Sí |
| `EPP_API_TIMEOUT_MS` | `45000` | No |

---

## 7. ¿Y Vercel?

**No se usa para este proyecto.** Vercel está orientado a funciones serverless
y sitios estáticos; no ejecuta un proceso WSGI persistente como
`gunicorn config.wsgi:application`. Tampoco es adecuado para PyTorch/YOLO por
RAM y tiempo de ejecución. La evaluación completa se mantiene en el historial
del proyecto; la decisión vigente es la de este documento.

---

## 8. Problemas frecuentes

| Síntoma | Causa | Solución |
|---|---|---|
| El backend muere al arrancar en Render Free | RAM insuficiente (512 MB) | Usar Modal/Oracle o un plan de ≥1 GB |
| Primera petición tarda 10–30 s | Arranque en frío de Modal | Esperar; luego queda caliente 3 minutos |
| Primera visita al frontend tarda ~50 s | Render Free dormido | Esperar; es normal en el plan Free |
| `model_unavailable` | El modelo no se cargó | Revisar logs del build; confirmar `best.pt` |
| CORS bloqueado | Origen distinto o barra final | Ajustar `CORS_ORIGINS` y redesplegar |
| `DisallowedHost` | Falta el host en Django | Agregar el dominio sin `https://` |
| `CSRF verification failed` | Falta el origen confiable | Agregar `https://...` en `DJANGO_CSRF_TRUSTED_ORIGINS` |
| La cámara no enciende | La página no es HTTPS ni localhost | Usar HTTPS (Render/túnel) o abrir en localhost |
| `413` al subir | Imagen > 5 MB | Reducir calidad del JPEG en el frontend |
| La URL del túnel cambió | Quick Tunnel es temporal | Volver a configurar `EPP_API_URL` y `CORS_ORIGINS` |

---

## 9. Actualizar el README

Cuando una URL responda de verdad, reemplaza los “pendiente” de `README.md`
(secciones 0 y 15) por las URLs verificadas. **Solo** si responden `200`; si no,
se deja “pendiente” con el motivo. No se inventan enlaces ni capturas.
