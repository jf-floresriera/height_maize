"""Grilla común y reproyección exacta.

Todo raster (MDS, MDT, ortho, índices) se remuestrea a UNA grilla: mismo CRS (EPSG:9377),
mismo origen, mismo tamaño de pixel. Así `CHM = MDS - MDT` es una resta pixel a pixel válida.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import rasterio
from rasterio.crs import CRS
from rasterio.enums import Resampling
from rasterio.transform import Affine, from_origin
from rasterio.warp import reproject, transform_bounds


@dataclass
class Grid:
    crs: CRS
    transform: Affine
    width: int
    height: int

    @property
    def res(self) -> float:
        return self.transform.a

    @property
    def bounds(self):
        x0, y1 = self.transform.c, self.transform.f
        return (x0, y1 - self.height * self.res, x0 + self.width * self.res, y1)

    @property
    def shape(self):
        return (self.height, self.width)

    def to_dict(self):
        return dict(crs=self.crs.to_string(), transform=list(self.transform)[:6],
                    width=self.width, height=self.height)

    @classmethod
    def from_dict(cls, d):
        return cls(CRS.from_user_input(d["crs"]), Affine(*d["transform"]), d["width"], d["height"])

    @classmethod
    def from_raster(cls, path):
        with rasterio.open(path) as s:
            return cls(s.crs, s.transform, s.width, s.height)

    def xy(self, rows, cols):
        """Coordenadas del centro de pixel."""
        x = self.transform.c + (np.asarray(cols) + 0.5) * self.res
        y = self.transform.f - (np.asarray(rows) + 0.5) * self.res
        return x, y

    def coarsen(self, factor: int) -> "Grid":
        t = self.transform
        return Grid(self.crs, Affine(t.a * factor, 0, t.c, 0, t.e * factor, t.f),
                    math.ceil(self.width / factor), math.ceil(self.height / factor))


def make_grid(bounds, crs, res: float) -> Grid:
    """Grilla alineada a múltiplos de `res` (origen 'snapped'): dos corridas con distinto AOI
    siguen compartiendo pixeles."""
    xmin, ymin, xmax, ymax = bounds
    xmin = math.floor(xmin / res) * res
    ymin = math.floor(ymin / res) * res
    xmax = math.ceil(xmax / res) * res
    ymax = math.ceil(ymax / res) * res
    w = int(round((xmax - xmin) / res))
    h = int(round((ymax - ymin) / res))
    return Grid(CRS.from_user_input(crs), from_origin(xmin, ymax, res, res), w, h)


def raster_bounds_in(path, crs) -> tuple:
    with rasterio.open(path) as s:
        return transform_bounds(s.crs, crs, *s.bounds, densify_pts=21)


def intersect(*bounds):
    b = np.array(bounds)
    out = (b[:, 0].max(), b[:, 1].max(), b[:, 2].min(), b[:, 3].min())
    if out[0] >= out[2] or out[1] >= out[3]:
        raise ValueError("Los rasters no se superponen")
    return out


def warp_to_grid(path, grid: Grid, bands=1, resampling: str = "bilinear",
                 src_nodata=None, alpha_band: int | None = None, alpha_full: float | None = None,
                 src_crs=None, threads: int = 4) -> np.ndarray:
    """Remuestrea bandas de `path` a `grid`. Devuelve float32 con NaN fuera de datos.

    src_nodata  : sobrescribe el NoData del archivo (ej. 65535 en el ortho multiespectral, que
                  no lo declara).
    alpha_band  : banda alfa. Se remuestrea con 'average'; solo pixeles 100 % válidos se
                  conservan, así el relleno (blanco/65535) nunca contamina bordes.
    """
    single = isinstance(bands, int)
    bl = [bands] if single else list(bands)
    out = np.full((len(bl), grid.height, grid.width), np.nan, dtype="float32")
    rs = Resampling[resampling]
    with rasterio.open(path) as src:
        crs = src_crs or src.crs
        nod = src_nodata if src_nodata is not None else src.nodata
        for i, b in enumerate(bl):
            reproject(rasterio.band(src, b), out[i], src_transform=src.transform, src_crs=crs,
                      src_nodata=nod, dst_transform=grid.transform, dst_crs=grid.crs,
                      dst_nodata=np.nan, resampling=rs, num_threads=threads, warp_mem_limit=2048)
        if alpha_band:
            a = np.full(grid.shape, np.nan, dtype="float32")
            reproject(rasterio.band(src, alpha_band), a, src_transform=src.transform, src_crs=crs,
                      dst_transform=grid.transform, dst_crs=grid.crs, dst_nodata=np.nan,
                      resampling=Resampling.average, num_threads=threads, warp_mem_limit=2048)
            full = alpha_full if alpha_full is not None else float(np.iinfo(src.dtypes[alpha_band - 1]).max
                                                                    if np.dtype(src.dtypes[alpha_band - 1]).kind in "ui" else 1.0)
            bad = ~(a >= full * 0.999)
            out[:, bad] = np.nan
    return out[0] if single else out


def resample_array(arr: np.ndarray, src_grid: Grid, dst_grid: Grid, resampling="bilinear") -> np.ndarray:
    out = np.full(dst_grid.shape, np.nan, dtype="float32")
    reproject(arr.astype("float32"), out, src_transform=src_grid.transform, src_crs=src_grid.crs,
              src_nodata=np.nan, dst_transform=dst_grid.transform, dst_crs=dst_grid.crs,
              dst_nodata=np.nan, resampling=Resampling[resampling])
    return out


def block_reduce(arr: np.ndarray, factor: int, func=np.nanmedian, min_valid: int = 1) -> np.ndarray:
    """Agrega bloques factor x factor ignorando NaN (rellena el borde con NaN)."""
    h, w = arr.shape
    H, W = math.ceil(h / factor) * factor, math.ceil(w / factor) * factor
    p = np.full((H, W), np.nan, dtype="float32")
    p[:h, :w] = arr
    b = p.reshape(H // factor, factor, W // factor, factor).transpose(0, 2, 1, 3).reshape(H // factor, W // factor, -1)
    cnt = np.isfinite(b).sum(-1)
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        r = func(b, axis=-1).astype("float32")
    r[cnt < min_valid] = np.nan
    return r


def rasterize_vector(path_or_gdf, grid: Grid, value_col: str | None = None, all_touched=False,
                     fill=0, dtype="int32", lines_buffer: float | None = None) -> np.ndarray:
    """Rasteriza polígonos/líneas a la grilla (reproyecta el vector si hace falta)."""
    import geopandas as gpd
    from rasterio.features import rasterize
    gdf = gpd.read_file(path_or_gdf) if isinstance(path_or_gdf, (str, Path)) else path_or_gdf
    if gdf.empty:
        return np.full(grid.shape, fill, dtype=dtype)
    gdf = gdf.to_crs(grid.crs)
    geoms = gdf.geometry.buffer(lines_buffer) if lines_buffer else gdf.geometry
    vals = gdf[value_col].values if value_col else np.ones(len(gdf))
    return rasterize(zip(geoms, vals), out_shape=grid.shape, transform=grid.transform,
                     fill=fill, all_touched=all_touched, dtype=dtype)
