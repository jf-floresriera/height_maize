<p align="center"><img src="docs/readme/banner.svg" alt="Altura de maíz con dron: CHM = MDS − MDT" width="100%"></p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white">
  <img alt="OpenDroneMap" src="https://img.shields.io/badge/OpenDroneMap-3.6.2-10B981">
  <img alt="Dron" src="https://img.shields.io/badge/DJI-Mavic%203M%20RTK-0B1220">
  <img alt="CRS" src="https://img.shields.io/badge/CRS-EPSG%3A9377-06B6D4">
  <img alt="Pruebas" src="https://img.shields.io/badge/pruebas-8%20aprobadas-A3E635">
  <img alt="Software libre" src="https://img.shields.io/badge/software-100%25%20libre-EC4899">
</p>

<p align="center">
  <a href="https://raw.githack.com/jf-floresriera/height_maize/main/presentacion/index.html"><b>▶ Presentación interactiva (30 diapositivas)</b></a> ·
  <a href="docs/mapas/atlas_mapas.pdf"><b>📄 Atlas de 21 mapas (PDF)</b></a> ·
  <a href="#galería-de-mapas"><b>🗺️ Galería</b></a> ·
  <a href="#resultados-por-lote"><b>📊 Resultados por lote</b></a> ·
  <a href="#metodología"><b>🔬 Metodología</b></a>
</p>

---

## Resumen

Se midió la **altura de planta de maíz** en dos lotes de la Finca La Lorenza (El Cerrito, Valle del Cauca, Colombia). Se usaron dos vuelos con un dron DJI Mavic 3M con RTK:

- **Superficie con cultivo:** vuelo del 4 de septiembre de 2026, con el maíz en senescencia, procesado con OpenDroneMap.
- **Terreno:** vuelo del 8 de mayo de 2026, antes de la siembra, con el suelo desnudo.

La resta de ambos modelos da la altura del dosel (CHM) a 5 cm de píxel. El nivel cero se validó con bloques de suelo reservados:

- En el **Lote 2** el error fue de 2,1 cm (RMSE) y 1,2 cm (NMAD).
- En los dos lotes juntos el RMSE fue de 6,5 cm, con un sesgo de 0,4 cm.

| Lote | Área | Altura mediana | P95 |
|---|---|---|---|
| Lote 1 | 0,66 ha | 2,75 m | 3,19 m |
| Lote 2 | 0,93 ha | 2,24 m | 2,66 m |

En este estado del cultivo, la altura no se relaciona con el NDVI (R² = 0,02). Todo el proceso usa software libre y es reproducible.

<p align="center"><img src="docs/readme/indicadores.svg" alt="Indicadores clave" width="100%"></p>

---

## Resultados por lote

<p align="center"><img src="docs/readme/lotes.svg" alt="Comparación de altura entre lotes" width="100%"></p>

| Variable | Lote 1 (norte) | Lote 2 (sur) |
|---|---:|---:|
| Área del lote · largo × ancho | 0,66 ha · 126 × 64 m | 0,93 ha · 195 × 63 m |
| Área con cultivo · cobertura del dosel | 0,60 ha · 90,6 % | 0,84 ha · 90,7 % |
| **Altura mediana (P50)** | **2,75 m** | **2,24 m** |
| Media ± desviación estándar | 2,69 ± 0,38 m | 2,20 ± 0,33 m |
| Coeficiente de variación | 14,1 % | 14,9 % |
| P5 · P25 · P75 | 2,02 · 2,51 · 2,93 m | 1,67 · 2,04 · 2,42 m |
| **P90 · P95 · P98 · P99** | 3,09 · **3,19** · 3,28 · 3,33 m | 2,57 · **2,66** · 2,76 · 2,83 m |
| Superficie con más de 2,5 m de altura | 75,9 % | 15,8 % |
| NDVI · NDRE · GNDVI (mediana) | 0,33 · 0,17 · 0,48 | 0,51 · 0,22 · 0,53 |
| Desnivel del terreno · pendiente | 0,54 m · 3,0 % | 1,98 m · 2,0 % |
| Ajuste del terreno (MDT A2) | +5,3 cm | +7,7 cm |
| Suelo reservado para validar | 1,7 m² ⚠️ | 40,7 m² ✅ |
| Error del cero: mediana · RMSE · NMAD | −8,4 · 30,1 · 4,9 cm | 0,7 · 2,1 · 1,2 cm |
| Unidades de 5 m · P95 medio | 251 · 2,97 ± 0,24 m | 362 · 2,48 ± 0,25 m |

