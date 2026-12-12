# Texto base de la presentación

Fuente de contenido de `presentacion/index.html`, que genera `scripts/build_presentation.py` a partir de `outputs/figs/presentacion/` (mapas y `resumen.json`). Las cifras entre llaves se llenan automáticamente con los resultados.

## Mensajes por diapositiva (máximo una frase)

1. **Portada.** ¿Qué tan alto está el maíz? El dron lo mide en todo el lote.
2. **El reto.** Medir a mano toma días; el dron mide cada 5 cm en un vuelo.
3. **La idea.** Altura = superficie con maíz − suelo desnudo.
4. **Dos momentos.** Mismo lote: suelo desnudo en mayo, maíz maduro en septiembre.
5. **Vigor.** El maíz ya está secando: NDVI mediano de {ndvi_mediana}.
6. **Nivel cero.** El vuelo de mayo nos da el suelo real del lote.
7. **Validación.** Sobre suelo desnudo, el error es de {val_rmse_cm} cm.
8. **Altura.** Así está la altura de planta en cada punto del lote.
9. **Distribución.** La mitad del cultivo supera {chm_mediana_m} m de altura.
10. **Por unidad de manejo.** Celdas de 5 m muestran dónde el maíz creció menos.
11. **Altura y vigor.** La altura explica {r2}% del NDVI entre celdas.
12. **Método.** Software libre, reproducible y documentado en GitHub.
13. **Próximos pasos.** Medir en campo, delimitar parcelas y repetir en cada etapa.
14. **Referencias.**

## Datos del proyecto

- Dron DJI Mavic 3M con RTK: 161 fotos RGB de 20 MP, 100 % en RTK fijo, vuelo a ~50 m.
- Vuelo sin cultivo: 8 de mayo de 2026. Vuelo con cultivo: 4 de septiembre de 2026.
- Fotogrametría: OpenDroneMap 3.6.2 (mayo: Agisoft Metashape 1.8.4).
- Grilla común: EPSG:9377 (MAGNA-SIRGAS Origen Nacional), píxel de 5 cm.
- Índices: NDVI (Rouse et al., 1974), NDRE (Barnes et al., 2000), GNDVI (Gitelson et al., 1996), ExG (Woebbecke et al., 1995).
- Modelo de altura de dosel como diferencia de superficies (Bendig et al., 2014; Malambo et al., 2018).
- Filtro de suelo en nube de puntos: CSF (Zhang et al., 2016). Exactitud robusta con NMAD (Höhle & Höhle, 2009).

## Referencias (APA 7)

Barnes, E. M., Clarke, T. R., Richards, S. E., Colaizzi, P. D., Haberland, J., Kostrzewski, M., Waller, P., Choi, C., Riley, E., Thompson, T., Lascano, R. J., Li, H., & Moran, M. S. (2000). Coincident detection of crop water stress, nitrogen status and canopy density using ground-based multispectral data. En P. C. Robert, R. H. Rust y W. E. Larson (Eds.), *Proceedings of the Fifth International Conference on Precision Agriculture*. ASA-CSSA-SSSA.

Bendig, J., Bolten, A., Bennertz, S., Broscheit, J., Eichfuss, S., & Bareth, G. (2014). Estimating biomass of barley using crop surface models (CSMs) derived from UAV-based RGB imaging. *Remote Sensing, 6*(11), 10395–10412. https://doi.org/10.3390/rs61110395

Gitelson, A. A., Kaufman, Y. J., & Merzlyak, M. N. (1996). Use of a green channel in remote sensing of global vegetation from EOS-MODIS. *Remote Sensing of Environment, 58*(3), 289–298. https://doi.org/10.1016/S0034-4257(96)00072-7

Höhle, J., & Höhle, M. (2009). Accuracy assessment of digital elevation models by means of robust statistical methods. *ISPRS Journal of Photogrammetry and Remote Sensing, 64*(4), 398–406. https://doi.org/10.1016/j.isprsjprs.2009.02.003

Malambo, L., Popescu, S. C., Murray, S. C., Putman, E., Pugh, N. A., Horne, D. W., Richardson, G., Sheridan, R., Rooney, W. L., Avant, R., Vidrine, M., McCutchen, B., Baltensperger, D., & Bishop, M. (2018). Multitemporal field-based plant height estimation using 3D point clouds generated from small unmanned aerial systems high-resolution imagery. *International Journal of Applied Earth Observation and Geoinformation, 64*, 31–42. https://doi.org/10.1016/j.jag.2017.08.014

OpenDroneMap Authors. (2026). *ODM: A command line toolkit to generate maps, point clouds, 3D models and DEMs from drone, balloon or kite images* (Versión 3.6.2) [Software]. GitHub. https://github.com/OpenDroneMap/ODM

Rouse, J. W., Haas, R. H., Schell, J. A., & Deering, D. W. (1974). Monitoring vegetation systems in the Great Plains with ERTS. En *Third Earth Resources Technology Satellite-1 Symposium* (NASA SP-351, Vol. 1, pp. 309–317). NASA.

Woebbecke, D. M., Meyer, G. E., Von Bargen, K., & Mortensen, D. A. (1995). Color indices for weed identification under various soil, residue, and lighting conditions. *Transactions of the ASAE, 38*(1), 259–269. https://doi.org/10.13031/2013.27838

Zhang, W., Qi, J., Wan, P., Wang, H., Xie, D., Wang, X., & Yan, G. (2016). An easy-to-use airborne LiDAR data filtering method based on cloth simulation. *Remote Sensing, 8*(6), 501. https://doi.org/10.3390/rs8060501
