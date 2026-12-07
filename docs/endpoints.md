# Ejemplos de la API

**Base local:** `http://localhost:8000`
**Swagger:** <http://localhost:8000/docs> · **ReDoc:** <http://localhost:8000/redoc>

> Los ejemplos de `POST /api/v1/epp/detect` y `GET /api/v1/epp/stats`
> describen el comportamiento **esperado** de la Etapa 3. El ejemplo de
> `detect` usa la estructura de un resultado **real** obtenido con
> `backend/scripts/validate_model.py` (ver `docs/evidencias/`), no una
> invención. Los endpoints de salud **sí** existen ya en la Etapa 1.

---

## 1. `GET /health`

```bash
curl http://localhost:8000/health
```

```json
{
  "status": "ok",
  "service": "Verificador Inteligente de EPP",
  "version": "0.1.0",
  "environment": "development",
  "model_loaded": true,
  "model_file_present": true,
  "model_name": "killuminati1/construction-ppe-yolov8",
  "device": "cpu",
  "uptime_seconds": 42.7
}
```

Si el modelo no está cargado, responde igualmente `200` con
`"status": "degraded"` y `"model_loaded": false`.

## 2. `GET /health/ready`

```bash
curl -i http://localhost:8000/health/ready
```

- `200` → `{"ready": true, "model_loaded": true, ...}`
- `503` → `{"ready": false, "model_loaded": false, ...}`

---

## 3. `POST /api/v1/epp/detect`

### Con `curl`

```bash
curl -X POST http://localhost:8000/api/v1/epp/detect \
  -F "file=@docs/evidencias/entrada_02_via.jpg"
```

### Con JavaScript (lo usa Farid)

```js
async function detectar(blob, apiUrl) {
  const form = new FormData();
  form.append("file", blob, "frame.jpg");

  const response = await fetch(`${apiUrl}/api/v1/epp/detect`, {
    method: "POST",
    body: form,
  });

  const data = await response.json();

  if (!response.ok) {
    // El error SIEMPRE trae { detail: { code, message } }
    throw new Error(data?.detail?.message ?? "Error al analizar la imagen");
  }

  return data;
}
```

### Respuesta real (caso `compliant`)

Este objeto corresponde a `docs/evidencias/resultado_02_via.json`, generado por
una inferencia real sobre una imagen CC BY-SA 4.0:

```json
{
  "compliant": true,
  "status": "compliant",
  "missing": [],
  "detections": [
    {
      "label": "vest",
      "raw_label": "Vest",
      "bbox": [572, 261, 737, 484],
      "confidence": 0.7742,
      "color": "green",
      "person_id": 1
    },
    {
      "label": "helmet",
      "raw_label": "Hard_hat",
      "bbox": [648, 142, 758, 220],
      "confidence": 0.6948,
      "color": "green",
      "person_id": 1
    }
  ],
  "persons": [
    {
      "person_id": 1,
      "bbox": [549, 132, 861, 815],
      "has_helmet": true,
      "has_vest": true,
      "missing": [],
      "status": "compliant",
      "color": "green",
      "confidence": 0.9,
      "helmet_confidence": 0.6948,
      "vest_confidence": 0.7742
    }
  ],
  "message": "La persona detectada cuenta con casco y chaleco reflectivo.",
  "processed_at": "2026-12-07T13:25:41Z",
  "image": { "width": 1280, "height": 897 },
  "model": {
    "name": "killuminati1/construction-ppe-yolov8",
    "device": "cpu",
    "inference_ms": 281
  }
}
```

### Respuesta real (caso `non_compliant`)

Corresponde a `docs/evidencias/resultado_01_obrero_casco.json` (imagen CC BY 2.0):

