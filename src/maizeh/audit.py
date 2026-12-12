"""Auditoría de insumos: CRS, resolución en metros, NoData, bandas, solape y estado RTK."""
from __future__ import annotations

import math
from collections import Counter
from pathlib import Path

import pandas as pd
import rasterio
from rasterio.warp import transform_bounds


def raster_info(path) -> dict:
    with rasterio.open(path) as s:
        b4326 = transform_bounds(s.crs, "EPSG:4326", *s.bounds)
        if s.crs.is_geographic:
            lat = (b4326[1] + b4326[3]) / 2
            rx = s.res[0] * 111320 * math.cos(math.radians(lat))
            ry = s.res[1] * 110574
        else:
            rx, ry = s.res
        return dict(
            archivo=Path(path).name, crs=s.crs.to_string()[:40], gsd_x_cm=round(rx * 100, 2),
            gsd_y_cm=round(ry * 100, 2), ancho=s.width, alto=s.height, bandas=s.count, dtype=s.dtypes[0],
            nodata=s.nodata, colorinterp=",".join(c.name for c in s.colorinterp),
            tiled=s.profile.get("tiled"), overviews=len(s.overviews(1)) > 0,
            MB=round(Path(path).stat().st_size / 2**20), bounds_4326=tuple(round(v, 6) for v in b4326),
        )


def audit_rasters(paths) -> pd.DataFrame:
    rows = []
    for p in paths:
        p = Path(p)
        if p.exists():
            rows.append(raster_info(p))
        else:
            rows.append(dict(archivo=p.name, crs="NO EXISTE"))
    df = pd.DataFrame(rows)
    return df


def audit_flight(folder) -> dict:
    """Capturas por banda y estado RTK de una carpeta de vuelo DJI."""
    folder = Path(folder)
    suf = {"RGB": "_D.JPG", "G": "_MS_G.TIF", "R": "_MS_R.TIF", "RE": "_MS_RE.TIF", "NIR": "_MS_NIR.TIF"}
    out = {k: len(list(folder.glob(f"*{v}"))) for k, v in suf.items()}
    for mrk in folder.glob("*_Timestamp.MRK"):
        q = Counter(l.split()[-1] for l in mrk.read_text().splitlines() if l.strip())
        out["MRK"] = sum(q.values())
        out["RTK_fijo_%"] = round(100 * q.get("50,Q", 0) / max(1, sum(q.values())), 1)
    return out


def check_alignment(paths) -> pd.DataFrame:
    """¿Comparten CRS, resolución y origen? Si no, hay que remuestrear (paso prepare)."""
    rows = []
    with rasterio.open(paths[0]) as r:
        ref = (r.crs, r.res, r.transform.c % r.res[0], r.transform.f % r.res[1])
    for p in paths:
        with rasterio.open(p) as s:
            rows.append(dict(archivo=Path(p).name, mismo_crs=s.crs == ref[0], misma_res=s.res == ref[1],
                             mismo_origen=(s.transform.c % s.res[0], s.transform.f % s.res[1]) == ref[2:]))
    return pd.DataFrame(rows)
