"""Generación del MDT (Modelo Digital de Terreno).

A) desde un vuelo SIN cultivo (aquí: mayo-2026). Método principal: el suelo se ve directamente.
B) desde el suelo visible en el vuelo CON cultivo (calles, bordes, claros) + interpolación.
C) desde la nube de puntos (.laz): Cloth Simulation Filter o clase 2 (SMRF de ODM).

Todos devuelven un arreglo float32 sobre la grilla común (NaN = sin dato).
"""
from __future__ import annotations

import math

import numpy as np
from rasterio.fill import fillnodata
from scipy import ndimage as ndi

from .grid import Grid, block_reduce, resample_array


# ------------------------------------------------------------------ utilidades
def fill_holes(arr: np.ndarray, grid: Grid, coarse_res_m=0.5, max_dist_m=60.0, smoothing_iterations=2):
    """Rellena huecos (NaN) interpolando en una grilla gruesa (rápido incluso con huecos de 20 m)
    y conserva los valores originales donde existen."""
    f = max(1, int(round(coarse_res_m / grid.res)))
    cg = grid.coarsen(f)
    coarse = block_reduce(arr, f, np.nanmedian)
    mask = np.isfinite(coarse)
    if mask.all():
        filled_c = coarse
    else:
        filled_c = fillnodata(np.where(mask, coarse, 0).astype("float32"), mask=mask.astype("uint8"),
                              max_search_distance=max(1, max_dist_m / cg.res),
                              smoothing_iterations=smoothing_iterations)
        filled_c[~np.isfinite(filled_c)] = np.nan
        # fillnodata deja 0 donde no alcanzó a llegar
        reach = ndi.distance_transform_edt(~mask) * cg.res <= max_dist_m
        filled_c[~reach] = np.nan
    up = resample_array(filled_c, cg, grid, "bilinear")
    return np.where(np.isfinite(arr), arr, up).astype("float32")


def gaussian_nan(arr, sigma_px):
    """Suavizado gaussiano que respeta NaN."""
    if sigma_px <= 0:
        return arr
    v = np.isfinite(arr)
    a = np.where(v, arr, 0).astype("float32")
    num = ndi.gaussian_filter(a, sigma_px)
    den = ndi.gaussian_filter(v.astype("float32"), sigma_px)
    with np.errstate(invalid="ignore", divide="ignore"):
        out = num / den
    out[~v] = np.nan
    return out.astype("float32")


def object_mask(surface, grid: Grid, window_m=8.0, height_m=0.30):
    """Objetos sobre el suelo (casas, árboles, setos, cercas) por top-hat morfológico:
    surface - apertura(surface) > height_m. La apertura se calcula en una grilla de 25 cm."""
    f = max(1, int(round(0.25 / grid.res)))
    cg = grid.coarsen(f)
    zmin = block_reduce(surface, f, np.nanmin)
    z = np.where(np.isfinite(zmin), zmin, np.nanmax(zmin))
    k = max(3, int(round(window_m / cg.res)) | 1)
    opened = ndi.grey_opening(z, size=(k, k))
    opened[~np.isfinite(zmin)] = np.nan
    opened_f = resample_array(opened, cg, grid, "bilinear")
    return np.isfinite(surface) & (surface - opened_f > height_m)


# ------------------------------------------------------------------ A) vuelo sin cultivo
def _open(mask, grid: Grid, size_m):
    """Apertura binaria: elimina manchas/hileras más angostas que size_m (ruido, maleza en hilera)."""
    it = int(round(size_m / grid.res / 2))
    if it < 1:
        return mask
    return ndi.binary_opening(mask, structure=np.ones((3, 3), bool), iterations=it)


def dtm_from_bare_surface(dem, grid: Grid, exg=None, exg_max=0.15, object_window_m=8.0,
                          object_height_m=0.30, buffer_m=0.5, coarse_res_m=0.5, smooth_sigma_m=0.0,
                          extra_exclude=None, min_patch_m=0.5):
    """MDT a partir del MDS de un vuelo con el suelo desnudo.
    Quita: vegetación (ExG del RGB del mismo vuelo), objetos elevados (top-hat) y lo que se pase en
    `extra_exclude`; rellena esos huecos con el suelo vecino. Devuelve (dtm, mascara_excluida).
    Antes del buffer se aplica una apertura de `min_patch_m`: manchas más pequeñas (malezas sueltas,
    terrones) no se excluyen, para no vaciar lotes enteros al dilatar."""
    excl = _open(object_mask(dem, grid, object_window_m, object_height_m), grid, min_patch_m)
    if exg is not None:
        excl |= _open(np.isfinite(exg) & (exg > exg_max), grid, min_patch_m)
    if extra_exclude is not None:
        excl |= extra_exclude.astype(bool)
    if buffer_m > 0:
        r = max(1, int(round(buffer_m / grid.res)))
        excl = ndi.binary_dilation(excl, structure=np.ones((3, 3), bool), iterations=r)
    ground = np.where(excl, np.nan, dem).astype("float32")
    dtm = fill_holes(ground, grid, coarse_res_m)
    dtm[~np.isfinite(dem)] = np.nan
    if smooth_sigma_m > 0:
        dtm = gaussian_nan(dtm, smooth_sigma_m / grid.res)
    return dtm, excl


