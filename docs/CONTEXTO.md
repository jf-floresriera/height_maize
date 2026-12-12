# Contexto técnico y diagnóstico de datos

Fecha del diagnóstico: 2026-12-11.

## Equipo y vuelos

- Dron DJI Mavic 3M: RGB 20 MP (5280×3956, f = 12,29 mm) + multiespectral 4 bandas (G, R, RE, NIR; 2592×1944), RTK.
- Altura de vuelo ≈ 50–55 m. GSD RGB ≈ 1,5 cm; GSD multiespectral ≈ 2,5 cm.
- Posicionamiento: RTK FIX (`50,Q` en el `.MRK`) en las 161 capturas del vuelo 047. La altitud del EXIF de las fotos (p. ej. 1133,485 m) coincide con `Ellh` del MRK: son **alturas elipsoidales**.

## Inventario de datos (no versionados)

| Archivo | Qué es | CRS / GSD | Notas |
|---|---|---|---|
| `DEM_V0.tif` | MDS de Metashape 1.8.4, vuelo **8-may-2026** (lotes sin cultivo) | EPSG:4326, 5,94 cm | NoData −32767; alturas elipsoidales ≈ 1083 m; error de cámara Z 2,85 cm |
| `Ortom_V0.tif` | Ortho RGB del mismo vuelo | EPSG:4326, 1,49 cm | banda 4 = alfa, sin NoData declarado |
| `V13_ORTHOMOSAICO-multiespectral.tif` | Ortho multiespectral, vuelo 13 (**4-sep-2026**) | EPSG:3115, 2,4 cm | bandas G, R, RE, NIR + alfa (orden inferido); relleno 65535 **no declarado** |
| `ORTHO_CORTADOS.zip` | Recortes de una subparcela, Vuelo_1 a Vuelo_13 (falta el 9) | 1–12 EPSG:4326, 13 EPSG:3115 | NoData 9999 en uint16; mediana NDVI 0,16 → 0,95 → 0,44 (ciclo completo) |
| `DJI_202609041144_047_Lorenza/` | Fotos crudas 4-sep | — | 161 RGB completas; multiespectral incompleto (68/161 capturas con 4 bandas) |
| `DJI_..._046/`, `_048/` | 9 y 3 capturas | — | pruebas / parciales |
| `Report_V0*.pdf` | Reportes Metashape | — | Multiespectral: error de cámara 22,9 cm (Z 16 cm), no usar para alturas |
| `VO_INIDICES.qgz` | Proyecto QGIS | EPSG:4326 | NDVI/GNDVI apuntan a archivos temporales de otro equipo (perdidos) |

## Hallazgos que definen el diseño

1. **El vuelo de mayo es el MDT.** En mayo los lotes estaban en suelo desnudo o preparado, así que su MDS (sin casas, árboles ni pasto) es el terreno real. Es más confiable que interpolar suelo bajo un dosel de maíz.
2. **No existía MDS de septiembre.** Se genera con OpenDroneMap desde las 161 fotos RGB (no se usa el bloque multiespectral para alturas: su error en Z es de 16 cm).
3. **El maíz de septiembre está seco.** Su NDVI (0,2–0,4) se confunde con el suelo. Por eso los candidatos a suelo del MDT B combinan NDVI con el **mínimo local del MDS** (geometría), y no se usa un umbral NDVI solo.
4. **Datum vertical coherente.** Mayo (Metashape, EXIF RTK) y septiembre (ODM, EXIF RTK) están en alturas elipsoidales. Igual se mide y corrige el sesgo residual en zonas estables (`coreg`).
5. **CRS mezclados.** EPSG:4326 (grados, píxel no cuadrado) y EPSG:3115. Todo se reproyecta a **EPSG:9377** (MAGNA-SIRGAS Origen Nacional, oficial) sobre una grilla de 5 cm con origen múltiplo del píxel.
6. **NoData.** El multiespectral rellena con 65535 sin declararlo y `Ortom_V0` depende de su banda alfa. `grid.warp_to_grid` remuestrea la alfa con `average` y conserva solo los píxeles 100 % válidos, así el relleno no contamina los bordes.
7. **Rendimiento.** Los TIF de 1,3 GB vienen en mosaicos (*tiled*), con LZW y overviews. GDAL los remuestrea por bloques sin cargarlos enteros. En Colab conviene copiar a `/content` primero (`io.sync_to_local`).

## Decisiones de método

