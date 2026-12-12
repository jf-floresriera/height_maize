"""Métricas de ajuste y correlaciones (altura CHM vs. índices y vs. campo)."""
from __future__ import annotations

import numpy as np
import pandas as pd


def fit_metrics(obs, pred):
    """obs = referencia (campo), pred = estimación (CHM). R2 de la regresión lineal, RMSE/MAE/sesgo
    directos (pred - obs) y la recta pred = a + b*obs."""
    obs, pred = np.asarray(obs, float), np.asarray(pred, float)
    k = np.isfinite(obs) & np.isfinite(pred)
    obs, pred = obs[k], pred[k]
    if obs.size < 3:
        return dict(n=int(obs.size))
    r = np.corrcoef(obs, pred)[0, 1]
    b, a = np.polyfit(obs, pred, 1)
    e = pred - obs
    return dict(n=int(obs.size), r=float(r), r2=float(r ** 2), rmse=float(np.sqrt(np.mean(e ** 2))),
                mae=float(np.mean(np.abs(e))), bias=float(e.mean()), slope=float(b), intercept=float(a),
                rrmse_pct=float(100 * np.sqrt(np.mean(e ** 2)) / obs.mean()))


def compare_with_field(metrics_df, field_df, field_col="altura_campo_m", id_col="plot_id",
                       height_cols=None):
    """Tabla de ajuste de cada métrica de altura del CHM contra la altura de campo."""
    m = metrics_df.merge(field_df, on=id_col, how="inner")
    height_cols = height_cols or [c for c in metrics_df.columns if c.startswith("h_")]
    rows = [dict(metrica=c, **fit_metrics(m[field_col], m[c])) for c in height_cols]
    return pd.DataFrame(rows).sort_values("rmse"), m


def correlation_table(df, x_cols, y_cols, method="pearson"):
    """Matriz larga de correlación (r, R2, n) entre métricas de altura (x) e índices (y)."""
    rows = []
    for x in x_cols:
        for y in y_cols:
            k = df[[x, y]].dropna()
            if len(k) < 3:
                continue
            r = k[x].corr(k[y], method=method)
            rows.append(dict(altura=x, indice=y, n=len(k), r=r, r2=r ** 2))
    return pd.DataFrame(rows).sort_values("r2", ascending=False)


def scatter(df, x, y, path=None, title=None, one_to_one=False):
    import matplotlib.pyplot as plt
    k = df[[x, y]].dropna()
    fig, ax = plt.subplots(figsize=(4.5, 4.5))
    ax.scatter(k[x], k[y], s=12, alpha=0.6)
    if len(k) >= 3:
        b, a = np.polyfit(k[x], k[y], 1)
        xx = np.linspace(k[x].min(), k[x].max(), 10)
        r2 = k[x].corr(k[y]) ** 2
        ax.plot(xx, a + b * xx, color="C1", label=f"y = {a:.2f} + {b:.2f}x  R² = {r2:.2f}")
        ax.legend(fontsize=8)
    if one_to_one:
        lim = [min(k[x].min(), k[y].min()), max(k[x].max(), k[y].max())]
        ax.plot(lim, lim, "k--", lw=0.8)
    ax.set_xlabel(x)
    ax.set_ylabel(y)
    ax.set_title(title or f"{y} vs {x}")
    fig.tight_layout()
    if path:
        fig.savefig(path, dpi=120)
    return fig
