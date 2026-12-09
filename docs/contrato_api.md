# Contrato de API — v1.0.0

**Proyecto:** Taller4-EPP-Detector
**Estado:** congelado para la Etapa 2 (puede cambiar solo con el procedimiento de la sección 10)
**Backend:** FastAPI · **Frontend:** Django
**Integrantes:** Alejandro Mesa (backend/IA, integración) · Farid Cotera (frontend)

> Este documento es **obligatorio**. El frontend consume exactamente estas rutas
> y campos; el backend implementa exactamente estas rutas y campos. Si algo no
> está aquí, no forma parte del contrato.

---

## 1. Convenciones generales

| Convención | Valor |
|---|---|
| URL local del backend | `http://localhost:8000` |
| URL local del frontend | `http://localhost:8001` |
| Prefijo de la API | `/api/v1` |
| Formato de datos | JSON UTF-8 (`application/json`) |
| Subida de archivos | `multipart/form-data` |
| Fechas | ISO 8601 en UTC, con `Z` final. Ej.: `2026-12-07T15:04:05Z` |
| Booleanos | `true` / `false` (JSON nativo) |
| Decimales | Punto decimal (`0.89`), nunca coma |
| Idioma de `message` | Español |
| Etiquetas (`label`) | Inglés canónico en minúsculas (`helmet`, `vest`, `person`, `no_helmet`, ...) |

La traducción a español para la interfaz la hace el frontend (ver sección 6).

---

## 2. CORS (obligatorio)

El navegador llama a FastAPI **directamente**, sin proxy de Django. Por eso CORS
debe permitir el origen exacto del frontend.

**Desarrollo** (`backend/.env`):

```env
CORS_ORIGINS=http://localhost:8001,http://127.0.0.1:8001
```

**Producción** (el host que se elija para el frontend):

```env
CORS_ORIGINS=https://<dominio-del-frontend>
```

Reglas:

- `allow_credentials = false` (no se usan cookies en la API).
- `allow_methods = ["GET", "POST", "OPTIONS"]`.
- `allow_headers = ["Content-Type", "Accept"]`.
- **Prohibido** `allow_origins=["*"]` en producción.
- El preflight `OPTIONS` debe responder `200` con
  `Access-Control-Allow-Origin: <origen exacto>`.

---

## 3. Formato de error

Todos los errores usan el mismo sobre:

```json
{
  "detail": {
    "code": "invalid_image",
    "message": "El archivo no es una imagen válida.",
    "errors": []
  }
}
```

- `detail.code` es el campo que el frontend debe leer para decidir qué mostrar.
- `detail.message` es un texto en español apto para el usuario.
- `detail.errors` es opcional (solo errores de validación de Pydantic).

### Códigos de error

| HTTP | `code` | Cuándo ocurre |
|---|---|---|
| `422` | `validation_error` | Falta el campo `file`, el formulario está mal formado o un tipo no coincide |
| `400` | `empty_file` | El archivo llegó con 0 bytes |
| `415` | `unsupported_media_type` | El `Content-Type` no es `image/jpeg`, `image/png` o `image/webp` |
| `413` | `image_too_large` | Supera `MAX_UPLOAD_MB` (5 MB por defecto) |
| `400` | `invalid_image` | Los bytes no se pueden decodificar como imagen |
| `503` | `model_unavailable` | El modelo no está cargado |
| `500` | `inference_error` | Fallo inesperado durante la inferencia |

El frontend **nunca** debe asumir que un error trae `detail` como texto. Debe
leer `data.detail.code` y usar `data.detail.message` si existe.

---

## 4. `POST /api/v1/epp/detect`

Detecta EPP en una imagen y calcula el estado de cumplimiento.

### Petición

- `Content-Type: multipart/form-data`
- Campo obligatorio: **`file`** (nombre exacto, en minúsculas).

| Campo | Tipo | Obligatorio | Límite |
|---|---|---|---|
| `file` | archivo | Sí | JPEG/PNG/WEBP, ≤ 5 MB, lado mayor ≤ 1920 px tras redimensionar |

Ejemplo con `curl`:

```bash
curl -X POST http://localhost:8000/api/v1/epp/detect \
  -F "file=@foto.jpg"
```