**Lectura de los resultados:**
- **Lote 1:** es unos 50 cm más alto y está más seco (NDVI 0,33), señal de que va más avanzado en su ciclo.
- **Lote 2:** es más bajo y conserva más verde (NDVI 0,51).
- **Validación del cero:** en el Lote 2 es muy buena. En el Lote 1 casi no se ve suelo bajo el maíz, así que su cero es menos seguro.

<table>
<tr>
<td width="50%"><a href="docs/mapas/lote1_altura.jpg"><img src="docs/mapas/lote1_altura.jpg" alt="Altura del Lote 1"></a></td>
<td width="50%"><a href="docs/mapas/lote2_altura.jpg"><img src="docs/mapas/lote2_altura.jpg" alt="Altura del Lote 2"></a></td>
</tr>
</table>

---

## Galería de mapas

Hay **21 hojas A3 a escala 1:2.000**, todas con los mismos elementos cartográficos:
- marco con coordenadas en EPSG:9377 y cuadrícula;
- flecha de norte, escala gráfica y escala numérica;
- leyenda y mapas de localización (Colombia, Valle del Cauca y El Cerrito);
- límites de los lotes;
- metadatos: sistema de referencia, fuentes, autor y fecha;
- tabla e histograma por lote.

Haz clic en una miniatura para abrir la hoja en alta resolución. Todas están también en el **[atlas PDF](docs/mapas/atlas_mapas.pdf)**.

| | | |
|:---:|:---:|:---:|
| [<img src="docs/mapas/mini/01_ortomosaico_sept.jpg" width="260"><br>**1** Ortomosaico septiembre](docs/mapas/01_ortomosaico_sept.jpg) | [<img src="docs/mapas/mini/02_ortomosaico_mayo.jpg" width="260"><br>**2** Ortomosaico mayo](docs/mapas/02_ortomosaico_mayo.jpg) | [<img src="docs/mapas/mini/03_falso_color.jpg" width="260"><br>**3** Falso color NIR-R-G](docs/mapas/03_falso_color.jpg) |
| [<img src="docs/mapas/mini/04_mdt.jpg" width="260"><br>**4** Terreno (MDT)](docs/mapas/04_mdt.jpg) | [<img src="docs/mapas/mini/05_mds.jpg" width="260"><br>**5** Superficie (MDS)](docs/mapas/05_mds.jpg) | [<img src="docs/mapas/mini/06_altura_dosel.jpg" width="260"><br>**6** Altura del dosel](docs/mapas/06_altura_dosel.jpg) |
| [<img src="docs/mapas/mini/07_clases_altura.jpg" width="260"><br>**7** Clases de altura](docs/mapas/07_clases_altura.jpg) | [<img src="docs/mapas/mini/08_p95_unidades.jpg" width="260"><br>**8** P95 por unidad](docs/mapas/08_p95_unidades.jpg) | [<img src="docs/mapas/mini/09_p90_unidades.jpg" width="260"><br>**9** P90 por unidad](docs/mapas/09_p90_unidades.jpg) |
| [<img src="docs/mapas/mini/10_p98_unidades.jpg" width="260"><br>**10** P98 por unidad](docs/mapas/10_p98_unidades.jpg) | [<img src="docs/mapas/mini/11_mediana_unidades.jpg" width="260"><br>**11** Mediana por unidad](docs/mapas/11_mediana_unidades.jpg) | [<img src="docs/mapas/mini/12_media_unidades.jpg" width="260"><br>**12** Media por unidad](docs/mapas/12_media_unidades.jpg) |
| [<img src="docs/mapas/mini/13_variabilidad_unidades.jpg" width="260"><br>**13** Variabilidad](docs/mapas/13_variabilidad_unidades.jpg) | [<img src="docs/mapas/mini/14_cobertura_unidades.jpg" width="260"><br>**14** Cobertura del dosel](docs/mapas/14_cobertura_unidades.jpg) | [<img src="docs/mapas/mini/15_indice_ndvi.jpg" width="260"><br>**15** NDVI](docs/mapas/15_indice_ndvi.jpg) |
| [<img src="docs/mapas/mini/16_indice_ndre.jpg" width="260"><br>**16** NDRE](docs/mapas/16_indice_ndre.jpg) | [<img src="docs/mapas/mini/17_indice_gndvi.jpg" width="260"><br>**17** GNDVI](docs/mapas/17_indice_gndvi.jpg) | [<img src="docs/mapas/mini/18_indice_savi.jpg" width="260"><br>**18** SAVI](docs/mapas/18_indice_savi.jpg) |
| [<img src="docs/mapas/mini/19_indice_osavi.jpg" width="260"><br>**19** OSAVI](docs/mapas/19_indice_osavi.jpg) | [<img src="docs/mapas/mini/20_indice_exg.jpg" width="260"><br>**20** ExG (RGB)](docs/mapas/20_indice_exg.jpg) | [<img src="docs/mapas/mini/21_suelo_validacion.jpg" width="260"><br>**21** Suelo de validación](docs/mapas/21_suelo_validacion.jpg) |

