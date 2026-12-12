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
| MDT de control | B: suelo visible en sept (NDVI < 0,25 y ≤ 10 cm sobre el mínimo local de 3 m), agregado a 1 m · C: CSF sobre la nube `.laz` | Verifican que el suelo no cambió entre mayo y septiembre |
| Validación | Bloques de 4 m (20 %) de suelo reservados + parches del usuario | Bloques espaciales: evita autocorrelación |
| Caminos | Transectos cada 5 m; si \|camino − suelo vecino\| > 3 cm se excluyen del MDT B | Caminos compactados o elevados sesgan el cero |
| Métricas | P90/P95/P98/P99 además de media/mediana | La fotogrametría subestima las puntas de las hojas y la espiga |
