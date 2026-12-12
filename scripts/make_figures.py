#!/usr/bin/env python
"""Mapas y gráficos de alta calidad para la presentación (outputs/figs/presentacion/).

Requiere haber corrido el pipeline (outputs/aligned/*.tif, metricas_parcelas.gpkg, validacion_cero.csv).
Genera además outputs/figs/presentacion/resumen.json con las cifras clave (para los contadores).

    python scripts/make_figures.py [--data-root H:/Drone_valle] [--fig-res 0.10]
"""
import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

from maizeh import grid as G  # noqa: E402
from maizeh.config import load_config  # noqa: E402
from maizeh.io import load_json, read_raster  # noqa: E402

BG, FG, MUTED = "#0B1220", "#EEF2F7", "#9AA7B8"
HEIGHT_CMAP = LinearSegmentedColormap.from_list("altura", ["#3B0F70", "#2C7FB8", "#21B47E", "#C7E020", "#FDE725", "#FF8C42"])
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 16, "axes.labelsize": 18, "xtick.labelsize": 15, "ytick.labelsize": 15, "legend.fontsize": 16, "text.color": FG, "axes.labelcolor": FG,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.edgecolor": "#33415A",
                     "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG})


def decimate(a, f):
    if f <= 1:
        return a
    return G.block_reduce(a, f, np.nanmean)


def cartography(ax, extent, scalebar_m=50):
    """Barra de escala y flecha de norte (coordenadas proyectadas en metros)."""
    x0, x1, y0, y1 = extent
    w, h = x1 - x0, y1 - y0
    sx, sy = x0 + 0.06 * w, y0 + 0.04 * h
    ax.plot([sx, sx + scalebar_m], [sy, sy], color=FG, lw=6, solid_capstyle="butt")
    ax.text(sx + scalebar_m / 2, sy + 0.012 * h, f"{scalebar_m} m", ha="center", va="bottom", fontsize=17, color=FG)
    nx, ny = x1 - 0.08 * w, y1 - 0.09 * h
    ax.annotate("N", xy=(nx, ny + 0.05 * h), xytext=(nx, ny), ha="center", fontsize=20, fontweight="bold",
                color=FG, arrowprops=dict(arrowstyle="-|>", color=FG, lw=3, mutation_scale=25))
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)


def save_map(arr, extent, path, cmap=None, vmin=None, vmax=None, label=None, title=None, rgb=False, under=None):
    h, w = arr.shape[:2]
    fig_h = 11
    fig_w = max(4.5, fig_h * w / h + (1.6 if label else 0.4))
    fig, ax = plt.subplots(figsize=(fig_w, fig_h))
    if under is not None:
        ax.imshow(under, extent=extent, cmap="gray", vmin=0, vmax=1, interpolation="bilinear")
    im = ax.imshow(arr, extent=extent, cmap=cmap, vmin=vmin, vmax=vmax, interpolation="bilinear")
    cartography(ax, extent)
    if title:
        ax.set_title(title, fontsize=22, color=FG, loc="left", pad=12, fontweight="bold")
    if label and not rgb:
        cb = fig.colorbar(im, ax=ax, shrink=0.55, pad=0.02)
        cb.set_label(label, fontsize=20)
        cb.ax.tick_params(labelsize=16)
        cb.outline.set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=150, bbox_inches="tight", pad_inches=0.15)
    plt.close(fig)
    return path


