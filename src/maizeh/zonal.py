"""Estadísticas zonales por parcela / unidad de análisis."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .grid import Grid, rasterize_vector


def grid_units(grid: Grid, valid_mask, size_m=5.0, min_frac=0.5):
    """Celdas cuadradas automáticas (GeoDataFrame) cuando no hay polígonos de parcelas.
    Solo se conservan celdas con >= min_frac de pixeles válidos."""
    import geopandas as gpd
    from shapely.geometry import box
    f = max(1, int(round(size_m / grid.res)))
    x0, y1 = grid.transform.c, grid.transform.f
    recs = []
    for r in range(0, grid.height, f):
        for c in range(0, grid.width, f):
            frac = valid_mask[r:r + f, c:c + f].mean() if valid_mask[r:r + f, c:c + f].size else 0
            if frac < min_frac:
                continue
            xa, ya = x0 + c * grid.res, y1 - r * grid.res
            recs.append(dict(plot_id=f"C{r // f:04d}_{c // f:04d}",
                             geometry=box(xa, ya - f * grid.res, xa + f * grid.res, ya)))
    return gpd.GeoDataFrame(recs, crs=grid.crs)


def zonal_metrics(units_gdf, grid: Grid, chm, crop_mask=None, extra: dict | None = None,
                  percentiles=(50, 90, 95, 98, 99), min_height=0.20, min_pixels=100, id_col="plot_id",
                  max_height=None):
    """Métricas de altura por unidad + medias de capras extra (índices).
    Altura: solo pixeles de cultivo (CHM > min_height y crop_mask). Se reporta la cobertura."""
    g = units_gdf.reset_index(drop=True).copy()
    g["_lab"] = np.arange(1, len(g) + 1)
    lab = rasterize_vector(g, grid, value_col="_lab", fill=0, dtype="int32")
    valid = np.isfinite(chm)
    crop = valid & (chm > min_height)
    if max_height is not None:
        crop &= chm < max_height          # descarta árboles/postes residuales
    if crop_mask is not None:
        crop &= crop_mask.astype(bool)

    def per_label(mask, values):
        l = lab[mask]
        v = values[mask]
        o = np.argsort(l, kind="stable")
        l, v = l[o], v[o]
        ids, starts = np.unique(l, return_index=True)
        return dict(zip(ids, np.split(v, starts[1:])))

    h = per_label(crop & (lab > 0), chm)
    n_all = np.bincount(lab[valid & (lab > 0)], minlength=len(g) + 1)
    rows = []
    for k in g["_lab"]:
        v = h.get(k, np.array([]))
        r = {id_col: g.loc[k - 1, id_col], "n_pix": int(n_all[k]), "n_cultivo": int(v.size),
             "cobertura": float(v.size / n_all[k]) if n_all[k] else np.nan}
        if v.size >= min_pixels:
            r.update(h_mean=float(v.mean()), h_median=float(np.median(v)), h_std=float(v.std()),
                     h_max=float(v.max()))
            for p in percentiles:
                r[f"h_p{p}"] = float(np.percentile(v, p))
        rows.append(r)
    df = pd.DataFrame(rows)
    for name, arr in (extra or {}).items():
        fin = np.isfinite(arr) & (lab > 0)
        on_crop = per_label(fin & crop, arr)       # índice solo sobre pixeles de cultivo
        on_all = per_label(fin, arr)               # índice sobre toda la unidad
        df[f"{name}_mean"] = [float(np.mean(on_crop[k])) if k in on_crop else np.nan for k in g["_lab"]]
        df[f"{name}_median"] = [float(np.median(on_crop[k])) if k in on_crop else np.nan for k in g["_lab"]]
        df[f"{name}_mean_all"] = [float(np.mean(on_all[k])) if k in on_all else np.nan for k in g["_lab"]]
    out = g.drop(columns="_lab").merge(df, on=id_col, how="left")
    return out
