# Modelo de IA — selección, licencia y validación real

**Proyecto:** Taller4-EPP-Detector
**Última actualización:** 2026-12-07
**Responsable de la integración:** Alejandro Mesa · **Implementación en la API:** Alejandro

---

## 1. Requisito del taller

El taller pide **usar un modelo preentrenado**, no entrenar uno propio. El sistema
debe detectar dos elementos obligatorios:

1. **Casco de seguridad** (*hard hat* / *helmet*).
2. **Chaleco reflectivo** (*reflective vest* / *high-visibility vest*).

Además, el modelo debe correr en **CPU** y cargarse **una sola vez** al arrancar
el servicio.

---

## 2. Modelo de referencia evaluado y descartado

Modelo inicialmente sugerido:

```text
keremberke/yolov8n-protective-equipment-detection   (Hugging Face)
```

Se descargó su `config.json` y se leyeron sus clases reales:

```text
['glove', 'goggles', 'helmet', 'mask', 'no_glove', 'no_goggles',
 'no_helmet', 'no_mask', 'no_shoes', 'shoes']
```

**Problema:** no existe ninguna clase de **chaleco reflectivo** (`vest`). Sin esa
clase es imposible cumplir el objetivo principal del taller sin reentrenar, y el
taller prohíbe entrenar. Por eso se descartó y se documenta el motivo.

> Este modelo tampoco incluye `person`/`worker`, lo que impide asociar el EPP a
> una persona concreta y hace imposible aplicar la regla de oro del proyecto
> (no declarar cumplimiento sin una persona identificada).

---

## 3. Modelo elegido

```text
Repositorio: killuminati1/construction-ppe-yolov8
Archivo:     best.pt  (YOLOv8, ~22.5 MB)
Tarea:       detección de objetos (Ultralytics)
Dispositivo: CPU
Licencia declarada en la tarjeta del modelo: Apache-2.0
```

### Clases reales (leídas del archivo de pesos, no de la documentación)

Se cargó el `.pt` con `ultralytics` y se imprimió `model.names`. Resultado
**verificado** el 2026-12-07:

```text
0  Boots
1  Ear-Protection
2  Glass
3  Glove
4  Hard_hat
5  Mask
6  No-Boots
7  No-Ear-Protection
8  No-Glass
9  No-Glove
10 No-Helmet
11 No-Mask
12 No-Vest
13 Worker
14 Vest
15 Circular_Saw
16 Fire_Extinguisher
17 Fire_prevention_Net
18 Welding_Equipment
```

Clases que usa el veredicto: `Worker`, `Hard_hat`, `Vest`, `No-Helmet`,
`No-Vest`. Las demás se muestran como información pero **no** cambian el
veredicto de casco/chaleco.

### Métricas declaradas por el autor

La tarjeta del modelo reporta aproximadamente **mAP@50 ≈ 0.76** sobre su propio
conjunto de validación. **No** es una métrica medida por este equipo ni sobre
obras reales; se cita como referencia del autor.

### Licencia y procedencia (importante)

- La tarjeta del modelo declara **Apache-2.0**.
- **No** se pudo verificar de forma independiente la procedencia exacta del
  dataset de entrenamiento ni su licencia. Esto se documenta como limitación.
- Ultralytics YOLO se distribuye bajo **AGPL-3.0**; su uso en este proyecto es
  académico.
- Los pesos **no se versionan** en el repositorio. Se descargan con
  `backend/scripts/download_model.py` y se incorporan en la imagen Docker
  durante el build.

---

## 4. Validación real en CPU (no simulada)

Esta sección contiene **resultados medidos**, reproducibles con:

```powershell
# desde la raíz del repositorio, con el entorno virtual activo
python backend\scripts\validate_model.py
```

El script:

1. carga el modelo una vez;
2. lee las imágenes de `docs/evidencias/entrada_*.jpg`;
3. redimensiona a un lado mayor de 1920 px;
4. infiere con `imgsz=640`, `conf=0.35`, `iou=0.45`, `device="cpu"`;
5. aplica la lógica de cumplimiento del contrato (`docs/contrato_api.md`);
6. guarda `resultado_*.json` y `anotado_*.jpg` en `docs/evidencias/`.

### Imágenes de entrada (licencias verificadas)

| Archivo | Contenido | Autor | Licencia |
|---|---|---|---|
| `entrada_01_obrero_casco.jpg` | Obrero con casco, sin chaleco visible | Saad Akhtar (Wikimedia Commons) | CC BY 2.0 |
| `entrada_02_via.jpg` | Trabajador vial con chaleco y casco | Silar (Wikimedia Commons) | CC BY-SA 4.0 |
| `entrada_03_obra.jpg` | Obra con varias personas | Gobierno de la Ciudad de Buenos Aires (Wikimedia Commons) | CC BY 2.0 |
| `entrada_04_casco_visor.jpg` | Trabajador con casco y visor | Hong Kong Free Press (Wikimedia Commons) | CC BY 4.0 |

Las imágenes se usan solo como evidencia académica, con atribución. No se
redistribuyen con fines comerciales.

### Resultados medidos (2026-12-07)

