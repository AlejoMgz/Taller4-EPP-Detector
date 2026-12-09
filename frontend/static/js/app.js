/**
 * Frontend del Verificador de EPP.
 * - Enciende la cámara bajo acción del usuario.
 * - Captura frames y los envía a FastAPI (POST /api/v1/epp/detect).
 * - Dibuja cajas y veredicto según la respuesta del backend.
 * - Consulta estadísticas (GET /api/v1/epp/stats).
 *
 * Importante: el color/veredicto lo define el backend (status/color).
 */
(() => {
  "use strict";

  const configEl = document.getElementById("epp-config");
  const config = configEl ? JSON.parse(configEl.textContent) : {};
  const API_URL = (config.apiUrl || "http://localhost:8000").replace(/\/$/, "");
  const TIMEOUT_MS = Number(config.timeoutMs || 15000);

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
    no_gloves: "Sin guantes",
    no_goggles: "Sin gafas",
    no_mask: "Sin mascarilla",
    no_shoes: "Sin botas",
    no_ear_protection: "Sin protección auditiva",
  };

  const COLORES = { green: "#16a34a", red: "#dc2626", yellow: "#f59e0b" };

  // DOM
  const video = document.getElementById("video");
  const canvas = document.getElementById("canvas");
  const ctx = canvas.getContext("2d");
  const placeholder = document.getElementById("canvas-placeholder");
  const btnCamera = document.getElementById("btn-camera");
  const btnStart = document.getElementById("btn-start");
  const btnStop = document.getElementById("btn-stop");
  const selectInterval = document.getElementById("select-interval");
  const statusCard = document.getElementById("status-card");
  const detectionsBody = document.getElementById("detections");
  const alertBox = document.getElementById("alert");
  const analysisStatus = document.getElementById("analysis-status");
  const lastUpdate = document.getElementById("last-update");
  const inferenceMs = document.getElementById("inference-ms");
  const connectionBadge = document.getElementById("connection-badge");
  const statsMeta = document.getElementById("stats-meta");
  const btnRefreshStats = document.getElementById("btn-refresh-stats");

  // Estado
  let stream = null;
  let timer = null;
  let statsTimer = null;
  let enVuelo = false;
  let lastDetections = null; // para redibujar al redimensionar

  const capture = document.createElement("canvas");

  function setConnectionBadge(text, kind) {
    connectionBadge.textContent = text;
    connectionBadge.className = `badge ${kind}`;
  }

  function mostrarError(message) {
    alertBox.textContent = message;
    alertBox.classList.remove("d-none", "alert-success", "alert-warning", "alert-info", "alert-secondary");
    alertBox.classList.add("alert-danger");
  }

  function mostrarInfo(message, kind = "alert-info") {
    alertBox.textContent = message;
    alertBox.classList.remove("d-none", "alert-danger", "alert-success", "alert-warning", "alert-info", "alert-secondary");
    alertBox.classList.add(kind);
  }

  function limpiarAlerta() {
    alertBox.textContent = "";
    alertBox.classList.add("d-none");
  }

  function actualizarBotones() {
    const camaraActiva = Boolean(stream);
    const analizando = Boolean(timer);
    btnCamera.textContent = camaraActiva ? "Apagar cámara" : "Encender cámara";
    btnCamera.classList.toggle("btn-outline-primary", !camaraActiva);
    btnCamera.classList.toggle("btn-outline-danger", camaraActiva);
    btnStart.disabled = !camaraActiva || analizando;
    btnStop.disabled = !analizando;
    selectInterval.disabled = analizando;
    analysisStatus.textContent = analizando ? "Analizando" : camaraActiva ? "Cámara lista" : "Detenido";
    analysisStatus.className = `badge rounded-pill ${
      analizando ? "text-bg-success" : camaraActiva ? "text-bg-primary" : "text-bg-light border"
    }`;
  }

  function formatearHora(fechaIso) {
    const d = fechaIso ? new Date(fechaIso) : new Date();
    if (Number.isNaN(d.getTime())) return "—";
    return d.toLocaleTimeString("es-CO", { hour: "2-digit", minute: "2-digit", second: "2-digit" });
  }

  function obtenerMensajeError(error, data) {
    if (error && error.name === "AbortError") {
      return "El servidor tardó demasiado en responder.";
    }
    if (error) {
      // fetch rechaza por red/CORS/DNS/servidor caído
      return "No se pudo conectar con la API.";
    }

    const detail = data && data.detail;
    const code = detail && typeof detail === "object" ? detail.code : null;
    const message = detail && typeof detail === "object" ? detail.message : null;

    const mensajesPorCodigo = {
      model_unavailable: "El modelo aún no está listo. Intenta en unos segundos.",
      image_too_large: "La imagen es demasiado grande.",
      invalid_image: "La imagen capturada no es válida.",
      unsupported_media_type: "Formato de imagen no soportado.",
      empty_file: "La imagen enviada está vacía.",
      validation_error: "La solicitud no fue válida para la API.",
      inference_error: "Ocurrió un error al analizar la imagen.",
    };

    if (code && mensajesPorCodigo[code]) return mensajesPorCodigo[code];
    if (typeof message === "string" && message.trim()) return message;
    if (typeof detail === "string" && detail.trim()) return detail; // fallback defensivo
    return "Ocurrió un error al procesar la solicitud.";
  }

  function dibujarPlaceholder() {
    const w = canvas.width || 1280;
    const h = canvas.height || 720;
    if (!canvas.width) {
      canvas.width = w;
      canvas.height = h;
    }
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.fillStyle = "#0b1220";
    ctx.fillRect(0, 0, canvas.width, canvas.height);
  }

  async function encenderCamara() {
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      mostrarError("Este navegador no soporta acceso a cámara (getUserMedia).");
      return;
    }
    try {
      limpiarAlerta();
      stream = await navigator.mediaDevices.getUserMedia({
        video: { width: { ideal: 1280 }, height: { ideal: 720 }, facingMode: "environment" },
        audio: false,
      });
      video.srcObject = stream;
      await video.play();

      // Ajustar canvas al tamaño real del video.
      canvas.width = video.videoWidth || 1280;
      canvas.height = video.videoHeight || 720;
      placeholder.classList.add("hidden");
      dibujarFrameActual();
      actualizarBotones();
    } catch (error) {
      stream = null;
      const msg =
        error && error.name === "NotAllowedError"
          ? "Permiso de cámara denegado. Habilítalo en el navegador."
          : error && error.name === "NotFoundError"
            ? "No se encontró una cámara disponible."
            : "No se pudo acceder a la cámara.";
      mostrarError(msg);
      actualizarBotones();
    }
  }

  function apagarCamara() {
    detenerAnalisis();
    if (stream) {
      stream.getTracks().forEach((track) => track.stop());
      stream = null;
    }
    video.srcObject = null;
    enVuelo = false;
    placeholder.classList.remove("hidden");
    dibujarPlaceholder();
    actualizarBotones();
  }

  function dibujarFrameActual() {
    if (!video.videoWidth || !video.videoHeight) return;
    if (canvas.width !== video.videoWidth || canvas.height !== video.videoHeight) {
      canvas.width = video.videoWidth;
      canvas.height = video.videoHeight;
    }
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
  }

  function capturarFrame() {
    capture.width = video.videoWidth;
    capture.height = video.videoHeight;
    const cctx = capture.getContext("2d");
    cctx.drawImage(video, 0, 0);
    return new Promise((resolve) => {
      capture.toBlob((blob) => resolve(blob), "image/jpeg", 0.85);
    });
  }

  function dibujarResultado(data) {
    // data.image.width/height corresponden a la imagen procesada por el backend.
    dibujarFrameActual();

    const detections = Array.isArray(data.detections) ? data.detections : [];
    const imgW = data.image && Number(data.image.width);
    const imgH = data.image && Number(data.image.height);
    const escalaX = imgW ? canvas.width / imgW : 1;
    const escalaY = imgH ? canvas.height / imgH : 1;

    for (const det of detections) {
      if (!det || !Array.isArray(det.bbox) || det.bbox.length !== 4) continue;
      const [x1, y1, x2, y2] = det.bbox.map(Number);
      if ([x1, y1, x2, y2].some((n) => Number.isNaN(n))) continue;

      const color = COLORES[det.color] || "#64748b";
      const sx = x1 * escalaX;
      const sy = y1 * escalaY;
      const sw = (x2 - x1) * escalaX;
      const sh = (y2 - y1) * escalaY;

      ctx.strokeStyle = color;
      ctx.lineWidth = 3;
      ctx.strokeRect(sx, sy, sw, sh);

      const label = ETIQUETAS[det.label] || det.label || "Objeto";
      const conf = typeof det.confidence === "number" ? ` ${(det.confidence * 100).toFixed(0)}%` : "";
      const texto = `${label}${conf}`;
      ctx.font = "bold 16px sans-serif";
      const textW = ctx.measureText(texto).width + 12;
      const textH = 24;
      const textY = Math.max(0, sy - textH);
      ctx.fillStyle = color;
      ctx.fillRect(sx, textY, textW, textH);
      ctx.fillStyle = "#ffffff";
      ctx.fillText(texto, sx + 6, textY + 17);
    }

    lastDetections = data;
  }

  function pintarVeredicto(data) {
    const status = data && data.status;
    const clase = {
      compliant: "alert-success",
      non_compliant: "alert-danger",
      uncertain: "alert-warning",
    }[status] || "alert-secondary";

    statusCard.className = `alert ${clase} mb-3`;
    statusCard.textContent = (data && data.message) || "Sin mensaje del servidor.";

    const detections = Array.isArray(data && data.detections) ? data.detections : [];
    if (detections.length === 0) {
      detectionsBody.innerHTML =
        '<tr><td colspan="3" class="text-secondary small">No se recibieron detecciones.</td></tr>';
    } else {
      detectionsBody.innerHTML = detections
        .map((d) => {
          const label = ETIQUETAS[d.label] || d.label || "—";
          const conf =
            typeof d.confidence === "number" ? `${(d.confidence * 100).toFixed(1)}%` : "—";
          const color = typeof d.color === "string" ? d.color : "";
          const colorSafe = ["green", "red", "yellow"].includes(color) ? color : "";
          const colorLabel = { green: "verde", red: "rojo", yellow: "amarillo" }[colorSafe] || color || "—";
          const dot = colorSafe ? `<span class="color-dot ${colorSafe}"></span>` : "";
          return `<tr>
            <td>${escapeHtml(label)}</td>
            <td>${escapeHtml(conf)}</td>
            <td>${dot}${escapeHtml(colorLabel)}</td>
          </tr>`;
        })
        .join("");
    }

    lastUpdate.textContent = formatearHora(data && data.processed_at);
    const ms = data && data.model && typeof data.model.inference_ms === "number" ? data.model.inference_ms : null;
    inferenceMs.textContent = ms !== null ? `${ms} ms` : "—";
  }

  function escapeHtml(str) {
    return String(str)
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#039;");
  }

  async function analizarFrame() {
    if (enVuelo) return;
    if (!stream) return;
    if (!video.videoWidth || !video.videoHeight) return;

    enVuelo = true;
    try {
      const blob = await capturarFrame();
      if (!blob) {
        mostrarError("No se pudo capturar el frame de la cámara.");
        return;
      }

      const form = new FormData();
      form.append("file", blob, "frame.jpg");

      const controller = new AbortController();
      const timeout = setTimeout(() => controller.abort(), TIMEOUT_MS);

      let response;
      try {
        response = await fetch(`${API_URL}/api/v1/epp/detect`, {
          method: "POST",
          body: form,
          signal: controller.signal,
        });
      } finally {
        clearTimeout(timeout);
      }

      let data = null;
      try {
        data = await response.json();
      } catch {
        data = null;
      }

      if (!response.ok) {
        mostrarError(obtenerMensajeError(null, data));
        setConnectionBadge("API: error", "text-bg-danger");
        return;
      }

      limpiarAlerta();
      setConnectionBadge("API: conectada", "text-bg-success");
      dibujarResultado(data || {});
      pintarVeredicto(data || {});
    } catch (error) {
      mostrarError(obtenerMensajeError(error, null));
      setConnectionBadge("API: sin conexión", "text-bg-danger");
    } finally {
      enVuelo = false;
    }
  }

  function iniciarAnalisis() {
    if (!stream) {
      mostrarError("Primero enciende la cámara.");
      return;
    }
    limpiarAlerta();
    const intervalo = Math.max(500, Number(selectInterval.value) || 1500);
    detenerAnalisis(false);
    analizarFrame();
    timer = setInterval(analizarFrame, intervalo);
    actualizarBotones();
  }

  function detenerAnalisis(actualizarUi = true) {
    if (timer) {
      clearInterval(timer);
      timer = null;
    }
    if (actualizarUi) actualizarBotones();
  }

  async function actualizarEstadisticas() {
    try {
      const response = await fetch(`${API_URL}/api/v1/epp/stats`, { method: "GET" });
      let data = null;
      try {
        data = await response.json();
      } catch {
        data = null;
      }
      if (!response.ok || !data) return;

      document.getElementById("stat-total").textContent = String(data.total_checks ?? 0);
      document.getElementById("stat-compliant").textContent = String(data.compliant_checks ?? 0);
      document.getElementById("stat-noncompliant").textContent = String(data.non_compliant_checks ?? 0);
      document.getElementById("stat-uncertain").textContent = String(data.uncertain_checks ?? 0);
      const rate = typeof data.compliance_rate === "number" ? data.compliance_rate : Number(data.compliance_rate || 0);
      document.getElementById("stat-rate").textContent = `${rate.toFixed(1)}%`;

      const updated = data.updated_at ? formatearHora(data.updated_at) : null;
      statsMeta.textContent = updated ? `Actualizado: ${updated}` : "Estadísticas recibidas.";
      // Si stats responde, la API está viva (aunque no hayamos analizado frames).
      if (connectionBadge.textContent === "API: sin verificar") {
        setConnectionBadge("API: disponible", "text-bg-success");
      }
    } catch {
      // Silencioso: las estadísticas no son críticas para la detección en vivo.
      if (connectionBadge.textContent === "API: sin verificar") {
        setConnectionBadge("API: sin conexión", "text-bg-secondary");
      }
    }
  }

  function onResize() {
    if (!stream) {
      dibujarPlaceholder();
      return;
    }
    if (lastDetections) {
      dibujarResultado(lastDetections);
    } else {
      dibujarFrameActual();
    }
  }

  // Eventos
  btnCamera.addEventListener("click", () => {
    if (stream) apagarCamara();
    else encenderCamara();
  });
  btnStart.addEventListener("click", iniciarAnalisis);
  btnStop.addEventListener("click", () => detenerAnalisis(true));
  btnRefreshStats.addEventListener("click", actualizarEstadisticas);
  window.addEventListener("resize", onResize);
  window.addEventListener("beforeunload", () => {
    detenerAnalisis(false);
    if (statsTimer) clearInterval(statsTimer);
    if (stream) stream.getTracks().forEach((t) => t.stop());
  });

  // Init
  dibujarPlaceholder();
  actualizarBotones();
  actualizarEstadisticas();
  statsTimer = setInterval(actualizarEstadisticas, 10000);
})();
