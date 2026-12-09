# Integración frontend ↔ backend — verificación local

**Fecha:** 9 de diciembre de 2026
**Rama backend:** `feature/epp-backend` (commit 3)
**Rama frontend:** `feature/epp-frontend` (`1825d72`)
**Entorno:** Windows 11, Python 3.11, CPU, sin GPU.
**Servicios:** FastAPI en `http://127.0.0.1:8000`, Django en `http://127.0.0.1:8001`.

## 1. Método

Se ejecutaron los dos servicios reales y se abrió la página del frontend en el
navegador. Para automatizar la prueba sin una cámara física se reemplazó
`getUserMedia()` por un `MediaStream` generado con `canvas.captureStream()` a
partir de las imágenes reales de `docs/evidencias/`. El resto del flujo es el
del código entregado: captura JPEG, `POST /api/v1/epp/detect`, dibujo de cajas,
veredicto y `GET /api/v1/epp/stats`.

> Esta prueba valida la integración y el contrato. **No reemplaza** la prueba
> con una cámara física, que queda pendiente para la sustentación.

## 2. Casos observados

| Imagen de entrada | Resultado del backend | Respuesta en la UI |
|---|---|---|
| `entrada_02_via.jpg` | `compliant` | Tarjeta verde: “La persona detectada cuenta con casco y chaleco reflectivo.” |
| `entrada_01_obrero_casco.jpg` | `non_compliant`, falta `vest` | Tarjeta roja: “No se detectó el chaleco reflectivo.” |
| `entrada_04_casco_visor.jpg` | `uncertain` | Tarjeta amarilla: “Detecciones con baja confianza; se requiere revisión manual.” |

En los tres casos se dibujaron las cajas y la tabla de detecciones con sus
colores; el panel de estadísticas se actualizó desde `/stats` sin recargar la
página. No hubo errores en la consola del navegador ni fallos de CORS.

## 3. Mediciones y observaciones

- La **primera inferencia** de la sesión tardó **12 450 ms** (modelo recién
  cargado). Las siguientes siguieron respondiendo y actualizando la UI; en la
  validación previa del modelo (`docs/modelo_ia.md`) el tiempo en caliente fue
  de ~0,28–0,45 s.
- El frontend usa por defecto `EPP_API_TIMEOUT_MS=15000`. Con 12 450 ms de
  primera inferencia el margen es corto: en un equipo más lento el primer frame
  podría abortar por timeout y el siguiente (1,5 s después) funcionaría. Se
  recomienda subir el valor a **30000 ms** en local y **45000 ms** en producción
  (ver `docs/despliegue.md`).
- Cada frame analizado cuenta como una verificación en `/stats`. Al mantener el
  análisis encendido, el total sube aproximadamente cada 1,5 s; es el
  comportamiento definido en el contrato (cada petición es una verificación).
- El modelo se cargó en **34 s** en el arranque en frío de esta sesión. El
  frontend muestra “API: disponible” cuando `/stats` responde, pero
  `/health/ready` es el indicador correcto para saber si el modelo ya está
  listo.

## 4. Conclusión

La integración frontend ↔ backend cumple el contrato v1.0.0 en local para los
tres estados (verde, rojo, amarillo), las detecciones y las estadísticas. Falta:

1. Probar con una cámara física y HTTPS.
2. Abrir y revisar los dos Pull Requests.
3. Elegir el host gratuito del backend (ver `docs/despliegue.md`).