---

## Metodología

<p align="center"><img src="docs/readme/flujo.svg" alt="Flujo del método" width="100%"></p>

```mermaid
flowchart LR
  A[161 fotos RGB<br/>4-sep · RTK] --> B[OpenDroneMap<br/>nube 42 M puntos]
  B --> C[MDS 2,5 cm]
  D[Vuelo 8-may<br/>sin cultivo] --> E[MDT A<br/>top-hat + ExG]
  C --> F[Suelo visible sept.<br/>NDVI · mínimo local · rugosidad]
  E --> G[MDT A2<br/>ajuste suave ±15 cm]
  F --> G
  C --> H[CHM = MDS − MDT A2]
  G --> H
  F --> V[Validación<br/>bloques 4 m 80/20]
  H --> V
  H --> M[Métricas por lote<br/>y por celda de 5 m]
  M --> R[21 mapas · presentación<br/>estadísticas]
```

### 1. Adquisición

| Parámetro | Vuelo de terreno | Vuelo de cultivo |
|---|---|---|
| Fecha | 8 de mayo de 2026 (sin cultivo) | 4 de septiembre de 2026 (maíz maduro) |
| Plataforma | DJI Mavic 3M | DJI Mavic 3M |
| Sensor usado | RGB 20 MP, 4/3 CMOS, f = 12,29 mm | RGB 20 MP + multiespectral G, R, RE, NIR (5 MP) |
| Altura de vuelo · GSD | 55,6 m · 1,49 cm | ≈ 55 m · 1,5 cm (RGB) y 2,5 cm (MS) |
| Posicionamiento | RTK | RTK fijo en 161/161 fotos (Q = 50) |
| Procesamiento | Agisoft Metashape 1.8.4 | OpenDroneMap 3.6.2 (RGB) · Metashape (MS) |
| Alturas | Elipsoidales (GRS80) | Elipsoidales (GRS80) |

### 2. Fotogrametría

OpenDroneMap procesó las 161 fotos con estos parámetros:

```
--pc-quality high --feature-quality high --dsm --dtm
--dem-resolution 2.5 --orthophoto-resolution 1.5
```

Salida: nube densa de 42 millones de puntos (UTM 18N), MDS a 2,5 cm y ortomosaico a 1,5 cm.

### 3. Integración espacial

Todas las capas se reproyectan a una grilla común **MAGNA-SIRGAS 2018 / Origen-Nacional (EPSG:9377)** de 5 cm, con origen alineado al píxel. Detalles:
- **Multiespectral:** el relleno 65535 se trata como NoData.
- **Bandas alfa:** se remuestrean con promedio y solo se conservan los píxeles 100 % válidos.
- **Desfase entre vuelos:** 3–5 cm en horizontal, medido en casas y caminos. El vertical, +2,0 cm en zonas estables, se corrige.

### 4. Modelo digital del terreno (MDT A → A2)

1. **MDT A.** Se toma el MDS de mayo y se le quitan dos cosas:
   - objetos: filtro morfológico *top-hat* con ventana de 8 m y altura mayor de 0,30 m;
   - vegetación: ExG > 0,15, con apertura de 0,5 m y un margen de 0,5 m.

   Los huecos se rellenan por interpolación.
2. **Suelo visible en septiembre.** Un píxel cuenta como suelo si cumple tres condiciones: NDVI < 0,25, a no más de 10 cm del mínimo local en 3 m, y rugosidad < 4 cm en 1 m.
3. **MDT A2.** Se calcula el residuo (MDS de septiembre − MDT A) sobre el suelo visible y se agrega en celdas de 10 m con al menos 200 píxeles. Se descartan las celdas con |residuo| > 0,30 m, se limita el ajuste a ±15 cm y se interpola de forma suave.

### 5. Altura del dosel (CHM)

`CHM = MDS(sept) − MDT A2`. Se considera cultivo todo valor entre 0,20 y 4,0 m dentro de la zona de lotes. La zona de lotes es:
- suelo desnudo en mayo,
- con apertura y erosión de 1 m,
- en bloques de al menos 3.000 m².

