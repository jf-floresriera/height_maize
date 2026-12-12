"""Diagnóstico de caminos / calles internas con perfiles transversales.

Para cada línea (eje del camino) se trazan transectos perpendiculares cada `step_m`. En cada uno se
compara la elevación del camino (|d| <= half_width) contra la franja de suelo vecina
(half_width+gap <= |d| <= outer). Un desnivel sistemático (camino elevado o hundido) indica que esos
pixeles NO deben usarse para interpolar el MDT.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.ndimage import map_coordinates

from .grid import Grid


def sample(arr, grid: Grid, x, y):
    col = (np.asarray(x) - grid.transform.c) / grid.res - 0.5
    row = (grid.transform.f - np.asarray(y)) / grid.res - 0.5
    a = np.where(np.isfinite(arr), arr, -9999.0)
    v = map_coordinates(a, [row, col], order=1, mode="constant", cval=-9999.0)
    nanmask = map_coordinates(np.isfinite(arr).astype("float32"), [row, col], order=1, cval=0) < 0.999
    v[nanmask | (v < -9000)] = np.nan
    return v


def transects(line, step_m=5.0, outer_m=5.0, res=0.05):
    """Genera (dist_along, offsets, xs, ys) de transectos perpendiculares a una LineString."""
    L = line.length
    offs = np.arange(-outer_m, outer_m + res / 2, res)
    out = []
    for s in np.arange(step_m / 2, L, step_m):
        p0 = line.interpolate(max(s - 0.5, 0))
        p1 = line.interpolate(min(s + 0.5, L))
        dx, dy = p1.x - p0.x, p1.y - p0.y
        n = np.hypot(dx, dy)
        if n == 0:
            continue
        nx, ny = -dy / n, dx / n
        c = line.interpolate(s)
        out.append((s, offs, c.x + offs * nx, c.y + offs * ny))
    return out


def road_profiles(lines_gdf, rasters: dict, grid: Grid, half_width_m=1.5, gap_m=0.5, outer_m=5.0,
                  step_m=5.0, id_col=None):
    """Devuelve (tabla_por_transecto, perfiles_medios).
    rasters: dict nombre -> arreglo sobre `grid` (ej. {'MDS_sept': dsm, 'MDT_A': dtm_a})."""
    gdf = lines_gdf.to_crs(grid.crs)
    rows, prof = [], []
    for i, geom in enumerate(gdf.geometry):
        lid = gdf[id_col].iloc[i] if id_col else i
        parts = getattr(geom, "geoms", [geom])
        for part in parts:
            for s, offs, xs, ys in transects(part, step_m, outer_m, grid.res):
                road = np.abs(offs) <= half_width_m
                soil = (np.abs(offs) >= half_width_m + gap_m) & (np.abs(offs) <= outer_m)
                rec = dict(line_id=lid, dist_m=round(float(s), 2))
                for name, arr in rasters.items():
                    z = sample(arr, grid, xs, ys)
                    rec[f"{name}_road"] = np.nanmedian(z[road]) if np.isfinite(z[road]).any() else np.nan
                    rec[f"{name}_soil"] = np.nanmedian(z[soil]) if np.isfinite(z[soil]).any() else np.nan
                    rec[f"{name}_diff"] = rec[f"{name}_road"] - rec[f"{name}_soil"]
                    zc = z - np.nanmedian(z[soil]) if np.isfinite(z[soil]).any() else z * np.nan
                    prof.append(pd.DataFrame(dict(line_id=lid, raster=name, offset_m=offs, dz=zc)))
                rows.append(rec)
    table = pd.DataFrame(rows)
    mean_prof = (pd.concat(prof).groupby(["line_id", "raster", "offset_m"])["dz"].median().reset_index()
                 if prof else pd.DataFrame())
    return table, mean_prof


def road_bias_summary(table: pd.DataFrame, raster: str, tol_m=0.03):
    """Por línea: desnivel mediano camino-suelo y si se debe excluir del MDT."""
    col = f"{raster}_diff"
    g = table.groupby("line_id")[col]
    s = pd.DataFrame(dict(n=g.count(), diff_median_m=g.median(),
                          diff_p25_m=g.quantile(0.25), diff_p75_m=g.quantile(0.75)))
    s["exclude"] = s["diff_median_m"].abs() > tol_m
    s["tipo"] = np.where(s["diff_median_m"] > tol_m, "elevado",
                         np.where(s["diff_median_m"] < -tol_m, "hundido", "a nivel"))
    return s.reset_index()


def plot_profiles(mean_prof: pd.DataFrame, half_width_m=1.5, path=None):
    import matplotlib.pyplot as plt
    lines = mean_prof["line_id"].unique()
    fig, axes = plt.subplots(len(lines), 1, figsize=(8, 2.6 * len(lines)), squeeze=False)
    for ax, lid in zip(axes[:, 0], lines):
        d = mean_prof[mean_prof.line_id == lid]
        for name, dd in d.groupby("raster"):
            ax.plot(dd.offset_m, dd.dz * 100, label=name)
        ax.axvspan(-half_width_m, half_width_m, color="0.85", zorder=0)
        ax.axhline(0, color="0.4", lw=0.8)
        ax.set_title(f"Camino {lid}: perfil transversal mediano")
        ax.set_ylabel("dz vs. suelo vecino (cm)")
        ax.legend(fontsize=8)
    axes[-1, 0].set_xlabel("distancia al eje (m)")
    fig.tight_layout()
    if path:
        fig.savefig(path, dpi=120)
    return fig
