# Plan de entrega — etapas, ramas y commits

**Proyecto:** Taller4-EPP-Detector
**Equipo:** Alejandro Mesa Gutiérrez (backend/IA, integración y despliegue) y
Farid Daniel Cotera Higuita (frontend, cámara y UX).
**Duración sugerida:** 6 etapas (varias en paralelo).

---

## 1. Los cuatro commits reglamentarios

Los mensajes son **exactos**: sin tildes, sin mayúsculas extra, sin punto final.

| # | Mensaje exacto | Responsable | Rama |
|---|---|---|---|
| 1 | `feat(setup): estructura base del proyecto django y fastapi con configuracion de despliegue` | Alejandro | `main` |
| 2 | `feat(ai-core): integracion de modelo preentrenado y logica de procesamiento de imagen` | Alejandro | `feature/epp-backend` |
| 3 | `feat(api): implementacion de endpoints rest y documentacion detallada en swagger` | Alejandro | `feature/epp-backend` |
| 4 | `feat(ui-cam): interfaz grafica en django con captura de camara web y consumo de api` | Farid | `feature/epp-frontend` |

> Los commits 2 y 3 van en la **misma rama** (`feature/epp-backend`), en ese
> orden. El commit 4 va en `feature/epp-frontend`. Alejandro revisa y fusiona los
> PR; nadie hace push directo a `main`.

---

## 2. Etapas

### Etapa 1 — Base y planificación (líder)

**Entregables:**

- [x] Repositorio `Taller4-EPP-Detector` creado con `main`.
- [x] Estructura `backend/`, `frontend/`, `docs/`.
- [x] `README.md`, `.gitignore`, `render.yaml`, Dockerfile.
- [x] Backend mínimo: `/health`, `/health/ready`, CORS por entorno.
- [x] Frontend mínimo: página base + `/healthz`.
- [x] `docs/contrato_api.md` (contrato congelado v1.0.0).
- [x] Guías de frontend, backend y líder.
- [x] Modelo descargado y validado con inferencia real (4 imágenes).
- [x] Commit 1 en `main`.
- [x] Ramas `feature/epp-backend` y `feature/epp-frontend`.

**Criterio de salida:** `pytest` y `manage.py test` en verde. Estado actual:
**13 passed** en backend (0 skipped) y **2 OK** en frontend.

---

### Etapa 2 — Núcleo de IA (Alejandro)

**Entregables:**

- [x] `models/epp_detector.py` con carga única del modelo.
- [x] `services/image_processor.py` (validación, EXIF, RGB, resize).
- [x] `services/compliance.py` (asociación persona–EPP y veredicto).
- [x] `services/stats_store.py` (contadores en memoria).
- [x] `schemas/epp.py` (Pydantic v2).
- [x] Conexión en `lifespan`.
- [x] Commit 2.

**Criterio de salida:** el servicio carga el modelo y `predict()` devuelve
detecciones coherentes sobre `docs/evidencias/entrada_*.jpg`.

---

### Etapa 3 — API REST y Swagger (Alejandro)

**Entregables:**

- [x] `api/routes/epp.py` con `/detect` y `/stats`.
- [x] Registro con prefijo `/api/v1`.
- [x] Inferencia en `run_in_threadpool`.
- [x] Errores `{detail: {code, message}}`.
- [x] Swagger con `summary`, `description`, ejemplos y errores.
- [x] `pytest` → 13 passed, 0 skipped.
- [x] Commit 3.
- [ ] Pull Request a `main`.

**Criterio de salida:** `curl` con una imagen real devuelve el contrato completo.

---

### Etapa 4 — Interfaz y cámara (Farid) + integración (Alejandro)

**Entregables de Farid:**

- [x] `static/js/app.js` con cámara, captura, fetch, canvas y estadísticas.
- [x] UI con Bootstrap: botones, tarjetas, alertas, panel.
- [x] Manejo de errores (permisos, red, timeout, `model_unavailable`).
- [x] Commit 4.
- [x] Pull Request integrado a `feature/epp-backend` y luego a `main`.

**Entregables de Alejandro:**

- [x] PR backend revisado y fusionado.
- [x] PR frontend revisado y fusionado.
- [x] Tabla de commits actualizada en `README.md`.

**Criterio de salida:** flujo completo en local: cámara → API → canvas con los
tres colores y estadísticas. Verificado con cámara simulada sobre las imágenes
reales en [`evidencias/integracion_frontend.md`](evidencias/integracion_frontend.md);
falta la prueba con cámara física.

---

### Etapa 5 — Despliegue (Alejandro)

**Entregables:**

