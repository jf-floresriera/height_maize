# height_maize: altura de maíz con dron DJI Mavic 3M

Pipeline reproducible para medir la altura de planta de maíz en la Finca La Lorenza:

```
CHM = MDS (vuelo con cultivo, 4-sep-2026)  −  MDT (vuelo sin cultivo, 8-may-2026)
```

- **Fotogrametría sin Metashape:** OpenDroneMap (libre) genera el MDS, el ortomosaico y la nube de puntos.
- **Todo lo demás en Python:** local (Windows/Linux) o Google Colab + Drive.
- **Validación del nivel cero** con suelo desnudo reservado (meta: sesgo ≈ 0, RMSE ≤ 5 cm).
- **Métricas por parcela:** media, mediana, DE, P90, P95, P98, P99 y cobertura, más NDVI, NDRE y GNDVI, y correlaciones con datos de campo.

## Estructura

```
config/project.yaml      rutas, CRS (EPSG:9377), umbrales: lo único que se edita
src/maizeh/              paquete Python
  grid.py                grilla común + reproyección exacta (NoData / alfa / 65535)
  indices.py             NDVI, NDRE, GNDVI, ExG, candidatos a suelo
  dtm.py                 MDT A (vuelo sin cultivo) · B (suelo visible) · C (nube, CSF)
  coreg.py               sesgo vertical entre fechas en zonas estables
  roads.py               perfiles transversales de caminos
  chm.py                 CHM y validación del cero
  zonal.py               métricas por parcela
  stats.py               R², RMSE, MAE, correlaciones
  pipeline.py            orquestación de pasos
scripts/run_pipeline.py  ejecución por línea de comandos
scripts/odm/             fotogrametría con OpenDroneMap (Windows nativo o Docker)
notebooks/               00 a 05, para Colab o Jupyter local
docs/                    CONTEXTO.md (diagnóstico), PASOS.md (cómo correrlo), PLAN.md
vector/  field/          plantillas: parcelas, parches de validación, alturas de campo
tests/                   pruebas con datos sintéticos (pytest)
```

Los **datos no van al repositorio** (7+ GB, repo público). Viven en la carpeta de datos local o en Google Drive.

## Inicio rápido (local)

```bash
pip install -r requirements.txt
python scripts/run_pipeline.py --data-root "H:/Drone_valle"      # todos los pasos
python scripts/run_pipeline.py --steps grid prepare dtm_a        # pasos sueltos
pytest -q tests
```

## Inicio rápido (Colab)

Abra `notebooks/00_setup_colab.ipynb`. El notebook monta Drive, clona el repo, instala dependencias y **copia los rasters a `/content/data`**: leerlos directamente de Drive es muy lento.

## Flujo

| Paso | Qué hace | Entrada | Salida (`outputs/`) |
|---|---|---|---|
| 0 | Fotogrametría (ODM) | fotos RGB 4-sep | `odm/sept_047/odm_dem/dsm.tif`, `.laz` |
| grid | Grilla común | footprints | `grid.json` |
| prepare | Alinear todo a la grilla | DEM, RGB, MS, MDS | `aligned/*.tif`, NDVI/NDRE/GNDVI |
| dtm_a | MDT del vuelo sin cultivo | DEM + RGB de mayo | `aligned/dtm_A.tif` |
| roads | Perfiles de caminos | `caminos.gpkg` | `roads_summary.csv`, figura |
| ground | Suelo visible en septiembre + reserva | MDS, NDVI | `ground_train/holdout.tif` |
| coreg | Sesgo vertical mayo vs. sept | zonas estables | `coreg.json` |
| dtm_b | MDT de control: suelo visible en sept | MDS, NDVI | `dtm_B.tif` |
| dtm_a2 | **MDT final**: A + ajuste suave con el suelo de sept | `dtm_A`, suelo sept | `dtm_A2.tif` |
| dtm_c | MDT de control: CSF sobre la nube | `.laz` | `dtm_C.tif` |
| chm | CHM + validación del cero | MDS − MDT | `chm_*.tif`, `validacion_cero.csv` |
| zonal | Métricas por parcela | CHM, índices | `metricas_parcelas.csv/.gpkg` |
| stats | Correlaciones | métricas, campo | `correlacion_*.csv`, `ajuste_campo.csv` |

Mapas A3 (escala 1:2000, con todos los elementos cartográficos): `python scripts/make_maps.py` → `outputs/mapas/`.

Detalles y decisiones técnicas: [docs/CONTEXTO.md](docs/CONTEXTO.md) · Paso a paso: [docs/PASOS.md](docs/PASOS.md) · Plan: [docs/PLAN.md](docs/PLAN.md)
