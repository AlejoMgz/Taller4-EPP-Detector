# Evidencias de validación del modelo

Contenido generado por `backend/scripts/validate_model.py` el **2026-12-07**.

## Archivos

| Archivo | Qué es |
|---|---|
| `entrada_*.jpg` | Imágenes originales usadas como entrada |
| `resultado_*.json` | Respuesta con la estructura del contrato (`docs/contrato_api.md`) |
| `anotado_*.jpg` | La misma imagen con las cajas que dibujó Ultralytics |

## Imágenes y licencias

| Archivo | Autor | Licencia | Fuente |
|---|---|---|---|
| `entrada_01_obrero_casco.jpg` | Saad Akhtar | [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/) | [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Construction_Worker_-_Flickr_-_Saad.Akhtar.jpg) |
| `entrada_02_via.jpg` | Silar | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:02018_0165_Stra%C3%9Fenarbeiter.jpg) |
| `entrada_03_obra.jpg` | Gobierno de la Ciudad de Buenos Aires | [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/) | [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:10-01-19_Mauricio_Macri-_Recorrido_por_obra_de_av._Patricios_(4291254782).jpg) |
| `entrada_04_casco_visor.jpg` | Hong Kong Free Press | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:A_worker_wears_a_helmet_and_visor_at_a_Hong_Kong_construction_site_during_a_heatwave.jpg) |

Las imágenes se usan únicamente como evidencia académica, con atribución. No se
redistribuyen con fines comerciales.

## Cómo regenerar

```powershell
# desde la raíz del repositorio, con el entorno virtual activo
python backend\scripts\validate_model.py
```

## Resultados resumidos

| Imagen | Personas | Estado | Faltantes | Inferencia |
|---|---|---|---|---|
| 01 | 1 | `non_compliant` | `vest` | 4385 ms (frío) |
| 02 | 1 | `compliant` | — | 281 ms |
| 03 | 7 | `non_compliant` | `helmet`, `vest` | 448 ms |
| 04 | 1 | `non_compliant` | `vest` | 347 ms |

> Son cuatro casos de prueba de humo, **no** un benchmark. El análisis completo
> está en [`../modelo_ia.md`](../modelo_ia.md).
