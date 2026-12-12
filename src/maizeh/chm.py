"""CHM = MDS - MDT y validación del nivel cero."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .coreg import robust_stats


def compute_chm(dsm, dtm, vertical_offset=0.0):
    """CHM sin recortar (los negativos se conservan para validar; se recortan solo al extraer métricas).
    vertical_offset: sesgo MDS-MDT medido en zonas estables (se resta)."""
    return (dsm - vertical_offset - dtm).astype("float32")


def zero_validation(chm, mask, name="", target_rmse=0.05):
    """Sobre suelo desnudo reservado el CHM debería ser 0. Reporta sesgo, RMSE, MAE, NMAD."""
    d = chm[mask.astype(bool)]
    d = d[np.isfinite(d)]
    if d.size == 0:
        return dict(dtm=name, n=0)
    st = robust_stats(d)
    st.update(dtm=name, bias=float(d.mean()), rmse=float(np.sqrt(np.mean(d ** 2))),
              mae=float(np.mean(np.abs(d))), cumple=bool(np.sqrt(np.mean(d ** 2)) <= target_rmse))
    return st


def validation_table(chms: dict, masks: dict, target_rmse=0.05) -> pd.DataFrame:
    """chms: {'A': chm_a, ...}; masks: {'reserva_auto': m1, 'parches_usuario': m2}."""
    rows = []
    for dn, c in chms.items():
        for mn, m in masks.items():
            r = zero_validation(c, m, dn, target_rmse)
            r["conjunto"] = mn
            rows.append(r)
    cols = ["dtm", "conjunto", "n", "bias", "median", "rmse", "mae", "nmad", "std", "p05", "p95", "cumple"]
    df = pd.DataFrame(rows)
    return df[[c for c in cols if c in df.columns]]