| Tema | Decisión | Por qué |
|---|---|---|
| MDT principal | A: MDS de mayo − objetos (top-hat 8 m, > 0,30 m) − vegetación (ExG > 0,15), huecos rellenados | El suelo se vio directamente |
| Umbral ExG | 0,15 (el suelo de mayo tiene ExG de 0,0–0,10) | Con 0,05 se excluía todo el lote norte |
| Manchas pequeñas | Apertura de 0,5 m antes del buffer | Sin ella, maleza en hilera vaciaba lotes enteros |
| MDT final | **A2** = A + residuo suave (MDS sept − A en suelo visible de sept, celdas de 10 m, ≥ 200 px, recortado a ±15 cm, solo en los lotes) | Corrige cambios reales del suelo (labranza, compactación) sin dejar entrar falso suelo del dosel |
| MDT de control | B: suelo visible en sept (NDVI < 0,25, ≤ 10 cm sobre el mínimo local de 3 m y rugosidad < 4 cm en 1 m), agregado a 1 m · C: CSF sobre la nube `.laz` | Verifican que el suelo no cambió. La rugosidad descarta claros dentro del dosel que parecen suelo |
| Validación | Bloques de 4 m (20 %) de suelo reservados + parches del usuario, **solo dentro de los lotes** | Bloques espaciales: evita autocorrelación. C y ODM no son independientes (salen de la misma nube que el MDS) |
| Zona de lotes | Suelo desnudo en mayo, apertura y erosión de 1 m, bloques ≥ 3000 m² | Deja fuera casas, árboles, calles y bordes del mosaico |
| Caminos | Transectos cada 5 m; si \|camino − suelo vecino\| > 3 cm se excluyen del MDT B | Caminos compactados o elevados sesgan el cero |
| Métricas | P90/P95/P98/P99 además de media/mediana | La fotogrametría subestima las puntas de las hojas y la espiga |

## Resultados (vuelo 047, 4-sep-2026)

Validación del cero en los bloques de suelo reservados dentro de los lotes (n = 16 627 píxeles de 5 cm):

| MDT | Sesgo | RMSE | NMAD |
|---|---|---|---|
| A (mayo) | +7,4 cm | 9,9 cm | 1,5 cm |
| **A2 (elegido)** | **+0,4 cm** | **6,5 cm** | **1,3 cm** |
| B (suelo sept) | −0,1 cm | 6,2 cm | 1,9 cm |

B solo sirve donde el suelo se ve; bajo el dosel interpola y subestima, por eso no es el MDT final.

- Área con cultivo medida: 1,45 ha. Altura mediana 2,40 m; P95 3,06 m; P98 3,20 m.
- 616 unidades de 5 m: P95 medio 2,68 m (rango 5–95 % de 2,16 a 3,25 m); cobertura media 91 %.
- Relación P95–NDVI: R² = 0,02. Con el maíz senescente el NDVI ya no refleja la altura.
- Falta: alturas medidas en campo para calibrar (`field/alturas_campo_PLANTILLA.csv`).

### Por lote

| Lote | Área | Altura media | Mediana | P5 – P95 |
|---|---|---|---|---|
| Lote 1 (norte) | 0,66 ha | 2,69 m | 2,75 m | 2,01 – 3,19 m |
| Lote 2 (sur) | 0,93 ha | 2,20 m | 2,23 m | 1,67 – 2,66 m |

## Control de calidad (revisión del 11-dic-2026)

| Chequeo | Resultado | Lectura |
|---|---|---|
| Calibración radiométrica del multiespectral | Árboles: R 0,045, NIR 0,41, NDVI 0,79 · techos: bandas ≈ 0,45, NDVI 0,04 · suelo: NDVI 0,23 (escala DN / 32 768) | Ortomosaico en reflectancia; no hace falta normalizar más |
| Desplazamiento horizontal mayo → sept (casas y caminos) | 3 cm N, 5 cm E (mediana) | RTK coherente; efecto en altura < 1 mm |
| Desplazamiento multiespectral → RGB sept | 1–9 cm | Índices y alturas caen en el mismo sitio |
| Sesgo vertical en zonas estables | +2,0 cm (corregido) | — |
| Píxeles con altura < −0,10 m / > 4 m en lotes | 0,17 % / 0,03 % | Sin artefactos importantes |
| MDT C (CSF) y MDT de ODM | Altura mediana ≈ 0,1 m en lotes | Bajo maíz denso la nube no ve el suelo: descartados |
| `coreg.horizontal` (correlación de fase sobre todo el MDS) | No converge (dx = dy = 0, error 1,0) | El cultivo cambió entre vuelos; medir en ventanas con estructuras fijas |

**Limitación principal.** El suelo visible en septiembre está casi todo fuera de los lotes (patios, prados, potrero norte). Dentro de los lotes solo hay franjas de borde:

- **Lote 2:** cero bien validado. Mediana +0,6 cm; P5–P95 de −1,7 a +2,9 cm.
- **Lote 1:** casi no tiene suelo reservado, y lo poco que hay es disperso (desviación estándar 37 cm). Su ajuste A2 se apoya en pocas celdas.

Para cerrar la validación hacen falta:

- parches de suelo desnudo marcados en campo dentro del lote 1 (`vector/parches_validacion.gpkg`);
- alturas de planta medidas el día del vuelo.
