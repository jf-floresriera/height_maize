# Vectores del proyecto (opcionales, se digitalizan en QGIS)

Todos en GeoPackage (`.gpkg`). El CRS puede ser cualquiera: el código los reproyecta a EPSG:9377.
Estos archivos **no se suben a GitHub** (están en `.gitignore`); viven junto a los datos.

| Archivo | Geometría | Campos | Para qué |
|---|---|---|---|
| `aoi.gpkg` | Polígono | — | Limitar el área de trabajo (si no existe: intersección de rasters) |
| `parcelas.gpkg` | Polígonos | `plot_id` (texto) | Unidades para métricas de altura. Sin este archivo se usan celdas de 5 m |
| `parches_validacion.gpkg` | Polígonos | — | Suelo desnudo en septiembre RESERVADO: nunca entra al MDT; mide el error del cero |
| `zonas_estables.gpkg` | Polígonos | — | Superficies que no cambian entre mayo y septiembre: vía asfaltada, techos, placas |
| `caminos.gpkg` | Líneas | — | Eje de caminos y calles internas, para los perfiles transversales |

Consejos:
- Parches de validación: 10–30 parches de 1–4 m², repartidos por todo el lote (calles, bordes, claros).
- Zonas estables: superficies duras y planas; evite bordes de techos y sombras de árboles.
- Caminos: dibuje la línea sobre el eje; el ancho se configura en `config/project.yaml` (`roads.half_width_m`).