# ------------------------------------------------------------------ B) suelo visible
def dtm_from_ground_pixels(dsm, ground_mask, grid: Grid, cell_m=1.0, min_pixels=20, stat="median",
                           max_dist_m=60.0):
    """Agrega los pixeles de suelo por celdas (mediana o P10), interpola las celdas vacías y
    vuelve a la grilla fina. Robusto y rápido: no triangula millones de puntos."""
    f = max(1, int(round(cell_m / grid.res)))
    cg = grid.coarsen(f)
    g = np.where(ground_mask, dsm, np.nan).astype("float32")
    func = np.nanmedian if stat == "median" else (lambda b, axis: np.nanpercentile(b, 10, axis=axis))
    coarse = block_reduce(g, f, func, min_valid=min_pixels)
    mask = np.isfinite(coarse)
    if mask.sum() < 3:
        raise ValueError("Muy pocos pixeles de suelo para construir el MDT B; revise umbrales")
    filled = fillnodata(np.where(mask, coarse, 0).astype("float32"), mask=mask.astype("uint8"),
                        max_search_distance=max(1, max_dist_m / cg.res), smoothing_iterations=1)
    reach = ndi.distance_transform_edt(~mask) * cg.res <= max_dist_m
    filled[~reach] = np.nan
    dtm = resample_array(filled, cg, grid, "bilinear")
    dtm[~np.isfinite(dsm)] = np.nan
    return dtm


# ------------------------------------------------------------------ C) nube de puntos
def read_pointcloud(path, dst_crs, src_crs=None, keep_classes=None):
    """Lee LAS/LAZ (laspy + lazrs) y devuelve x, y, z, clase en el CRS de la grilla."""
    import laspy
    from pyproj import CRS, Transformer
    las = laspy.read(path)
    x, y, z = np.asarray(las.x), np.asarray(las.y), np.asarray(las.z)
    cls = np.asarray(las.classification)
    if keep_classes is not None:
        k = np.isin(cls, keep_classes)
        x, y, z, cls = x[k], y[k], z[k], cls[k]
    crs = src_crs or las.header.parse_crs()
    if crs is None:
        raise ValueError("La nube no declara CRS: indique dtm.pointcloud.crs en project.yaml")
    t = Transformer.from_crs(CRS.from_user_input(crs), CRS.from_user_input(dst_crs), always_xy=True)
    x, y = t.transform(x, y)
    return x, y, z, cls


def csf_ground(x, y, z, cloth_resolution=0.5, rigidness=2, class_threshold=0.15, slope_smooth=False):
    """Cloth Simulation Filter (Zhang et al. 2016). Requiere `pip install cloth-simulation-filter`."""
    import CSF
    c = CSF.CSF()
    c.params.bSloopSmooth = slope_smooth
    c.params.cloth_resolution = cloth_resolution
    c.params.rigidness = rigidness
    c.params.class_threshold = class_threshold
    c.params.time_step = 0.65
    c.params.iterations = 500
    pts = np.column_stack([x - x.mean(), y - y.mean(), z])  # centrado para precisión numérica
    c.setPointCloud(pts)
    ground, non_ground = CSF.VecInt(), CSF.VecInt()
    c.do_filtering(ground, non_ground, exportCloth=False)
    m = np.zeros(len(x), bool)
    m[np.array(ground, dtype=int)] = True
    return m


