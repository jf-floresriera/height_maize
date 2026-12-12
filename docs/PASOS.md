# Paso a paso

## 0. Fotogrametría del vuelo con cultivo (OpenDroneMap, sin Metashape)

Opción A: **Windows nativo** (recomendada; no necesita Docker ni permisos de administrador)

1. Descargue `ODM_Setup_x.y.z.exe` de <https://github.com/OpenDroneMap/ODM/releases>.
2. Instálelo para su usuario en un disco con espacio (≥ 60 GB libres para 161 fotos):
   `ODM_Setup_3.6.2.exe /VERYSILENT /CURRENTUSER /DIR=E:\ODM`
3. Copie solo las fotos RGB:
   `python scripts/odm/prepare_images.py DJI_202609041144_047_Lorenza E:/odm_projects/sept_047`
4. Ejecute: `scripts\odm\run_odm_windows.bat E:\ODM E:\odm_projects\sept_047`
   (con 16 hilos y 64 GB de RAM tarda del orden de 1–3 h).

Opción B: **Docker**: `bash scripts/odm/run_odm_docker.sh /ruta/odm_projects sept_047`.

Colab no es adecuado para este paso: 12 GB de RAM y sin Docker.

Al terminar, copie a la carpeta de datos (rutas que espera `config/project.yaml`):

```
odm/sept_047/odm_dem/dsm.tif
odm/sept_047/odm_dem/dtm.tif
odm/sept_047/odm_orthophoto/odm_orthophoto.tif
odm/sept_047/odm_georeferencing/odm_georeferenced_model.laz
```

## 1. Instalar el entorno Python

```bash
pip install -r requirements.txt
```

## 2. (Opcional, mejora mucho el resultado) Digitalizar vectores en QGIS

Ver [vector/README.md](../vector/README.md): `parcelas.gpkg`, `parches_validacion.gpkg`, `zonas_estables.gpkg`, `caminos.gpkg`. Datos de campo: [field/README.md](../field/README.md).

## 3. Ejecutar el pipeline

```bash
python scripts/run_pipeline.py --data-root "H:/Drone_valle"
```

o por partes, revisando cada salida:

```bash
python scripts/run_pipeline.py --steps grid prepare dtm_a
python scripts/run_pipeline.py --steps roads ground coreg dtm_b dtm_a2 dtm_c
python scripts/run_pipeline.py --steps chm zonal stats
```

## 4. Revisar resultados (`outputs/`)

| Archivo | Qué mirar |
|---|---|
| `validacion_cero.csv` | `bias` ≈ 0 y `rmse` ≤ 0,05 m en `reserva_auto` y `parches_usuario`. Elegir el MDT con menor RMSE y ponerlo en `dtm.method` |
| `coreg.json` | `offset` (sesgo mayo/sept) y `nmad`. Un offset > 10 cm indica revisar zonas estables |
| `roads_summary.csv`, `figs/perfiles_caminos.png` | Caminos `elevado`/`hundido` quedan fuera del MDT B |
| `aligned/chm_A2.tif` | Abrir en QGIS con rampa 0–3 m (`zona_lotes.tif` marca el área válida) |
| `metricas_parcelas.csv/.gpkg` | `h_p95`, `h_p98` = altura de planta; `cobertura` |
| `correlacion_altura_indices.csv`, `ajuste_campo.csv` | R², RMSE, MAE |

## 5. Ajustes frecuentes (`config/project.yaml`)

- MDT A excluye demasiado → subir `dtm.bare.exg_max` o `min_patch_m`.
- Pocos píxeles de suelo en septiembre → subir `dtm.ground.ndvi_max` (maíz seco) o `local_min_tol_m`.
- Celdas automáticas muy grandes o pequeñas → `metrics.grid_unit_m`.

## 6. Figuras y presentación

```bash
python scripts/lot_stats.py           # estadísticas completas y mapas de detalle por lote
python scripts/make_figures.py        # gráficas y resumen.json en outputs/figs/presentacion
python scripts/make_maps.py           # 21 mapas A3 1:2000 (outputs/mapas/*.png, atlas_mapas.pdf, oscuro/*.jpg)
python scripts/build_presentation.py  # presentacion/index.html autocontenido (incluye la galería de mapas)
python scripts/make_readme_assets.py  # SVG animados del README y mapas publicables en docs/mapas
```

## Limpieza

Los productos intermedios de ODM (carpeta del proyecto en E:) pueden borrarse después de copiar los 4 archivos finales.
