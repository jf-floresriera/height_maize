"""maizeh - altura de planta de maíz con dron (MDS - MDT = CHM).

Módulos:
    config   carga de project.yaml y resolución de rutas (local / Colab)
    io       copiado Drive -> disco local, escritura de GeoTIFF
    grid     grilla común y reproyección/remuestreo exacto
    indices  NDVI, NDRE, GNDVI, ExG y máscaras de suelo
    dtm      MDT A (vuelo sin cultivo), B (suelo visible), C (nube de puntos)
    coreg    sesgo vertical / desplazamiento horizontal entre superficies
    roads    perfiles transversales de caminos
    chm      CHM y validación del nivel cero
    zonal    métricas por parcela (P90, P95, P98, ...)
    stats    R2, RMSE, MAE y correlaciones
    pipeline orquestación de pasos
"""

__version__ = "0.1.0"