- [ ] Backend en un host con ≥1 GB de RAM (Modal, Oracle o túnel) con `/health` en verde.
- [ ] Frontend en Render Free (Python) cargando y hablando con la API.
- [ ] Variables de entorno configuradas.
- [ ] URLs reales en el README.
- [ ] `docs/despliegue.md` actualizado con lo realmente ocurrido.

**Criterio de salida:** desde el navegador, la URL pública detecta EPP sin
errores de CORS.

---

### Etapa 6 — Verificación y sustentación (ambos)

**Entregables:**

- [ ] `git log --oneline --all --graph` con los cuatro commits exactos.
- [ ] Evidencias en `docs/evidencias/` (entradas, JSON, anotados).
- [ ] Capturas de PR y de la app funcionando.
- [ ] README final con hashes y enlaces.
- [ ] Guion de exposición (5–8 min).

**Criterio de salida:** cualquier persona puede clonar, instalar y ejecutar el
proyecto siguiendo el README.

---

## 3. Reparto de trabajo

| Etapa | Alejandro | Farid |
|---|---|---|
| 1 | Repo, estructura, contrato, guías, commit 1, validación del modelo | Revisar contrato y guía |
| 2 | IA: `epp_detector.py`, `image_processor.py`, `compliance.py`, `stats_store.py`, `schemas/epp.py`, `lifespan` + commit 2 | Maquetar HTML/CSS/Bootstrap (layout, panel, tarjetas, estados), preparar `app.js` sin llamar la IA aún |
| 3 | API: `routes/epp.py`, `/detect`, `/stats`, Swagger, pruebas contrato en verde + commit 3 + PR | Consumir contrato con mocks, pulir UX, preparar manejo de errores |
| 4 | Revisar PR frontend, fusionar, corregir integración | `app.js`: cámara, captura, fetch real, canvas, estadísticas, errores + commit 4 + PR |
| 5 | Desplegar backend (Modal/Oracle/túnel) y frontend (Render Free), configurar envs y CORS | Probar la URL pública en navegador y móvil, reportar bugs de UI |
| 6 | README final, hashes, evidencias técnicas, despliegue | Capturas de UI, checklist de verificación, parte de exposición |

Alejandro trabaja en `backend/`, `docs/`, `render.yaml` y despliegue. Farid
trabaja en `frontend/` (plantillas, estáticos, JS, estilos). Los cambios que
crucen esa frontera se coordinan por PR.

### Reparto de archivos (sin colisiones)

- **Alejandro:** `backend/*`, `README.md`, `.gitignore`, `render.yaml`,
  `docs/*`, pruebas de contrato, despliegue e integración.
- **Farid:** `frontend/templates/`, `frontend/static/`,
  `frontend/detector/` (views/urls/tests), `frontend/.env.example`,
  `frontend/requirements.txt`.

Ambos pueden proponer cambios al contrato, pero **solo se cambia** si se
actualiza `docs/contrato_api.md` y se avisa al otro.

---

## 4. Cronograma sugerido (flexible)

| Día | Actividad |
|---|---|
| 1 | Etapa 1: repo, estructura, contrato, guías |
| 2–3 | Etapa 2: núcleo de IA (Alejandro) · maqueta (Farid) |
| 4–5 | Etapa 3: endpoints + Swagger (Alejandro) |
| 6–7 | Etapa 4: cámara y UI (Farid) · revisión (Alejandro) |
| 8 | Fusiones y pruebas de integración |
| 9 | Etapa 5: despliegue gratuito (Render Free para frontend + host para backend) |
| 10 | Etapa 6: evidencias y sustentación |

---

## 5. Reglas de Git

```text
main                      ← solo Alejandro fusiona (con PR revisado)
├── feature/epp-backend   ← Alejandro
└── feature/epp-frontend  ← Farid
```

- Un PR por rama, hacia `main`.
- Nunca `push --force` a `main`.
- Nunca editar la rama del otro sin coordinar.
- Conflictos: se resuelven en `main` y se avisa al autor.
- Mensajes de commit en imperativo, en español, con el prefijo `feat(...)`.
- No commitear `.env`, `best.pt`, `__pycache__`, `db.sqlite3`.

---

## 6. Definición de "terminado"

Una tarea está terminada cuando:

1. El código corre sin errores.
2. Las pruebas pasan.
3. Está documentado (README/docs/Swagger).
4. Se probó de extremo a extremo en local.
5. El PR fue revisado y fusionado por el líder.
6. La evidencia está en `docs/evidencias/` o en el PR.

No se marca nada como terminado "porque debería funcionar": se prueba y se
adjunta evidencia real.