### 6. Validación del nivel cero

El suelo visible se divide en bloques espaciales de 4 m: un 80 % se usa para el ajuste y un 20 % se reserva (semilla 42). Sobre el suelo reservado la altura debería ser cero.

Se reportan sesgo, mediana, RMSE, MAE y NMAD (Höhle & Höhle, 2009). Los MDT derivados de la misma nube (CSF y SMRF de ODM) no se usan como referencia independiente.

### 7. Métricas

**Por lote y por celda de 5 m** (con al menos 100 píxeles de cultivo) se calculan:
- media, desviación estándar y coeficiente de variación;
- percentiles P1–P99 y cobertura;
- medianas de NDVI, NDRE, GNDVI, SAVI y OSAVI.

**¿Por qué P95?** La fotogrametría subestima las puntas delgadas del dosel. Por eso P95 se toma como la altura representativa (Bendig et al., 2014; Malambo et al., 2018).

### 8. Control de calidad

| Prueba | Resultado | Estado |
|---|---|:---:|
| Calibración radiométrica (multiespectral) | Árboles NDVI 0,79 (R 0,045, NIR 0,41) · techos NDVI 0,04 · suelo 0,23 | ✅ |
| Alineación horizontal mayo → septiembre | 3 cm N, 5 cm E (mediana, estructuras fijas) | ✅ |
| Multiespectral ↔ RGB de septiembre | 1–9 cm | ✅ |
| Sesgo vertical en zonas estables | +2,0 cm, corregido | ✅ |
| Píxeles < −0,10 m / > 4 m en lotes | 0,17 % / 0,03 % | ✅ |
| MDT desde la nube (CSF, SMRF) | Bajo el maíz denso no ve el suelo: altura ≈ 0,1 m | ❌ descartado |
| Suelo de referencia en el Lote 1 | Solo 1,7 m² | ⚠️ |

---

## Limitaciones y próximos pasos

- **Calibración en campo.** La fotogrametría tiende a subestimar la espiga. Hace falta medir al menos 30 plantas por lote el día del vuelo; la plantilla está en [`field/alturas_campo_PLANTILLA.csv`](field/alturas_campo_PLANTILLA.csv).
- **Lote 1.** Se necesitan parches de suelo desnudo marcados en campo ([`vector/README.md`](vector/README.md)).
- **Serie temporal.** Repetir los vuelos en el ciclo permite ajustar una curva de crecimiento (logística o Gompertz) y estimar biomasa y rendimiento.

---

## Reproducir

```bash
pip install -r requirements.txt
python scripts/run_pipeline.py --data-root "H:/Drone_valle"   # grilla → MDT → CHM → validación → métricas
python scripts/lot_stats.py                                   # estadísticas y mapas por lote
python scripts/make_figures.py                                # gráficas y resumen
python scripts/make_maps.py                                   # 21 mapas A3 + atlas PDF
python scripts/build_presentation.py                          # presentacion/index.html autocontenido
python scripts/make_readme_assets.py                          # SVG animados de este README
pytest -q tests
```

En Colab, usa `notebooks/00_setup_colab.ipynb`: monta Drive y copia los rasters a `/content` antes de procesar. La fotogrametría se explica en [docs/PASOS.md](docs/PASOS.md).

<details>
<summary><b>Flujo del pipeline paso a paso</b></summary>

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
| zonal | Métricas por celda | CHM, índices | `metricas_parcelas.csv/.gpkg` |
| stats | Correlaciones | métricas, campo | `correlacion_*.csv`, `ajuste_campo.csv` |

</details>

<details>
<summary><b>Estructura del repositorio</b></summary>

```
config/project.yaml        rutas, CRS (EPSG:9377) y umbrales: lo único que se edita
src/maizeh/                paquete Python (grid, indices, dtm, coreg, chm, zonal, stats, lots, pipeline)
scripts/                   pipeline, mapas, estadísticas por lote, presentación, README
scripts/odm/               fotogrametría con OpenDroneMap (Windows nativo o Docker)
presentacion/index.html    presentación autocontenida (HTML/CSS/JS, sin dependencias)
docs/mapas/                21 mapas A3 (JPG), atlas PDF y mapas por lote
docs/readme/               SVG animados de este README
docs/                      CONTEXTO.md (diagnóstico y control de calidad), PASOS.md, PLAN.md, PRESENTACION.md
notebooks/                 00 a 05 (Colab o Jupyter)
vector/  field/            plantillas de parcelas, parches de validación y alturas de campo
tests/                     pruebas con datos sintéticos (pytest)
```

