# Guía del líder — integración, revisión y despliegue

**Responsable:** Alejandro Mesa Gutiérrez
**Rama de integración:** `main`
**Regla de oro:** el líder es el único que fusiona Pull Requests. Nadie más hace
merge ni push directo a `main`.

> **Estado al 9 de diciembre de 2026:** los cuatro commits están integrados en
> `main`. La integración local está verificada en
> [`evidencias/integracion_frontend.md`](evidencias/integracion_frontend.md).
> Faltan la prueba con cámara física y el despliegue. Este documento conserva
> los pasos como guía; no repitas la Etapa 1.

---

## 1. Crear el repositorio y las ramas (Etapa 1, una sola vez)

```powershell
cd C:\Users\USER\OneDrive\Desktop\Taller4-EPP-Detector
git add .
git commit -m "feat(setup): estructura base del proyecto django y fastapi con configuracion de despliegue"

gh repo create AlejoMgz/Taller4-EPP-Detector --public --source=. --remote=origin --push
git push -u origin main

git branch feature/epp-backend
git branch feature/epp-frontend
git push origin feature/epp-backend feature/epp-frontend
```

Invitar colaboradores (desde GitHub o por CLI):

```powershell
gh api repos/AlejoMgz/Taller4-EPP-Detector/collaborators/coterahiguitafarid-cloud -X PUT -f permission=push
```

### Proteger `main` (recomendado)

GitHub → Settings → Branches → Add branch protection rule:

- Branch name pattern: `main`
- ✅ Require a pull request before merging
- ✅ Require approvals (1)
- ✅ Do not allow bypassing the above settings (opcional)

---

## 2. Orden de integración

```text
main
 ├── feature/epp-backend   (Alejandro: commits 2 y 3)
 └── feature/epp-frontend  (Farid: commit 4)
```

Orden obligatorio:

1. **PR backend** (`feature/epp-backend` → `main`)
   - Requiere que `/detect` y `/stats` pasen el contrato y las 13 pruebas.
2. **PR frontend** (`feature/epp-frontend` → `main`)
   - Requiere que la UI consuma la API real ya fusionada.

No fusionar el frontend antes del backend: la cámara no tendría a quién llamar.

---

## 3. Checklist de revisión del PR backend

- [ ] Dos commits con los mensajes exactos.
- [ ] `pytest -v` → `13 passed` (0 skipped con `best.pt`).
- [ ] `/health`, `/health/ready`, `/detect`, `/stats` funcionan.
- [ ] `bbox` son enteros dentro de `image.width/height`.
- [ ] `color` ∈ `{green, red, yellow}`.
- [ ] Regla de oro: sin persona → `uncertain`.
- [ ] Conflicto `Vest` + `No-Vest` → `uncertain`.
- [ ] CORS responde al origen del frontend y no a otros.
- [ ] Swagger documenta ejemplos y errores.
- [ ] Sin `best.pt`, `.env`, `__pycache__` en el diff.
- [ ] No hay cambios de código fuera de `backend/`. Los cambios de
  documentación y despliegue (`README.md`, `docs/`, `render.yaml`,
  `modal_app.py`) son parte del mismo commit y están justificados.

```powershell
gh pr list
gh pr view <N> --web
gh pr checkout <N>
cd backend
python -m pytest -v
```

---

## 4. Checklist de revisión del PR frontend

- [ ] Un commit con el mensaje exacto.
- [ ] `python manage.py check` y `python manage.py test` en verde.
- [ ] Cámara enciende/apaga y pide permiso correctamente.
- [ ] Una sola petición en vuelo.
- [ ] Cajas alineadas en ventanas de distinto tamaño.
- [ ] Colores iguales a `det.color` / `data.status`.
- [ ] Manejo de errores de red, timeout, permisos y `model_unavailable`.
- [ ] Estadísticas se actualizan sin romper la página.
- [ ] Sin `.env`, `db.sqlite3`, `staticfiles/`.
- [ ] No hay cambios fuera de `frontend/`.

---

## 5. Fusionar y verificar (Etapa 4)

```powershell
# Con la rama del PR ya revisada
git checkout main
git pull origin main
git merge --no-ff feature/epp-backend
git push origin main

# Repetir con feature/epp-frontend
```

Después de fusionar, actualiza la tabla de evidencia de commits en `README.md`
(sección 16) con los hashes reales:

```powershell
git log --oneline --all --graph
git log -1 --format="%H %s" feature/epp-backend
```

En la Etapa 6 se verifica que existan los **cuatro** commits con los mensajes
exactos; las ramas ya fusionadas pueden borrarse después de la verificación.

---

## 6. Despliegue gratuito (Etapa 5)

Pasos detallados en [`despliegue.md`](despliegue.md). Resumen:

1. **Frontend:** Render Free (Web Service, root `frontend`, HTTPS). `render.yaml`
   ya solo define este servicio porque 512 MB alcanzan para Django.
2. **Backend:** elegir una de estas opciones:
   - **Modal Starter** (`modal_app.py`): 30 USD/mes de crédito, URL pública y
     escala a cero. Requiere método de pago para verificar, sin cobro dentro del
     crédito.
   - **Oracle Cloud Always Free:** VM permanente; requiere tarjeta para
     verificar y administrar el servidor.
   - **Cloudflare Quick Tunnel:** sin tarjeta ni cuenta, pero la URL es temporal
     y depende de que el computador esté encendido.
3. Completar las variables:
   - `CORS_ORIGINS` (backend) = URL exacta del frontend.
   - `DJANGO_ALLOWED_HOSTS` (frontend) = host del frontend, sin `https://`.
   - `DJANGO_CSRF_TRUSTED_ORIGINS` (frontend) = `https://...`.
   - `EPP_API_URL` (frontend) = URL del backend.
4. Verificar `/health`, `/health/ready`, `/docs` y la cámara en el frontend.

> El plan **Free** de Render (512 MB) **no** alcanza para PyTorch + YOLO. No se
> debe desplegar el backend ahí. Si no hay tarjeta ni servidor, la demostración
> pública se hace con los dos túneles de Cloudflare y se documenta como temporal.

---

## 7. Coordinación con el equipo

| Momento | Acción |
|---|---|
| Inicio de etapa | Publicar en el chat el objetivo, la rama y el commit exacto |
| Mitad de etapa | Pedir avance con captura de `pytest`/navegador, sin presionar merges |
| Antes del PR | Recordar checklist y que **no fusionen** |
| Al revisar | Comentar líneas concretas, no reescribir su trabajo |
| Al fusionar | Avisar el hash y qué sigue |
| Cierre | Actualizar README (hashes, enlaces desplegados) y evidencias |

Reglas para no romper el trabajo:

- Nunca editar directamente la rama de otro integrante.
- Nunca hacer `push --force` a `main`.
- Nunca fusionar un PR con pruebas en rojo.
- Si hay conflicto, lo resuelve el líder en `main`, avisando al autor.

---

## 8. Evidencias que debe entregar el líder

- Captura de los cuatro commits (`git log --oneline --all --graph`).
- Capturas de los PR fusionados.
- Swagger (`/docs`) del backend desplegado o local.
- Captura del frontend detectando verde, rojo y amarillo.
- `docs/evidencias/` con imágenes de entrada, JSON y anotados (ya generados).
- README con hashes y enlaces reales.

No se inventan capturas ni resultados: si algo no se pudo probar, se escribe
"pendiente" con el motivo.
