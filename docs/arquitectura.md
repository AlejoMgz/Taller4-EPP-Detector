# Arquitectura del sistema

**Proyecto:** Taller4-EPP-Detector
**Versión:** 1.0 · **Fecha:** 2026-12-07

---

## 1. Vista general

El sistema se compone de dos servicios independientes que se comunican por HTTP:

```text
┌──────────────────────────────────────────────────────────────────────┐
│                        NAVEGADOR DEL USUARIO                         │
│                                                                      │
│  Django (HTML + Bootstrap 5)                                         │
│   └── detector/index.html                                            │
│        ├── <video>  ← getUserMedia()                                 │
│        ├── <canvas> ← dibuja video + cajas                           │
│        └── app.js   ← fetch() cada 1.5 s (una petición a la vez)     │
└───────────────────────────────┬──────────────────────────────────────┘
                                │  multipart/form-data · JSON
                                │  CORS: origen del frontend
┌───────────────────────────────▼──────────────────────────────────────┐
│                       FASTAPI  (1 worker, CPU)                       │
│                                                                      │
│  POST /api/v1/epp/detect                                             │
│   ├── validación (tipo, tamaño, decodificación)                      │
│   ├── preprocesado (EXIF, RGB, resize 1920)                          │
│   ├── EPPDetector (YOLOv8 cargado UNA vez en el lifespan)             │
│   ├── ComplianceEngine (asociación persona–EPP)                      │
│   └── respuesta JSON                                                 │
│                                                                      │
│  GET /api/v1/epp/stats  ← StatsStore en memoria                      │
│  GET /health · /health/ready                                         │
└──────────────────────────────────────────────────────────────────────┘
```

**El frontend no ejecuta IA.** Solo captura, envía y dibuja. Esto mantiene el
modelo en un único lugar, evita descargar 28 MB de pesos al navegador y permite
cambiar el modelo sin tocar la interfaz.

---

## 2. Componentes y responsabilidades

### Frontend (Django) — Farid

| Archivo | Responsabilidad |
|---|---|
| `frontend/detector/views.py` | Renderiza la página y entrega `epp_config` (URL de API, timeout) |
| `frontend/templates/detector/index.html` | Estructura de la interfaz |
| `frontend/static/css/styles.css` | Estilos propios |
| `frontend/static/js/app.js` | Cámara, captura, envío, canvas, estadísticas |
| `frontend/config/settings.py` | `EPP_API_URL`, estáticos, seguridad |

### Backend (FastAPI) — Alejandro

| Archivo | Responsabilidad |
|---|---|
| `backend/app/main.py` | App, CORS, manejadores de error, lifespan |
| `backend/app/config.py` | Variables de entorno tipadas |
| `backend/app/models/epp_detector.py` | Carga única del modelo y `predict()` |
| `backend/app/services/image_processor.py` | Validación, EXIF, RGB, resize |
| `backend/app/services/compliance.py` | Asociación persona–EPP y veredicto |
| `backend/app/services/stats_store.py` | Contadores en memoria (thread-safe) |
| `backend/app/schemas/epp.py` | Modelos Pydantic de entrada/salida |
| `backend/app/api/routes/epp.py` | Endpoints `/detect` y `/stats` |

### Integración — líder (Alejandro)

`docs/`, `README.md`, `render.yaml`, `backend/Dockerfile`, pruebas de contrato,
revisión de PR, despliegue y exposición.

---

## 3. Flujo de una verificación

1. El usuario pulsa **Activar cámara** → el navegador pide permiso.
2. El usuario pulsa **Iniciar análisis**.
3. Cada **1.5 s** el frontend:
   1. comprueba que no haya una petición en curso;
   2. dibuja el frame actual del `<video>` en un canvas oculto;
   3. lo exporta como JPEG (`canvas.toBlob`), calidad ~0.85;
   4. lo envía a `POST /api/v1/epp/detect` con `FormData`.
4. FastAPI valida, redimensiona e infiere en CPU.
5. El motor de cumplimiento asigna EPP a personas y calcula el veredicto.
6. El frontend recibe el JSON:
   - dibuja el frame en el canvas visible;
   - escala las cajas de `image.width/height` al tamaño del canvas;
   - pinta verde/rojo/amarillo y escribe `label` + confianza;
   - actualiza el panel de resultados.