```json
{
  "compliant": false,
  "status": "non_compliant",
  "missing": ["vest"],
  "persons": [
    {
      "person_id": 1,
      "bbox": [103, 17, 1099, 847],
      "has_helmet": true,
      "has_vest": false,
      "missing": ["vest"],
      "status": "non_compliant",
      "color": "red",
      "confidence": 0.8765,
      "helmet_confidence": 0.7581,
      "vest_confidence": null
    }
  ],
  "message": "No se detectó el chaleco reflectivo.",
  "processed_at": "2026-12-07T13:25:16Z",
  "image": { "width": 1280, "height": 853 },
  "model": {
    "name": "killuminati1/construction-ppe-yolov8",
    "device": "cpu",
    "inference_ms": 4385
  }
}
```

> `inference_ms = 4385` es la primera inferencia (arranque en frío). Las
> siguientes en la misma sesión fueron de 281 a 448 ms.

### Errores de `detect`

```bash
# 1) Falta el campo file
curl -X POST http://localhost:8000/api/v1/epp/detect
```

```json
{
  "detail": {
    "code": "validation_error",
    "message": "La petición no cumple el contrato de la API.",
    "errors": [
      { "loc": ["body", "file"], "msg": "Field required", "type": "missing" }
    ]
  }
}
```

```bash
# 2) Archivo que no es imagen
curl -X POST http://localhost:8000/api/v1/epp/detect \
  -F "file=@README.md;type=image/png"
```

```json
{
  "detail": {
    "code": "invalid_image",
    "message": "El archivo no es una imagen válida."
  }
}
```

```json
// 3) Tipo no permitido
{
  "detail": {
    "code": "unsupported_media_type",
    "message": "Formato no soportado. Usa JPEG, PNG o WEBP."
  }
}
```

```json
// 4) Archivo mayor a 5 MB
{
  "detail": {
    "code": "image_too_large",
    "message": "La imagen supera el límite de 5 MB."
  }
}
```

```json
// 5) Modelo no cargado
{
  "detail": {
    "code": "model_unavailable",
    "message": "El modelo de detección no está disponible."
  }
}
```

---

## 4. `GET /api/v1/epp/stats`

```bash
curl http://localhost:8000/api/v1/epp/stats
```

```json
{
  "total_checks": 12,
  "compliant_checks": 7,
  "non_compliant_checks": 4,
  "uncertain_checks": 1,
  "compliance_rate": 58.3,
  "missing_counts": { "helmet": 3, "vest": 2 },
  "session_started_at": "2026-12-07T14:00:00Z",
  "updated_at": "2026-12-07T15:04:05Z"
}
```

En un backend recién arrancado y sin análisis:

```json
{
  "total_checks": 0,
  "compliant_checks": 0,
  "non_compliant_checks": 0,
  "uncertain_checks": 0,
  "compliance_rate": 0.0,
  "missing_counts": { "helmet": 0, "vest": 0 },
  "session_started_at": "2026-12-07T14:00:00Z",
  "updated_at": "2026-12-07T14:00:00Z"
}
```

---

## 5. Preflight CORS (navegador)

El frontend llama directamente a FastAPI, así que el navegador envía un
`OPTIONS` antes del `POST`. Comprobación manual:

```bash
curl -i -X OPTIONS http://localhost:8000/api/v1/epp/detect \
  -H "Origin: http://localhost:8001" \
  -H "Access-Control-Request-Method: POST" \
  -H "Access-Control-Request-Headers: content-type"
```

Debe responder `200` con:

```text
access-control-allow-origin: http://localhost:8001
access-control-allow-methods: GET, POST, OPTIONS
access-control-allow-headers: Content-Type, Accept
```

Si el origen no está en `CORS_ORIGINS`, **no** debe aparecer
`access-control-allow-origin`.

---

## 6. Prueba rápida con Python

```python
import requests

with open("docs/evidencias/entrada_02_via.jpg", "rb") as f:
    r = requests.post(
        "http://localhost:8000/api/v1/epp/detect",
        files={"file": ("foto.jpg", f, "image/jpeg")},
        timeout=30,
    )

print(r.status_code)
print(r.json())
```
