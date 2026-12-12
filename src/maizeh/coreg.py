"""Corregistro entre superficies de distintas fechas / software (Metashape mayo vs ODM septiembre).

Sobre zonas ESTABLES (vía asfaltada, techos, placas, suelo desnudo en ambas fechas) la diferencia
MDS_sept - MDT_mayo debería ser 0. La mediana de esa diferencia es el sesgo vertical a corregir.
"""
from __future__ import annotations

import numpy as np


def robust_stats(d):
    d = d[np.isfinite(d)]
    if d.size == 0:
        return dict(n=0)
    med = float(np.median(d))
    return dict(n=int(d.size), median=med, mean=float(d.mean()), std=float(d.std()),
                nmad=float(1.4826 * np.median(np.abs(d - med))),
                p05=float(np.percentile(d, 5)), p95=float(np.percentile(d, 95)))


def vertical_offset(surface, reference, stable_mask, clip_m=1.0):
    """Sesgo vertical robusto (mediana) de `surface - reference` en zonas estables.
    Descarta |d - mediana| > clip_m (objetos que sí cambiaron: carros, ramas)."""
    d = (surface - reference)[stable_mask.astype(bool)]
    d = d[np.isfinite(d)]
    if d.size == 0:
        return dict(n=0, offset=0.0)
    med = np.median(d)
    d = d[np.abs(d - med) <= clip_m]
    st = robust_stats(d)
    st["offset"] = st.get("median", 0.0)
    return st


def horizontal_shift(surface, reference, res, mask=None, upsample=10):
    """Desplazamiento horizontal (m) por correlación de fase de los gradientes. Solo diagnóstico:
    con RTK en ambos vuelos debería ser < 2-3 cm."""
    from skimage.registration import phase_cross_correlation

    def grad(a):
        a = np.where(np.isfinite(a), a, np.nanmedian(a))
        gy, gx = np.gradient(a)
        g = np.hypot(gx, gy)
        if mask is not None:
            g = np.where(mask, g, 0)
        return g

    shift, err, _ = phase_cross_correlation(grad(reference), grad(surface), upsample_factor=upsample)
    return dict(dy_m=float(shift[0] * res), dx_m=float(shift[1] * res), error=float(err))
