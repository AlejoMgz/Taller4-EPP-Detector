# Guía de trabajo — Frontend, cámara y UX (Farid)

**Rama:** `feature/epp-frontend`
**Commit obligatorio:** `feat(ui-cam): interfaz grafica en django con captura de camara web y consumo de api`
**Depende de:** backend ya implementado en `feature/epp-backend` (commits 2 y 3) para probar de extremo a extremo.
**No modifiques** nada dentro de `backend/`. Si crees que falta un campo, se habla
con el líder y se actualiza `docs/contrato_api.md`; no se inventa.

---

## 0. Preparación (una sola vez)

```powershell
git clone https://github.com/AlejoMgz/Taller4-EPP-Detector.git
cd Taller4-EPP-Detector
git checkout feature/epp-frontend

cd frontend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Si PowerShell bloquea la activación:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

> El backend corre en `http://localhost:8000`; tú trabajas en
> `http://localhost:8001`. Alejandro puede dejarlo levantado.
>
> Si necesitas levantarlo tú, hazlo desde la rama `feature/epp-backend` en un
> clon aparte (la rama del frontend no contiene el código del backend):
>
> ```powershell
> git clone --branch feature/epp-backend https://github.com/AlejoMgz/Taller4-EPP-Detector.git ..\epp-backend-api
> cd ..\epp-backend-api\backend
> py -3.11 -m venv .venv
> .\.venv\Scripts\Activate.ps1
> pip install -r requirements-dev.txt
> python scripts\download_model.py
> uvicorn app.main:app --port 8000
> ```

---

## 1. Qué debes construir

Una sola página (`frontend/templates/detector/index.html`) con JavaScript en
`frontend/static/js/app.js` que:

1. Enciende la cámara con `getUserMedia`.
2. Captura un frame cada ~1.5 s **solo si no hay una petición en curso**.
3. Lo envía como `multipart/form-data` (campo **`file`**) a
   `POST {EPP_API_URL}/api/v1/epp/detect`.
4. Dibuja el frame y las cajas en un `<canvas>`.
5. Muestra el veredicto: **verde** cumple, **rojo** no cumple, **amarillo** incierto.
6. Consulta `GET {EPP_API_URL}/api/v1/epp/stats` y muestra el panel de estadísticas.
7. Maneja errores de cámara y de red sin romper la página.

### Elementos de UI mínimos

| Elemento | `id` sugerido | Función |
|---|---|---|
| `<video>` | `video` | Vista previa de la cámara (oculto o visible) |
| `<canvas>` | `canvas` | Frame + cajas dibujadas |
| Botón activar cámara | `btn-camera` | Pide permiso y arranca el stream |
| Botón iniciar análisis | `btn-start` | Arranca el temporizador de capturas |
| Botón detener | `btn-stop` | Detiene capturas (sin apagar la cámara) |
| Selector de intervalo | `select-interval` | 1000 / 1500 / 2500 ms |
| Tarjeta de estado | `status-card` | Texto del veredicto con color |
| Lista de detecciones | `detections` | Tabla etiqueta + confianza |
| Panel de estadísticas | `stats` | Totales y tasa de cumplimiento |
| Zona de mensajes | `alert` | Errores legibles para el usuario |

Los datos de configuración ya llegan desde Django en:

```html
{{ epp_config|json_script:"epp-config" }}
```

Léelos así:

```js
const config = JSON.parse(document.getElementById("epp-config").textContent);
const API_URL = config.apiUrl;        // http://localhost:8000
const TIMEOUT_MS = config.timeoutMs;  // 15000
```

---

## 2. Cámara: patrón correcto

```js
let stream = null;

async function encenderCamara() {
  try {
    stream = await navigator.mediaDevices.getUserMedia({
      video: { width: { ideal: 1280 }, height: { ideal: 720 }, facingMode: "environment" },
      audio: false,
    });
    const video = document.getElementById("video");
    video.srcObject = stream;
    await video.play();
  } catch (error) {
    mostrarError(
      error.name === "NotAllowedError"
        ? "Permiso de cámara denegado. Habilítalo en el navegador."
        : "No se pudo acceder a la cámara."
    );
  }
}

function apagarCamara() {
  detenerAnalisis();
  if (stream) {
    stream.getTracks().forEach((track) => track.stop());
    stream = null;
  }
}
```