def rasterize_points(x, y, z, grid: Grid, cell_m=0.5, stat="median"):
    """Valor por celda (mínimo o mediana) en la grilla gruesa; devuelve (coarse_arr, coarse_grid)."""
    import pandas as pd
    f = max(1, int(round(cell_m / grid.res)))
    cg = grid.coarsen(f)
    col = np.floor((x - cg.transform.c) / cg.res).astype(int)
    row = np.floor((cg.transform.f - y) / cg.res).astype(int)
    ok = (col >= 0) & (col < cg.width) & (row >= 0) & (row < cg.height)
    df = pd.DataFrame({"i": row[ok] * cg.width + col[ok], "z": z[ok]})
    agg = df.groupby("i")["z"].agg(stat)
    out = np.full(cg.height * cg.width, np.nan, "float32")
    out[agg.index.values] = agg.values
    return out.reshape(cg.height, cg.width), cg


def dtm_from_pointcloud(path, grid: Grid, use_csf=True, src_crs=None, cell_m=0.5, max_dist_m=60.0, **csf_kw):
    if use_csf:
        x, y, z, _ = read_pointcloud(path, grid.crs, src_crs)
        b = grid.bounds
        k = (x >= b[0]) & (x <= b[2]) & (y >= b[1]) & (y <= b[3])
        x, y, z = x[k], y[k], z[k]
        g = csf_ground(x, y, z, **csf_kw)
        x, y, z = x[g], y[g], z[g]
    else:
        x, y, z, _ = read_pointcloud(path, grid.crs, src_crs, keep_classes=[2])
    coarse, cg = rasterize_points(x, y, z, grid, cell_m, "median")
    mask = np.isfinite(coarse)
    filled = fillnodata(np.where(mask, coarse, 0).astype("float32"), mask=mask.astype("uint8"),
                        max_search_distance=max(1, max_dist_m / cg.res), smoothing_iterations=1)
    reach = ndi.distance_transform_edt(~mask) * cg.res <= max_dist_m
    filled[~reach] = np.nan
    return resample_array(filled, cg, grid, "bilinear")


# ------------------------------------------------------------------ holdout espacial
def split_holdout_blocks(mask, grid: Grid, block_m=4.0, fraction=0.2, seed=42):
    """Divide una máscara de suelo en (entrenamiento, reserva) por BLOQUES espaciales, para que
    los pixeles de validación no tengan vecinos inmediatos dentro del MDT (evita autocorrelación)."""
    f = max(1, int(round(block_m / grid.res)))
    nby, nbx = math.ceil(grid.height / f), math.ceil(grid.width / f)
    rng = np.random.default_rng(seed)
    pick = rng.random((nby, nbx)) < fraction
    hold = np.kron(pick, np.ones((f, f), bool))[: grid.height, : grid.width]
    return mask & ~hold, mask & hold


# ------------------------------------------------------------------ A2) A ajustado con suelo visible
def refine_with_ground(dtm_ref, dsm, ground_mask, grid: Grid, cell_m=10.0, min_pixels=200, max_dist_m=80.0,
                       clip_m=0.15):
    """Corrige un MDT de otra fecha (A) con el suelo visible en la fecha del MDS.
    Residuo = MDS - MDT_A en suelo visible -> mediana por celda (cell_m) -> interpolación suave
    -> MDT_A2 = MDT_A + residuo. Absorbe el sesgo vertical entre fechas/software y el asentamiento
    del suelo (labranza en mayo vs. suelo asentado en septiembre).
    clip_m limita el ajuste a un rango físicamente plausible: residuos mayores suelen ser falsos
    puntos de suelo (hojas secas, plantas acamadas) en zonas de dosel cerrado."""
    resid = np.where(ground_mask, dsm - dtm_ref, np.nan).astype("float32")
    f = max(1, int(round(cell_m / grid.res)))
    cg = grid.coarsen(f)
    coarse = block_reduce(resid, f, np.nanmedian, min_valid=min_pixels)
    if clip_m is not None:
        coarse[np.abs(coarse) > 2 * clip_m] = np.nan     # celdas con residuo absurdo: se descartan
    mask = np.isfinite(coarse)
    if mask.sum() < 3:
        raise ValueError("Muy poco suelo visible para ajustar el MDT")
    filled = fillnodata(np.where(mask, coarse, 0).astype("float32"), mask=mask.astype("uint8"),
                        max_search_distance=max(1, max_dist_m / cg.res), smoothing_iterations=2)
    reach = ndi.distance_transform_edt(~mask) * cg.res <= max_dist_m
    med = float(np.nanmedian(coarse))
    filled[~reach] = med                     # lejos del suelo visible: solo el sesgo global
    surf = resample_array(gaussian_nan(filled, 1.0), cg, grid, "bilinear")
    surf[~np.isfinite(surf)] = med
    if clip_m is not None:
        surf = np.clip(surf, -clip_m, clip_m)
    return (dtm_ref + surf).astype("float32"), surf