Los datos crudos (fotos, ortomosaicos y modelos, más de 7 GB) **no se versionan**.

</details>

---

## Cómo citar

> Flores-Riera, Jesús Enrique, Rodríguez-Valencia, José Ignacio, Mancipe, Diego Alejandro, y Mondragon, Andres. (2026). height_maize: altura de planta de maíz con dron (DJI Mavic 3M) mediante CHM = MDS − MDT y software libre (Versión 0.2) [Software]. GitHub. https://github.com/jf-floresriera/height_maize

## Referencias

- Barnes, E. M., Clarke, T. R., Richards, S. E., Colaizzi, P. D., Haberland, J., Kostrzewski, M., Waller, P., Choi, C., Riley, E., Thompson, T., Lascano, R. J., Li, H., & Moran, M. S. (2000). Coincident detection of crop water stress, nitrogen status and canopy density using ground-based multispectral data. En *Proceedings of the Fifth International Conference on Precision Agriculture*. ASA-CSSA-SSSA.
- Bendig, J., Bolten, A., Bennertz, S., Broscheit, J., Eichfuss, S., & Bareth, G. (2014). Estimating biomass of barley using crop surface models (CSMs) derived from UAV-based RGB imaging. *Remote Sensing, 6*(11), 10395–10412. https://doi.org/10.3390/rs61110395
- Gitelson, A. A., Kaufman, Y. J., & Merzlyak, M. N. (1996). Use of a green channel in remote sensing of global vegetation from EOS-MODIS. *Remote Sensing of Environment, 58*(3), 289–298. https://doi.org/10.1016/S0034-4257(96)00072-7
- Höhle, J., & Höhle, M. (2009). Accuracy assessment of digital elevation models by means of robust statistical methods. *ISPRS Journal of Photogrammetry and Remote Sensing, 64*(4), 398–406. https://doi.org/10.1016/j.isprsjprs.2009.02.003
- Huete, A. R. (1988). A soil-adjusted vegetation index (SAVI). *Remote Sensing of Environment, 25*(3), 295–309. https://doi.org/10.1016/0034-4257(88)90106-X
- Malambo, L., Popescu, S. C., Murray, S. C., Putman, E., Pugh, N. A., Horne, D. W., Richardson, G., Sheridan, R., Rooney, W. L., Avant, R., Vidrine, M., McCutchen, B., Baltensperger, D., & Bishop, M. (2018). Multitemporal field-based plant height estimation using 3D point clouds generated from small unmanned aerial systems high-resolution imagery. *International Journal of Applied Earth Observation and Geoinformation, 64*, 31–42. https://doi.org/10.1016/j.jag.2017.08.014
- OpenDroneMap Authors. (2026). *ODM: A command line toolkit to generate maps, point clouds, 3D models and DEMs from drone, balloon or kite images* (Versión 3.6.2) [Software]. https://github.com/OpenDroneMap/ODM
- Rondeaux, G., Steven, M., & Baret, F. (1996). Optimization of soil-adjusted vegetation indices. *Remote Sensing of Environment, 55*(2), 95–107. https://doi.org/10.1016/0034-4257(95)00186-7
- Rouse, J. W., Haas, R. H., Schell, J. A., & Deering, D. W. (1974). Monitoring vegetation systems in the Great Plains with ERTS. En *Third Earth Resources Technology Satellite-1 Symposium* (NASA SP-351, Vol. 1, pp. 309–317). NASA.
- Runfola, D., Anderson, A., Baier, H., Crittenden, M., Dowker, E., Fuhrig, S., Goodman, S., Grimsley, G., Layko, R., Melville, G., Mulder, M., Oberman, R., Panganiban, J., Peck, A., Seitz, L., Shea, S., Slevin, H., Youngerman, R., & Hobbs, L. (2020). geoBoundaries: A global database of political administrative boundaries. *PLoS ONE, 15*(4), e0231866. https://doi.org/10.1371/journal.pone.0231866
- Woebbecke, D. M., Meyer, G. E., Von Bargen, K., & Mortensen, D. A. (1995). Color indices for weed identification under various soil, residue, and lighting conditions. *Transactions of the ASAE, 38*(1), 259–269. https://doi.org/10.13031/2013.27838
- Zhang, W., Qi, J., Wan, P., Wang, H., Xie, D., Wang, X., & Yan, G. (2016). An easy-to-use airborne LiDAR data filtering method based on cloth simulation. *Remote Sensing, 8*(6), 501. https://doi.org/10.3390/rs8060501
