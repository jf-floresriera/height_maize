"""Polígonos de los lotes analizados a partir de zona_lotes.tif."""
from __future__ import annotations

import numpy as np

from . import grid as G
from .io import read_raster


def lot_polygons(zona_path, g: G.Grid, cell_m: float = 0.5, min_area_m2: float = 1000.0, min_hole_m2: float = 400.0):
    """GeoDataFrame con un polígono por lote (Lote 1 = el más al norte), área en ha y perímetro en m."""
    import geopandas as gpd
    from rasterio import features
    from shapely.geometry import Polygon, shape

    zl = read_raster(zona_path)
    f = max(1, int(round(cell_m / g.res)))
    z = G.block_reduce(np.where(zl == 1, 1.0, 0.0), f, np.nanmean)
    z = (z >= 0.5).astype("uint8")
    gz = g.coarsen(f)
    geoms = [shape(s) for s, v in features.shapes(z, mask=z == 1, transform=gz.transform) if v == 1]
    gdf = gpd.GeoDataFrame(geometry=geoms, crs=g.crs)

    def fill_small(p):
        if p.geom_type != "Polygon":
            return p
        return Polygon(p.exterior, [r for r in p.interiors if Polygon(r).area >= min_hole_m2])

    gdf["geometry"] = gdf.buffer(0.6).buffer(-0.6).simplify(0.4).apply(fill_small)
    gdf = gdf[gdf.area >= min_area_m2].copy()
    gdf["cy"] = gdf.centroid.y
    gdf = gdf.sort_values("cy", ascending=False).reset_index(drop=True).drop(columns="cy")
    gdf["nombre"] = [f"Lote {i + 1}" for i in range(len(gdf))]
    gdf["ha"] = gdf.area / 1e4
    gdf["perimetro_m"] = gdf.length
    return gdf