| Imagen | Personas | Estado | Faltantes | Inferencia |
|---|---|---|---|---|
| `entrada_01_obrero_casco.jpg` | 1 | `non_compliant` | `vest` | 4385 ms (primera, arranque en frío) |
| `entrada_02_via.jpg` | 1 | `compliant` | — | 281 ms |
| `entrada_03_obra.jpg` | 7 | `non_compliant` | `helmet`, `vest` | 448 ms |
| `entrada_04_casco_visor.jpg` | 1 | `non_compliant` | `vest` | 347 ms |

Detalle por persona (extracto de los JSON):

```text
resultado_01: person 1 non_compliant  helmet=0.758  vest=null   missing=['vest']
resultado_02: person 1 compliant      helmet=0.695  vest=0.774  missing=[]
resultado_03: person 1 compliant      helmet=0.642  vest=0.820  missing=[]
              person 2 non_compliant  helmet=null   vest=null   missing=['helmet','vest']
              person 3 non_compliant  helmet=null   vest=null   missing=['helmet','vest']
              person 4 non_compliant  helmet=0.795  vest=null   missing=['vest']
              person 5 compliant      helmet=0.601  vest=0.683  missing=[]
              person 6 non_compliant  helmet=null   vest=null   missing=['helmet','vest']
              person 7 uncertain      helmet=0.652  vest=0.477  missing=[]
resultado_04: person 1 non_compliant  helmet=0.687  vest=null   missing=['vest']
```

Observaciones honestas:

- La **primera inferencia** tarda varios segundos (calentamiento de PyTorch);
  las siguientes bajan a **~0.28–0.45 s** en esta máquina. En un host gratuito
  el CPU puede ser más lento; por eso el frontend envía un frame cada 1.5 s como
  máximo.
- La **persona 7** de `entrada_03` tiene chaleco con confianza 0.477 (< 0.55),
  por eso queda en `uncertain` (amarillo). Es el comportamiento esperado.
- En `entrada_01` el modelo marcó `No-Vest` (0.94) sobre la persona y detectó
  `Hard_hat` (0.76): resultado `non_compliant` por falta de chaleco.
- La RAM del proceso tras procesar las cuatro imágenes fue de **~484 MB**
  (medida con `psutil` al final del script). Con el modelo cargado y el
  servidor completo, planifica **≥ 1 GB** en el host.

> Estas cuatro imágenes son una **prueba de humo**, no un benchmark. No
> permiten afirmar precisión, exhaustividad ni generalización. La validación
> formal sobre un conjunto etiquetado queda fuera del alcance del taller.

---

## 5. Cómo se usa el modelo en la API (Etapa 2)

Reglas obligatorias:

1. **Una sola carga** en el `lifespan` de FastAPI:
   ```python
   @asynccontextmanager
   async def lifespan(app):
       app.state.epp_service = EPPDetector(settings.model_file)
       yield
   ```
2. La inferencia se ejecuta en un hilo aparte
   (`fastapi.concurrency.run_in_threadpool`) para no bloquear el event loop.
3. Si el archivo de pesos no existe, el servicio arranca en modo **degradado**:
   `/health` responde `degraded` y `/detect` devuelve
   `503 model_unavailable`. **Nunca** se inventan detecciones.
4. Los parámetros (`MODEL_CONFIDENCE`, `MODEL_UNCERTAIN_CONFIDENCE`,
   `MODEL_IOU`, `MODEL_IMG_SIZE`, `MODEL_DEVICE`) se leen de entorno.

---

## 6. Limitaciones conocidas del modelo

1. **Asociación EPP–persona:** se hace por contención del centro de la caja del
   EPP dentro de la caja del `Worker`. Fallan casos con personas muy juntas,
   oclusiones o planos muy abiertos.
2. **Detecciones `No-*`:** el modelo puede producir `No-Vest` y `Vest` a la vez
   para la misma persona. En ese caso el resultado es **`uncertain`**, nunca
   "cumple" ni "no cumple" automático, para no inventar un veredicto.
3. **Sin persona → sin veredicto:** si no hay `Worker`, el estado global es
   `uncertain` aunque aparezcan casco y chaleco sueltos.
4. **Iluminación / distancia:** la confianza cae con poca luz, reflejos o
   personas lejanas.
5. **Clases de obra irrelevantes:** `Circular_Saw`, `Fire_Extinguisher`, etc. se
   ignoran en el veredicto y no saturan el canvas del frontend.
6. **Licencia del dataset no verificada** (ver sección 3).
7. **Uso académico:** no certifica cumplimiento normativo ni sustituye una
   inspección humana.

---

## 7. Alternativas descartadas o de respaldo

| Opción | Motivo |
|---|---|
| `keremberke/yolov8n-protective-equipment-detection` | Sin clase `vest` ni `person` (ver sección 2) |
| Entrenar un modelo propio | El taller lo prohíbe y no hay dataset propio etiquetado |
| Modelos de casco/chaleco sin clase `Worker` | Impiden asociar EPP a una persona y aplicar la regla de oro |
| Inferencia en el navegador (TensorFlow.js) | Descarga pesada, resultados inconsistentes y difícil de documentar en Swagger |

Si `killuminati1/construction-ppe-yolov8` dejara de estar disponible, el
respaldo es cualquier YOLOv8 con clases `Hard_hat`, `Vest`, `Worker`,
`No-Helmet`, `No-Vest`; solo hay que ajustar `RAW_TO_CANONICAL` en el servicio de
inferencia y volver a correr `validate_model.py`.