Ejemplo con JavaScript (lo implementa Farid):

```js
const form = new FormData();
form.append("file", blob, "frame.jpg");
const response = await fetch(`${API_URL}/api/v1/epp/detect`, {
  method: "POST",
  body: form,
});
```

### Procesamiento exigido

1. Validar tamaño y tipo declarado.
2. Decodificar la imagen (Pillow/OpenCV). Si falla → `400 invalid_image`.
3. Aplicar orientación EXIF y convertir a RGB.
4. Redimensionar si el lado mayor supera `MAX_IMAGE_SIDE` (1920), conservando
   proporción. **Las coordenadas devueltas corresponden a esa imagen procesada.**
5. Ejecutar el modelo con `MODEL_CONFIDENCE`, `MODEL_IOU`, `MODEL_IMG_SIZE` y
   `MODEL_DEVICE=cpu`.
6. Aplicar la lógica de cumplimiento de la sección 7.
7. Responder con el esquema de abajo.

### Respuesta `200`

```json
{
  "compliant": false,
  "status": "non_compliant",
  "missing": ["helmet"],
  "detections": [
    {
      "label": "vest",
      "raw_label": "Vest",
      "bbox": [120, 80, 210, 300],
      "confidence": 0.89,
      "color": "green",
      "person_id": 1
    }
  ],
  "persons": [
    {
      "person_id": 1,
      "bbox": [100, 60, 260, 340],
      "has_helmet": false,
      "has_vest": true,
      "missing": ["helmet"],
      "status": "non_compliant",
      "color": "red",
      "confidence": 0.91,
      "helmet_confidence": null,
      "vest_confidence": 0.89
    }
  ],
  "message": "No se detectó el casco de seguridad.",
  "processed_at": "2026-12-07T15:04:05Z",
  "image": { "width": 1280, "height": 720 },
  "model": {
    "name": "killuminati1/construction-ppe-yolov8",
    "device": "cpu",
    "inference_ms": 412
  }
}
```

> El JSON anterior es **ilustrativo**. No es el resultado de una inferencia real.

### Esquema de la respuesta

| Campo | Tipo | Descripción |
|---|---|---|
| `compliant` | `boolean` | `true` **solo** si `status == "compliant"` |
| `status` | `"compliant" \| "non_compliant" \| "uncertain"` | Veredicto global |
| `missing` | `string[]` | Elementos requeridos faltantes. Subconjunto de `["helmet","vest"]`, sin duplicados, orden fijo: `helmet`, `vest` |
| `detections` | `Detection[]` | Detecciones relevantes (ver abajo) |
| `persons` | `Person[]` | Personas evaluadas. `[]` si no se detectó ninguna |
| `message` | `string` | Mensaje en español para el usuario |
| `processed_at` | `string` | UTC ISO 8601 con `Z` |
| `image.width` / `image.height` | `integer` | Dimensiones de la imagen procesada (px) |
| `model.name` | `string` | Identificador del modelo |
| `model.device` | `string` | `"cpu"` |
| `model.inference_ms` | `integer` | Tiempo de inferencia en milisegundos |

### Objeto `Detection`

| Campo | Tipo | Descripción |
|---|---|---|
| `label` | `string` | Etiqueta canónica (sección 6) |
| `raw_label` | `string` | Clase original del modelo, ej. `"Hard_hat"` |
| `bbox` | `[int, int, int, int]` | `[x1, y1, x2, y2]` en píxeles absolutos de la imagen procesada |
| `confidence` | `float` | `0.0`–`1.0` |
| `color` | `"green" \| "red" \| "yellow"` | Color que debe usar el frontend |
| `person_id` | `integer \| null` | Persona a la que se asignó el EPP (`null` si no se pudo asociar) |

**Sistema de coordenadas:** origen en la esquina **superior izquierda**,
`x` hacia la derecha, `y` hacia abajo. `x1 < x2`, `y1 < y2`. Los valores son
enteros y pueden tocar los bordes (`0` y `width`/`height`).