7. Cada **10 s** (o tras cada N análisis) consulta `GET /api/v1/epp/stats` y
   actualiza las tarjetas.
8. **Detener análisis** cancela el temporizador y espera la petición en curso.
9. **Detener cámara** apaga los tracks de `MediaStream`.

---

## 4. Decisiones técnicas y justificación

| Decisión | Motivo |
|---|---|
| **Django solo como frontend** | El enunciado lo exige. Django renderiza HTML y sirve estáticos; no procesa imágenes ni guarda datos. |
| **FastAPI separado** | API tipada, Swagger automático y despliegue independiente del frontend. |
| **YOLOv8 + Ultralytics** | Modelo preentrenado, sin entrenamiento propio, ejecutable en CPU. |
| **Cambio de modelo** | El modelo de referencia no tiene clase `Vest`. Se usa `killuminati1/construction-ppe-yolov8`, que sí incluye `Vest`, `Worker`, `No-Vest` (ver `modelo_ia.md`). |
| **Pesos dentro de la imagen Docker** | Se descargan en el build, no en cada petición. Evita latencia y dependencia de red en runtime. |
| **Un solo worker** | Cada worker carga su propia copia del modelo (~1 GB RAM). El backend necesita un host con al menos 1 GB; Render Free (512 MB) no sirve. |
| **Inferencia en hilo aparte** | El endpoint es `async` y llama a `run_in_threadpool`; así el event loop sigue respondiendo `/health` y `/stats`. |
| **Estadísticas en memoria** | Requisito del taller. Se documenta que se reinician con el servicio. |
| **Sin base de datos ni login** | El alcance es un MVP académico; añadir usuarios no aporta al objetivo. |
| **Canvas en el cliente** | Evita enviar imágenes anotadas (más peso) y permite cambiar el estilo sin reentrenar. |
| **JPEG para los frames** | Menor peso que PNG y suficiente para inferencia. |
| **Una petición en vuelo** | Evita saturar CPU y acumular respuestas viejas. |

---

## 5. Rendimiento y límites

| Aspecto | Valor objetivo |
|---|---|
| Resolución de inferencia | `imgsz=640` |
| Dispositivo | CPU (`device="cpu"`) |
| Tiempo por frame (CPU moderna) | ~0.3–1.5 s |
| Intervalo de captura | 1.5 s (si la anterior terminó) |
| Tamaño máximo de subida | 5 MB |
| Lado mayor tras resize | 1920 px |
| Workers | 1 |
| RAM estimada del backend | ~0.8–1.2 GB con el modelo cargado |

> **Importante:** Render Free ofrece 512 MB de RAM, insuficiente para
> PyTorch + YOLO. Para el backend usa Modal (2 GB), Oracle Always Free o un
> túnel local; el frontend sí cabe en Render Free. Ver `despliegue.md`.

---

## 6. Seguridad y privacidad

- No se persisten imágenes: se procesan en memoria y se descartan.
- No se guardan datos personales ni se envía nada a terceros; el modelo se
  ejecuta localmente en el servidor.
- CORS restringido al dominio del frontend.
- Validación de tipo, tamaño y decodificación antes de tocar el modelo.
- Sin credenciales en el repositorio: todo por variables de entorno.
- Swagger es público (documentación académica); no expone datos.

---

## 7. Fuera de alcance (MVP)

- Historial persistente o reportes PDF.
- Autenticación y roles.
- Múltiples cámaras o streaming de video en tiempo real (WebSocket).
- Entrenamiento o *fine-tuning* del modelo.
- Certificación legal del cumplimiento.

---

## 8. Estructura de ramas

```text
main                     ← solo el líder fusiona (PR revisados)
├── feature/epp-backend  ← Alejandro: commits 2 y 3
└── feature/epp-frontend ← Farid: commit 4
```

Cada integrante trabaja **solo** en su rama y abre un Pull Request hacia `main`.
El líder revisa, prueba y fusiona.