**Requisitos del navegador:**

- `getUserMedia` solo funciona en `https://` o en `http://localhost`.
- Debe ser una acción del usuario (clic), no automática al cargar.

---

## 3. Captura y envío

```js
const capture = document.createElement("canvas");
let enVuelo = false;   // una sola petición a la vez
let timer = null;

function capturarFrame(video) {
  capture.width = video.videoWidth;
  capture.height = video.videoHeight;
  capture.getContext("2d").drawImage(video, 0, 0);
  return new Promise((resolve) =>
    capture.toBlob((blob) => resolve(blob), "image/jpeg", 0.85)
  );
}

async function analizarFrame() {
  if (enVuelo) return;
  const video = document.getElementById("video");
  if (!video.videoWidth) return;

  enVuelo = true;
  try {
    const blob = await capturarFrame(video);
    const form = new FormData();
    form.append("file", blob, "frame.jpg");

    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), TIMEOUT_MS);

    const response = await fetch(`${API_URL}/api/v1/epp/detect`, {
      method: "POST",
      body: form,
      signal: controller.signal,
    });
    clearTimeout(timeout);

    const data = await response.json();
    if (!response.ok) {
      mostrarError(data?.detail?.message ?? "Error del servidor");
      return;
    }
    dibujarResultado(video, data);
    pintarVeredicto(data);
  } catch (error) {
    mostrarError(
      error.name === "AbortError"
        ? "El servidor tardó demasiado en responder."
        : "No se pudo conectar con la API."
    );
  } finally {
    enVuelo = false;
  }
}

function iniciarAnalisis() {
  if (!stream) return;
  const intervalo = Number(document.getElementById("select-interval").value);
  detenerAnalisis();
  analizarFrame();
  timer = setInterval(analizarFrame, intervalo);  // por defecto 1500 ms
}

function detenerAnalisis() {
  if (timer) {
    clearInterval(timer);
    timer = null;
  }
}
```

---

## 4. Dibujo de cajas (escalado obligatorio)

Las coordenadas de `bbox` están en píxeles de la **imagen procesada**
(`data.image.width` × `data.image.height`), que puede no coincidir con el
tamaño del canvas. Escala siempre:

```js
function dibujarResultado(video, data) {
  const canvas = document.getElementById("canvas");
  const ctx = canvas.getContext("2d");

  canvas.width = video.videoWidth;
  canvas.height = video.videoHeight;
  ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

  const escalaX = canvas.width / data.image.width;
  const escalaY = canvas.height / data.image.height;

  const COLORES = { green: "#16a34a", red: "#dc2626", yellow: "#f59e0b" };

  for (const det of data.detections) {
    const [x1, y1, x2, y2] = det.bbox;
    ctx.strokeStyle = COLORES[det.color] ?? "#64748b";
    ctx.lineWidth = 3;
    ctx.strokeRect(x1 * escalaX, y1 * escalaY, (x2 - x1) * escalaX, (y2 - y1) * escalaY);

    const texto = `${ETIQUETAS[det.label] ?? det.label} ${(det.confidence * 100).toFixed(0)}%`;
    ctx.font = "bold 16px sans-serif";
    const ancho = ctx.measureText(texto).width + 12;
    ctx.fillStyle = COLORES[det.color] ?? "#64748b";
    ctx.fillRect(x1 * escalaX, y1 * escalaY - 24, ancho, 24);
    ctx.fillStyle = "#ffffff";
    ctx.fillText(texto, x1 * escalaX + 6, y1 * escalaY - 6);
  }
}
```

Traducciones (no inventes otras):

```js
const ETIQUETAS = {
  person: "Persona",
  helmet: "Casco",
  vest: "Chaleco",
  no_helmet: "Sin casco",
  no_vest: "Sin chaleco",
  gloves: "Guantes",
  goggles: "Gafas",
  mask: "Mascarilla",
  shoes: "Botas",
  ear_protection: "Protección auditiva",
};
```

---

## 5. Veredicto y estadísticas

