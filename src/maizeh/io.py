"""Entrada/salida: copiado a disco local (Colab), lectura/escritura de GeoTIFF."""
from __future__ import annotations

import json
import shutil
import time
from pathlib import Path

import numpy as np
import rasterio

GTIFF_PROFILE = dict(
    driver="GTiff", tiled=True, blockxsize=512, blockysize=512,
    compress="deflate", predictor=3, BIGTIFF="IF_SAFER", num_threads="ALL_CPUS",
)


def sync_to_local(src_dir: str | Path, dst_dir: str | Path, patterns=("*",), verbose=True) -> Path:
    """Copia archivos de Drive (lento, red) a disco local (/content) solo si faltan o cambió el tamaño.
    En Colab leer GeoTIFF de 1 GB directamente desde Drive es 10-50x más lento."""
    src_dir, dst_dir = Path(src_dir), Path(dst_dir)
    dst_dir.mkdir(parents=True, exist_ok=True)
    for pat in patterns:
        for f in sorted(src_dir.glob(pat)):
            rel = f.relative_to(src_dir)
            d = dst_dir / rel
            if f.is_dir():
                continue
            if d.exists() and d.stat().st_size == f.stat().st_size:
                continue
            d.parent.mkdir(parents=True, exist_ok=True)
            t = time.time()
            shutil.copy2(f, d)
            if verbose:
                print(f"  copiado {rel}  {f.stat().st_size/2**20:.0f} MB  {time.time()-t:.0f}s")
    return dst_dir


def write_raster(path: str | Path, arr: np.ndarray, grid, nodata=np.nan, dtype="float32", tags: dict | None = None):
    """Escribe un arreglo 2D (o 3D bandas x filas x cols) sobre la grilla `grid`."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    a = arr[None] if arr.ndim == 2 else arr
    prof = dict(GTIFF_PROFILE, height=grid.height, width=grid.width, count=a.shape[0],
                dtype=dtype, crs=grid.crs, transform=grid.transform, nodata=nodata)
    if np.dtype(dtype).kind != "f":
        prof["predictor"] = 2
    with rasterio.open(path, "w", **prof) as dst:
        dst.write(a.astype(dtype))
        if tags:
            dst.update_tags(**{k: str(v) for k, v in tags.items()})
    return path


def read_raster(path: str | Path, band: int = 1, masked_nan: bool = True) -> np.ndarray:
    with rasterio.open(path) as src:
        a = src.read(band).astype("float32")
        if masked_nan and src.nodata is not None and not np.isnan(src.nodata):
            a[a == src.nodata] = np.nan
    return a


def save_json(path: str | Path, obj) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False, default=float)
    return path


def load_json(path: str | Path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)