def hillshade(z, res, az=315, alt=45):
    gy, gx = np.gradient(np.where(np.isfinite(z), z, np.nanmedian(z)), res)
    slope = np.arctan(np.hypot(gx, gy))
    aspect = np.arctan2(-gx, gy)
    a, e = np.radians(az), np.radians(alt)
    hs = np.sin(e) * np.cos(slope) + np.cos(e) * np.sin(slope) * np.cos(a - aspect)
    hs[~np.isfinite(z)] = np.nan
    return np.clip(hs, 0, 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-root", default=None)
    ap.add_argument("--fig-res", type=float, default=0.10, help="resolución de los mapas (m)")
    a = ap.parse_args()
    if a.data_root:
        os.environ["MAIZEH_DATA_ROOT"] = a.data_root
    cfg = load_config()
    out = cfg.out("figs", "presentacion", "x").parent
    g = G.Grid.from_dict(load_json(cfg.out("grid.json")))
    f = max(1, int(round(a.fig_res / g.res)))
    gf = g.coarsen(f)
    b = gf.bounds
    ext = (b[0], b[2], b[1], b[3])
    R = lambda n: read_raster(cfg.out("aligned", f"{n}.tif")) if cfg.out("aligned", f"{n}.tif").exists() else None  # noqa: E731
    summary = {}

    # --- ortomosaicos RGB (septiembre ODM y mayo Metashape)
    for key, name, title in (("ortho_crop", "ortho_sept", "Ortomosaico RGB · 4-sep-2026"),
                             ("rgb_bare", "ortho_mayo", "Ortomosaico RGB · 8-may-2026 (sin cultivo)")):
        if cfg.has(key):
            rr = cfg["rasters"][key]
            rgb = G.warp_to_grid(cfg.input(key), gf, [rr["bands"][k] for k in "RGB"], "average",
                                 alpha_band=rr.get("alpha"))
            img = np.moveaxis(rgb, 0, -1)
            lo, hi = np.nanpercentile(img, [1, 99.5])
            img = np.clip((img - lo) / (hi - lo), 0, 1)
            alpha = np.isfinite(img).all(-1)
            img = np.dstack([np.nan_to_num(img), alpha.astype(float)])
            save_map(img, ext, out / f"{name}.jpg", rgb=True, title=title)
            print("ok", name)

    # --- índices
    for n, lab in (("ndvi", "NDVI"), ("ndre", "NDRE")):
        v = R(n)
        if v is not None:
            vv = decimate(v, f)
            lo, hi = np.nanpercentile(vv, [2, 98])
            save_map(vv, ext, out / f"{n}.png", "RdYlGn", lo, hi, lab, f"{lab} · 4-sep-2026")
            summary[f"{n}_mediana"] = float(np.nanmedian(v))
            print("ok", n)

    # --- terreno (MDT A) con sombreado
    dA = R("dtm_A")
    if dA is not None:
        d = decimate(dA, f)
        hs = hillshade(d, gf.res)
        lo, hi = np.nanpercentile(d, [1, 99])
        save_map(d, ext, out / "mdt.png", "terrain", lo, hi, "Elevación elipsoidal (m)", "Terreno (MDT) · vuelo sin cultivo")
        summary["desnivel_lote_m"] = float(hi - lo)
        print("ok mdt")

    # --- CHM
    method = cfg["dtm"]["method"]
    chm = R(f"chm_{method}")
    if chm is not None:
        minh = cfg["metrics"]["crop_min_height_m"]
        maxh = cfg["metrics"].get("crop_max_height_m", 4.0)
        zl = R("zona_lotes")
        zone = (zl == 1) if zl is not None else np.isfinite(chm)
        chm = np.where(zone & (chm < maxh), chm, np.nan)
        c = decimate(chm, f)
        show = np.where(c > minh, c, np.nan)
        base = R("dsm_crop")
        under = hillshade(decimate(base, f), gf.res) * 0.55 if base is not None else None
        vmax = float(np.nanpercentile(chm[chm > minh], 99)) if np.any(chm > minh) else 3
        save_map(show, ext, out / "chm.png", HEIGHT_CMAP, 0, round(vmax + 0.05, 1), "Altura de planta (m)",
                 f"Altura del dosel (CHM) · MDT {method}", under=under)
        crop = chm[np.isfinite(chm) & (chm > minh)]
        summary.update(chm_mediana_m=float(np.median(crop)), chm_p95_m=float(np.percentile(crop, 95)),
                       chm_p98_m=float(np.percentile(crop, 98)), area_cultivo_ha=float(crop.size * g.res ** 2 / 1e4))
        # histograma
        fig, ax = plt.subplots(figsize=(9, 4.8))
        ax.hist(crop, bins=120, range=(0, vmax + 0.3), color="#21B47E", alpha=0.9)
        for p, col in ((50, "#FDE725"), (95, "#FF8C42")):
            v = np.percentile(crop, p)
            ax.axvline(v, color=col, lw=2)
            ax.text(v, ax.get_ylim()[1] * 0.92, f" P{p} = {v:.2f} m", color=col, fontsize=12)
        ax.set_xlabel("Altura de planta (m)")
        ax.set_ylabel("Píxeles (5 cm)")
        fig.tight_layout()
        fig.savefig(out / "hist_altura.png", dpi=130)
        plt.close(fig)
        print("ok chm")

    # --- validación del cero
    vp = cfg.out("validacion_cero.csv")
    if vp.exists():
        import pandas as pd
        vt = pd.read_csv(vp)
        hold = R("ground_holdout")
        fig, ax = plt.subplots(figsize=(9, 4.8))
        cols = {"A": "#FDE725", "A2": "#FF8C42", "B": "#21B47E"}
        zl = R("zona_lotes")
        for m in ("A", "A2", "B"):          # C y ODM no son independientes del MDS
            cm = R(f"chm_{m}")
            if cm is None or hold is None:
                continue
            d = cm[(hold == 1) & np.isfinite(cm) & ((zl == 1) if zl is not None else True)]
            ax.hist(d * 100, bins=120, range=(-30, 30), histtype="step", lw=2.2, color=cols[m], label=f"MDT {m}")
        ax.axvline(0, color=FG, lw=1)
        ax.set_xlabel("CHM sobre suelo desnudo reservado (cm)")
        ax.set_ylabel("Píxeles")
        ax.legend(frameon=False)
        fig.tight_layout()
        fig.savefig(out / "validacion_cero.png", dpi=130)
        plt.close(fig)
        r = vt[(vt.dtm == method) & (vt.conjunto == "reserva_auto_en_lotes")]
        if len(r):
            summary.update(val_bias_cm=float(r.bias.iloc[0] * 100), val_rmse_cm=float(r.rmse.iloc[0] * 100),
                           val_nmad_cm=float(r.nmad.iloc[0] * 100), val_n=int(r.n.iloc[0]))
        summary["validacion"] = vt.round(4).to_dict(orient="records")
        print("ok validacion")

    # --- métricas por parcela
    mp = cfg.out("metricas_parcelas.gpkg")
    if mp.exists():
        import geopandas as gpd
        m = gpd.read_file(mp)
        fig, ax = plt.subplots(figsize=(max(4.5, 11 * (ext[1] - ext[0]) / (ext[3] - ext[2]) + 1.6), 11))
        m.plot(column="h_p95", cmap=HEIGHT_CMAP, ax=ax, legend=True, missing_kwds={"color": "#1E293B"},
               legend_kwds={"shrink": 0.55, "label": "P95 de altura (m)"})
        ax.set_xlim(ext[0], ext[1])
        ax.set_ylim(ext[2], ext[3])
        cartography(ax, ext)
        ax.set_title("Altura P95 por unidad de manejo", fontsize=22, loc="left", color=FG, fontweight="bold")
        fig.tight_layout()
        fig.savefig(out / "p95_unidades.png", dpi=150, bbox_inches="tight")
        plt.close(fig)
        k = m["h_p95"].notna()
        summary.update(n_unidades=int(k.sum()), p95_unidades_media_m=float(m.loc[k, "h_p95"].mean()),
                       p95_unidades_min_m=float(m.loc[k, "h_p95"].quantile(0.05)),
                       p95_unidades_max_m=float(m.loc[k, "h_p95"].quantile(0.95)),
                       cobertura_media=float(m.loc[k, "cobertura"].mean()))
        # clases de altura para gráfico de barras
        bins = [0, 1.0, 1.5, 2.0, 2.5, 10]
        labels = ["<1,0", "1,0–1,5", "1,5–2,0", "2,0–2,5", ">2,5"]
        cnt = np.histogram(m.loc[k, "h_p95"], bins=bins)[0]
        summary["clases_p95"] = dict(zip(labels, (cnt / cnt.sum() * 100).round(1).tolist()))
        for idx in ("NDVI", "NDRE"):
            col = f"{idx}_mean"
            if col in m.columns:
                kk = m[["h_p95", col]].dropna()
                if len(kk) > 3:
                    r = kk["h_p95"].corr(kk[col])
                    summary[f"r2_p95_{idx.lower()}"] = float(r ** 2)
                    summary[f"r_p95_{idx.lower()}"] = float(r)
                    fig, ax = plt.subplots(figsize=(6, 5))
                    ax.scatter(kk[col], kk["h_p95"], s=10, alpha=0.5, color="#21B47E", edgecolor="none")
                    bb, aa = np.polyfit(kk[col], kk["h_p95"], 1)
                    xx = np.linspace(kk[col].min(), kk[col].max(), 10)
                    ax.plot(xx, aa + bb * xx, color="#FF8C42", lw=2.5, label=f"R² = {r**2:.2f}")
                    ax.set_xlabel(f"{idx} medio de la unidad")
                    ax.set_ylabel("P95 de altura (m)")
                    ax.legend(frameon=False)
                    fig.tight_layout()
                    fig.savefig(out / f"scatter_p95_{idx.lower()}.png", dpi=130)
                    plt.close(fig)
        print("ok parcelas")

    cj = cfg.out("coreg.json")
    if cj.exists():
        c = load_json(cj)
        summary.update(coreg_offset_cm=float(c.get("offset", 0) * 100), coreg_nmad_cm=float(c.get("nmad", np.nan) * 100))
    summary.update(grilla_ancho_m=round(g.width * g.res), grilla_alto_m=round(g.height * g.res), res_cm=g.res * 100)
    with open(out / "resumen.json", "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2, ensure_ascii=False)
    print(json.dumps({k: v for k, v in summary.items() if k != "validacion"}, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