```js
function pintarVeredicto(data) {
  const card = document.getElementById("status-card");
  const clase = {
    compliant: "alert-success",
    non_compliant: "alert-danger",
    uncertain: "alert-warning",
  }[data.status] ?? "alert-secondary";

  card.className = `alert ${clase}`;
  card.textContent = data.message;

  document.getElementById("detections").innerHTML = data.detections
    .map(
      (d) =>
        `<tr><td>${ETIQUETAS[d.label] ?? d.label}</td>` +
        `<td>${(d.confidence * 100).toFixed(1)}%</td>` +
        `<td>${d.color}</td></tr>`
    )
    .join("");
}

async function actualizarEstadisticas() {
  try {
    const response = await fetch(`${API_URL}/api/v1/epp/stats`);
    if (!response.ok) return;
    const s = await response.json();
    document.getElementById("stats").innerHTML = `
      <li class="list-group-item d-flex justify-content-between">
        <span>Verificaciones</span><strong>${s.total_checks}</strong></li>
      <li class="list-group-item d-flex justify-content-between">
        <span>Cumplen</span><strong class="text-success">${s.compliant_checks}</strong></li>
      <li class="list-group-item d-flex justify-content-between">
        <span>No cumplen</span><strong class="text-danger">${s.non_compliant_checks}</strong></li>
      <li class="list-group-item d-flex justify-content-between">
        <span>Inciertas</span><strong class="text-warning">${s.uncertain_checks}</strong></li>
      <li class="list-group-item d-flex justify-content-between">
        <span>Tasa de cumplimiento</span><strong>${s.compliance_rate.toFixed(1)}%</strong></li>`;
  } catch {
    /* silencioso: las estadísticas no son críticas */
  }
}

setInterval(actualizarEstadisticas, 10000);
```

> **Nunca** pintes verde solo porque aparezca un casco o un chaleco. El color
> del veredicto lo decide **el backend** con `data.status` / `det.color`.

---

## 6. Errores que debes manejar

| Situación | Qué mostrar |
|---|---|
| Permiso de cámara denegado | "Permiso de cámara denegado. Habilítalo en el navegador." |
| No hay cámara | "No se encontró una cámara disponible." |
| `fetch` falla / CORS | "No se pudo conectar con la API." |
| Timeout (`AbortError`) | "El servidor tardó demasiado en responder." |
| `detail.code = model_unavailable` | "El modelo aún no está listo. Intenta en unos segundos." |
| `detail.code = image_too_large` | "La imagen es demasiado grande." |
| Cualquier otro error | Usa `detail.message` si existe |

Siempre lee `data.detail.code`; **no** asumas que `detail` es un texto.

---

## 7. Antes de abrir el Pull Request

- [ ] `python manage.py check` sin errores.
- [ ] `python manage.py test` en verde.
- [ ] La página carga sin errores en la consola del navegador.
- [ ] La cámara enciende y se apaga correctamente.
- [ ] No hay más de una petición simultánea.
- [ ] Las cajas se alinean con la imagen en distintos tamaños de ventana.
- [ ] Se muestran los tres colores (verde/rojo/amarillo) según el backend.
- [ ] Probaste con el backend apagado y la página no se rompe.
- [ ] No subiste `.env`, `db.sqlite3` ni `staticfiles/`.
- [ ] No tocaste `backend/`.

```powershell
git add frontend/
git commit -m "feat(ui-cam): interfaz grafica en django con captura de camara web y consumo de api"
git push origin feature/epp-frontend
```

Abre el Pull Request en GitHub hacia `main`, describe qué probaste y **no lo
fusiones**. El líder revisa y fusiona.

---

## 8. Dudas frecuentes

**¿Debo usar WebSocket?** No. El contrato es HTTP + polling cada 1.5 s.

**¿Puedo procesar la imagen en el navegador?** No. La IA corre solo en FastAPI.

**¿Puedo agregar campos a la respuesta?** No. El contrato es el de
`docs/contrato_api.md`. Si falta algo, se propone al líder.

**¿Qué pasa si una persona tiene casco y chaleco pero con confianza baja?**
El backend devolverá `uncertain` (amarillo). Tú solo pintas lo que recibes.