**Qué se devuelve en `detections`:** solo clases relevantes para el veredicto
(`person`, `helmet`, `vest`, `no_helmet`, `no_vest` y, si el modelo las tiene,
`gloves`, `goggles`, `mask`, `shoes`, `no_gloves`, `no_goggles`, `no_mask`,
`no_shoes`). Objetos de obra (sierras, extintores, vehículos) **no** se devuelven
para no saturar el canvas.

### Objeto `Person`

| Campo | Tipo | Descripción |
|---|---|---|
| `person_id` | `integer` | Empieza en `1` y es único en la respuesta |
| `bbox` | `[int, int, int, int]` | Caja de la persona |
| `has_helmet` | `boolean` | Casco asociado a esta persona |
| `has_vest` | `boolean` | Chaleco asociado a esta persona |
| `missing` | `string[]` | Faltantes de esta persona |
| `status` | `"compliant" \| "non_compliant" \| "uncertain"` | Estado individual |
| `color` | `"green" \| "red" \| "yellow"` | Color de la caja de la persona |
| `confidence` | `float` | Confianza de la detección de la persona |
| `helmet_confidence` | `float \| null` | Confianza del casco asociado |
| `vest_confidence` | `float \| null` | Confianza del chaleco asociado |

### Reglas de color

| Situación | Color |
|---|---|
| EPP presente con confianza ≥ `MODEL_UNCERTAIN_CONFIDENCE` (0.55) | `green` |
| EPP presente con confianza entre `MODEL_CONFIDENCE` (0.35) y 0.55 | `yellow` |
| Clase explícita de ausencia (`no_helmet`, `no_vest`) | `red` |
| Persona con `status=compliant` | `green` |
| Persona con `status=non_compliant` | `red` |
| Persona con `status=uncertain` | `yellow` |

---

## 5. `GET /api/v1/epp/stats`

Estadísticas de la sesión del servidor. **Se guardan en memoria**: se reinician
cuando el backend se reinicia. No hay base de datos.

### Respuesta `200`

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

| Campo | Tipo | Descripción |
|---|---|---|
| `total_checks` | `integer` | Verificaciones válidas realizadas |
| `compliant_checks` | `integer` | `status=compliant` |
| `non_compliant_checks` | `integer` | `status=non_compliant` |
| `uncertain_checks` | `integer` | `status=uncertain` |
| `compliance_rate` | `float` | `compliant_checks / total_checks * 100`, redondeado a 1 decimal; `0.0` si no hay datos |
| `missing_counts` | `object` | Conteo por elemento faltante. **Siempre incluye `helmet` y `vest`** (en 0 si no hay casos) |
| `session_started_at` | `string` | Inicio del proceso |
| `updated_at` | `string` | Última actualización |

Invariante obligatorio:

```text
total_checks == compliant_checks + non_compliant_checks + uncertain_checks
```

---

## 6. Etiquetas canónicas

| Clase del modelo (`raw_label`) | `label` canónica | Texto en pantalla |
|---|---|---|
| `Worker` | `person` | Persona |
| `Hard_hat` | `helmet` | Casco |
| `Vest` | `vest` | Chaleco reflectivo |
| `No-Helmet` | `no_helmet` | Sin casco |
| `No-Vest` | `no_vest` | Sin chaleco |
| `Glove` / `No-Glove` | `gloves` / `no_gloves` | Guantes |
| `Glass` / `No-Glass` | `goggles` / `no_goggles` | Gafas |
| `Mask` / `No-Mask` | `mask` / `no_mask` | Mascarilla |
| `Boots` / `No-Boots` | `shoes` / `no_shoes` | Botas |
| `Ear-Protection` / `No-Ear-Protection` | `ear_protection` / `no_ear_protection` | Protección auditiva |

Si el modelo devuelve una clase no listada, se ignora para el veredicto y no se
incluye en `detections`.

---

## 7. Lógica de cumplimiento (normativa)

Elementos requeridos: **`helmet`** y **`vest`** (constante `REQUIRED_PPE`).

### Paso 1 — Normalizar detecciones

Filtrar por `confidence >= MODEL_CONFIDENCE`, mapear clases y descartar las no
relevantes.

### Paso 2 — Asignar EPP a personas

Si hay detecciones `person`:

1. Ordenar las personas de menor a mayor área (la más específica primero).
2. Para cada caja de EPP, calcular su punto central.
3. Asignarla a la **primera persona** (en ese orden) cuya caja contenga el
   centro, con una tolerancia del 5 % del ancho/alto de la persona.
4. Una caja de EPP se asigna como máximo a una persona. Si ninguna la contiene,
   queda con `person_id = null` y no cuenta para el veredicto individual.
5. Si una clase `no_*` cae dentro de una persona, marca ese elemento como
   ausente para esa persona **aunque** también se haya detectado el EPP.

### Paso 3 — Estado por persona

```text
si hay conflicto (EPP presente y no_* presente)  -> uncertain
si falta helmet o vest                          -> non_compliant
si el EPP asociado tiene confianza < 0.55       -> uncertain
si tiene helmet y vest con confianza suficiente -> compliant
```

`missing` de la persona = elementos requeridos sin EPP asociado.

### Paso 4 — Estado global

| Situación | `status` global | `compliant` |
|---|---|---|
| Todas las personas `compliant` (y hay ≥ 1 persona) | `compliant` | `true` |
| Alguna persona `non_compliant` | `non_compliant` | `false` |
| Alguna persona `uncertain` y ninguna `non_compliant` | `uncertain` | `false` |
| **No se detectó ninguna persona** | `uncertain` | `false` |

**Regla de oro:** si no hay persona detectable, el sistema **nunca** declara
cumplimiento, aunque vea un casco y un chaleco sueltos. El mensaje debe
explicarlo.

### Paso 5 — `missing` global

Unión de los faltantes de todas las personas evaluadas. Si no hay personas, se
calcula a nivel de imagen (qué elementos requeridos no aparecen), pero el estado
sigue siendo `uncertain`.

### Mensajes sugeridos

| Caso | `message` |
|---|---|
| Cumple | `"La persona detectada cuenta con casco y chaleco reflectivo."` |
| Falta casco | `"No se detectó el casco de seguridad."` |
| Falta chaleco | `"No se detectó el chaleco reflectivo."` |
| Faltan ambos | `"No se detectaron el casco ni el chaleco reflectivo."` |
| Sin persona | `"No se pudo identificar una persona; el resultado es incierto."` |
| Conflicto | `"Detecciones contradictorias; se requiere revisión manual."` |

---

## 8. `GET /health`

```json
{
  "status": "ok",
  "service": "Verificador Inteligente de EPP",
  "version": "0.1.0",
  "environment": "production",
  "model_loaded": true,
  "model_file_present": true,
  "model_name": "killuminati1/construction-ppe-yolov8",
  "device": "cpu",
  "uptime_seconds": 123.4
}
```

- Siempre responde `200` si el proceso está vivo.
- `status` es `"ok"` si `model_loaded` es `true`; `"degraded"` en caso contrario.

## 9. `GET /health/ready`

- `200` + `{"ready": true, ...}` si el modelo está cargado.
- `503` + `{"ready": false, ...}` si todavía no lo está.

---

## 10. Cambios al contrato

1. Cualquier cambio se propone en una issue o en el Pull Request.
2. Se actualiza **este archivo** y se sube la versión (`v1.0.0` → `v1.0.1`).
3. Se avisa al otro integrante en el mismo hilo.
4. No se fusiona ningún cambio que rompa el contrato sin actualizar a ambos.

Prohibido que cada integrante invente campos, rutas o formatos distintos.

---

## 11. Lista de aceptación del contrato

- [ ] `POST /api/v1/epp/detect` acepta el campo `file` y devuelve todos los campos de la sección 4.
- [ ] `bbox` son 4 enteros en píxeles de la imagen procesada.
- [ ] `detections[].color` solo usa `green`, `red` o `yellow`.
- [ ] `missing` solo contiene `helmet` y/o `vest`.
- [ ] `GET /api/v1/epp/stats` cumple el invariante de la sección 5.
- [ ] Los errores usan `{"detail": {"code", "message"}}`.
- [ ] CORS permite el origen del frontend y rechaza los demás.
- [ ] Swagger documenta `summary`, `description` y respuestas de error.
- [ ] Las pruebas de `backend/tests/test_contract.py` pasan sin omitirse.
