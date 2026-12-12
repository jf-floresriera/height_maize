"""Índices espectrales y máscaras de suelo/vegetación."""
from __future__ import annotations

import numpy as np
from scipy import ndimage as ndi


def _nd(a, b):
    a = a.astype("float32")
    b = b.astype("float32")
    with np.errstate(divide="ignore", invalid="ignore"):
        r = (a - b) / (a + b)
    r[~np.isfinite(r)] = np.nan
    return r


def ndvi(nir, red):
    return _nd(nir, red)


def ndre(nir, rededge):
    return _nd(nir, rededge)


def gndvi(nir, green):
    return _nd(nir, green)


def exg(r, g, b):
    """Excess Green con coordenadas cromáticas normalizadas (independiente del brillo):
    ExG = 2g - r - b, con g = G/(R+G+B). Suelo ~ <0.0, vegetación verde > 0.05."""
    r, g, b = (x.astype("float32") for x in (r, g, b))
    s = r + g + b
    with np.errstate(divide="ignore", invalid="ignore"):
        rn, gn, bn = r / s, g / s, b / s
    out = 2 * gn - rn - bn
    out[~np.isfinite(out)] = np.nan
    return out


def compute_indices(bands: dict, which=("NDVI", "NDRE", "GNDVI")) -> dict:
    """bands: dict con G, R, RE, NIR (arreglos). Devuelve dict nombre -> arreglo."""
    fn = {
        "NDVI": lambda: ndvi(bands["NIR"], bands["R"]),
        "NDRE": lambda: ndre(bands["NIR"], bands["RE"]),
        "GNDVI": lambda: gndvi(bands["NIR"], bands["G"]),
    }
    return {k: fn[k]() for k in which if k in fn}


def local_minimum_mask(dsm, res, window_m=3.0, tol_m=0.10):
    """Pixeles cerca del mínimo local del MDS: candidatos a suelo entre plantas.
    Funciona aunque el maíz esté seco (NDVI bajo), porque usa la geometría, no el color."""
    k = max(3, int(round(window_m / res)) | 1)
    z = np.where(np.isfinite(dsm), dsm, np.inf)
    zmin = ndi.minimum_filter(z, size=k, mode="nearest")
    return np.isfinite(dsm) & (dsm - zmin <= tol_m)


def local_roughness(dsm, res, window_m=1.0):
    """Desviación estándar local del MDS (m). Suelo desnudo: < 3-4 cm; dosel de maíz: > 10 cm."""
    k = max(3, int(round(window_m / res)) | 1)
    z = np.where(np.isfinite(dsm), dsm, np.nanmedian(dsm)).astype("float64")
    m1 = ndi.uniform_filter(z, k)
    m2 = ndi.uniform_filter(z * z, k)
    sd = np.sqrt(np.maximum(m2 - m1 * m1, 0)).astype("float32")
    sd[~np.isfinite(dsm)] = np.nan
    return sd


def ground_candidates(dsm, res, ndvi_arr=None, ndvi_max=0.25, window_m=3.0, tol_m=0.10, exclude=None,
                      max_roughness_m=None, roughness_window_m=1.0):
    """Suelo visible = (NDVI bajo) AND (cerca del mínimo local) AND (superficie lisa) AND NOT excluido.
    El criterio de rugosidad evita tomar como suelo los huecos del dosel denso (falsos mínimos)."""
    m = local_minimum_mask(dsm, res, window_m, tol_m)
    if max_roughness_m is not None:
        m &= local_roughness(dsm, res, roughness_window_m) < max_roughness_m
    if ndvi_arr is not None:
        m &= np.isfinite(ndvi_arr) & (ndvi_arr < ndvi_max)
    if exclude is not None:
        m &= ~exclude.astype(bool)
    return m


def otsu_threshold(values, bins=256):
    """Umbral de Otsu sobre valores finitos (útil para sugerir el umbral NDVI suelo/cultivo)."""
    v = values[np.isfinite(values)]
    hist, edges = np.histogram(v, bins=bins)
    centers = (edges[:-1] + edges[1:]) / 2
    w0 = np.cumsum(hist)
    w1 = w0[-1] - w0
    m0 = np.cumsum(hist * centers) / np.maximum(w0, 1)
    m1 = (np.sum(hist * centers) - np.cumsum(hist * centers)) / np.maximum(w1, 1)
    var = w0 * w1 * (m0 - m1) ** 2
    return float(centers[np.argmax(var)])
