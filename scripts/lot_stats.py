#!/usr/bin/env python
"""Estadísticas completas de altura por lote (a 5 cm) y mapas de detalle de cada lote.

Salidas:
    outputs/lotes.gpkg                                   polígonos de los lotes
    outputs/estadisticas_lotes.csv                       una fila por lote (+ total)
    outputs/figs/presentacion/lotes.json                 todo, con histogramas y perfiles (para la presentación)
    outputs/figs/presentacion/chm_lote{1,2}.jpg          mapa de altura de cada lote (tema oscuro)

    python scripts/lot_stats.py [--data-root H:/Drone_valle]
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
from maizeh.lots import lot_polygons  # noqa: E402

HEIGHT_CMAP = LinearSegmentedColormap.from_list("altura", ["#3B0F70", "#2C7FB8", "#21B47E", "#C7E020", "#FDE725", "#FF8C42"])
PCTS = [1, 5, 10, 25, 50, 75, 90, 95, 98, 99]
CLASSES = [0.2, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0]


def nmad(x):
    return float(1.4826 * np.median(np.abs(x - np.median(x)))) if x.size else float("nan")


def stats_block(chm, sel, extra):
    """Estadísticas de un conjunto de píxeles (sel = máscara booleana)."""
    v = chm[sel]
    out = dict(n_px=int(v.size), area_cultivo_ha=float(v.size * extra["px_m2"] / 1e4))
    if v.size == 0:
        return out
    q = np.percentile(v, PCTS)
    out.update({f"p{p}": float(x) for p, x in zip(PCTS, q)})
    out.update(media=float(v.mean()), desv=float(v.std()), cv=float(v.std() / v.mean() * 100),
               iqr=float(q[5] - q[3]), max999=float(np.percentile(v, 99.9)))
    cnt = np.histogram(v, bins=CLASSES)[0]
    out["clases_pct"] = (cnt / cnt.sum() * 100).round(2).tolist()
    h, e = np.histogram(v, bins=80, range=(0, 4))
    out["hist"] = (h / h.sum()).round(5).tolist()
    out["hist_edges"] = e.round(3).tolist()
    return out


def lot_map(chm_l, base_l, extent, title, path, lot_geom):
    bg, fg = "#0B1220", "#EEF2F7"
    x0, x1, y0, y1 = extent
    h = 9.0
    w = h * (x1 - x0) / (y1 - y0) + 2.2
    fig, ax = plt.subplots(figsize=(w, h), facecolor=bg)
    ax.set_facecolor(bg)
    if base_l is not None:
        ax.imshow(base_l, extent=extent, cmap="gray", vmin=0, vmax=1, interpolation="bilinear")
    im = ax.imshow(chm_l, extent=extent, cmap=HEIGHT_CMAP, vmin=0, vmax=3.5, interpolation="bilinear")
    xs, ys = lot_geom.exterior.xy
    ax.plot(xs, ys, color=bg, lw=4)
    ax.plot(xs, ys, color=fg, lw=1.6)
    # escala y norte
    sb = 20 if (x1 - x0) < 120 else 50
    sx, sy = x0 + 0.06 * (x1 - x0), y0 + 0.035 * (y1 - y0)
    ax.plot([sx, sx + sb], [sy, sy], color=fg, lw=5, solid_capstyle="butt")
    ax.text(sx + sb / 2, sy + 0.015 * (y1 - y0), f"{sb} m", color=fg, ha="center", va="bottom", fontsize=13)
    nx, ny = x1 - 0.1 * (x1 - x0), y1 - 0.08 * (y1 - y0)
    ax.annotate("N", xy=(nx, ny + 0.045 * (y1 - y0)), xytext=(nx, ny), ha="center", fontsize=16, fontweight="bold", color=fg,
                arrowprops=dict(arrowstyle="-|>", color=fg, lw=2.5, mutation_scale=20))
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    cb = fig.colorbar(im, ax=ax, shrink=0.6, pad=0.02)
    cb.set_label("Altura de planta (m)", color=fg, fontsize=14)
    cb.ax.tick_params(colors=fg, labelsize=12)
    cb.outline.set_visible(False)
    ax.set_title(title, color=fg, fontsize=17, loc="left", fontweight="bold")
    fig.tight_layout()
    fig.savefig(path, dpi=170, facecolor=bg, pil_kwargs={"quality": 88})
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-root", default=None)
    a = ap.parse_args()
    if a.data_root:
        os.environ["MAIZEH_DATA_ROOT"] = a.data_root
    cfg = load_config()
    g = G.Grid.from_dict(load_json(cfg.out("grid.json")))
    method = cfg["dtm"]["method"]
    minh = cfg["metrics"]["crop_min_height_m"]
    maxh = cfg["metrics"].get("crop_max_height_m", 4.0)
    A = lambda n: read_raster(cfg.out("aligned", f"{n}.tif")) if cfg.out("aligned", f"{n}.tif").exists() else None  # noqa: E731

    lots = lot_polygons(cfg.out("aligned", "zona_lotes.tif"), g)
    lots.to_file(cfg.out("lotes.gpkg"), driver="GPKG")
    from rasterio import features
    lab = features.rasterize([(gm, i + 1) for i, gm in enumerate(lots.geometry)], out_shape=g.shape,
                             transform=g.transform, fill=0, dtype="uint8")
    chm = A(f"chm_{method}")
    zl = A("zona_lotes") == 1
    crop = zl & np.isfinite(chm) & (chm > minh) & (chm < maxh)
    px_m2 = g.res ** 2
    extra = dict(px_m2=px_m2)
    layers = {k: A(k) for k in ("ndvi", "ndre", "gndvi")}
    dtm = A(f"dtm_{method}")
    adj = A("dtm_A2_ajuste")
    hold = A("ground_holdout")
    train = A("ground_train")

    # pendiente del terreno (1 m)
    f1 = int(round(1.0 / g.res))
    d1 = G.block_reduce(dtm, f1, np.nanmean)
    gy, gx = np.gradient(d1, 1.0)
    slope = np.hypot(gx, gy) * 100
    lab1 = lab[::f1, ::f1][:slope.shape[0], :slope.shape[1]]

    # unidades de 5 m
    units = None
    mp = cfg.out("metricas_parcelas.gpkg")
    if mp.exists():
        import geopandas as gpd
        units = gpd.read_file(mp)
        units = units[units["h_p95"].notna()].copy()
        cen = units.copy()
        cen["geometry"] = units.centroid

    from pyproj import Transformer
    tr = Transformer.from_crs(g.crs, 4326, always_xy=True)
    b = g.bounds
    rows_y = b[3] - (np.arange(g.height) + 0.5) * g.res
    res = {"metodo_mdt": method, "res_m": g.res, "lotes": []}
    base_full = None
    for i, r in lots.iterrows():
        k = i + 1
        inlot = lab == k
        sel = crop & inlot
        d = dict(nombre=r.nombre, area_ha=float(r.ha), perimetro_m=float(r.perimetro_m))
        mrr = r.geometry.minimum_rotated_rectangle
        ex = np.array(mrr.exterior.coords)
        sides = np.hypot(*np.diff(ex[:3], axis=0).T)
        d["largo_m"], d["ancho_m"] = float(sides.max()), float(sides.min())
        lon, lat = tr.transform(r.geometry.centroid.x, r.geometry.centroid.y)
        d["lat"], d["lon"] = float(lat), float(lon)
        d.update(stats_block(chm, sel, extra))
        d["cobertura_pct"] = float(sel.sum() / max(1, (inlot & np.isfinite(chm)).sum()) * 100)
        for n, v in layers.items():
            if v is not None:
                vv = v[sel & np.isfinite(v)]
                d[f"{n}_mediana"] = float(np.median(vv)) if vv.size else None
        dl = dtm[inlot & np.isfinite(dtm)]
        d["terreno_p1"], d["terreno_p99"] = (float(x) for x in np.percentile(dl, [1, 99]))
        d["desnivel_m"] = d["terreno_p99"] - d["terreno_p1"]
        sl = slope[(lab1 == k) & np.isfinite(slope)]
        d["pendiente_media_pct"] = float(np.median(sl)) if sl.size else None
        if adj is not None:
            av = adj[inlot & np.isfinite(adj)] * 100
            d["ajuste_A2_cm"] = dict(mediana=float(np.median(av)), p5=float(np.percentile(av, 5)), p95=float(np.percentile(av, 95)))
        hv = chm[inlot & (hold == 1) & np.isfinite(chm)] * 100 if hold is not None else np.array([])
        d["validacion_cero_cm"] = dict(n_px=int(hv.size), area_m2=float(hv.size * px_m2),
                                       mediana=float(np.median(hv)) if hv.size else None,
                                       rmse=float(np.sqrt(np.mean(hv ** 2))) if hv.size else None,
                                       nmad=nmad(hv) if hv.size else None,
                                       p5=float(np.percentile(hv, 5)) if hv.size else None,
                                       p95=float(np.percentile(hv, 95)) if hv.size else None)
        d["suelo_ajuste_m2"] = float(((train == 1) & inlot).sum() * px_m2) if train is not None else None
        # perfil norte-sur: mediana por franjas de 5 m
        rr = np.where(sel.any(axis=1))[0]
        yv = rows_y[rr]
        bins = np.arange(np.floor(yv.min() / 5) * 5, yv.max() + 5, 5)
        prof = []
        for y0_, y1_ in zip(bins[:-1], bins[1:]):
            rws = np.where((rows_y >= y0_) & (rows_y < y1_))[0]
            vv = chm[rws][sel[rws]]
            if vv.size > 400:
                prof.append([float((y0_ + y1_) / 2), float(np.median(vv)), float(np.percentile(vv, 95))])
        d["perfil_ns"] = prof
        if units is not None:
            uu = units[cen.within(r.geometry)]
            if len(uu):
                d["unidades"] = dict(n=int(len(uu)), p95_media=float(uu.h_p95.mean()), p95_desv=float(uu.h_p95.std()),
                                     p95_min=float(uu.h_p95.min()), p95_max=float(uu.h_p95.max()),
                                     p95_p5=float(uu.h_p95.quantile(0.05)), p95_p95=float(uu.h_p95.quantile(0.95)))
                if "NDVI_mean" in uu:
                    kk = uu[["h_p95", "NDVI_mean"]].dropna()
                    d["unidades"]["r2_p95_ndvi"] = float(kk.h_p95.corr(kk.NDVI_mean) ** 2) if len(kk) > 3 else None
        res["lotes"].append(d)
        print(f"{r.nombre}: {d['area_ha']:.2f} ha · mediana {d.get('p50', np.nan):.2f} m · P95 {d.get('p95', np.nan):.2f} m")

        # mapa de detalle
        minx, miny, maxx, maxy = r.geometry.bounds
        pad = 6
        ext = (minx - pad, maxx + pad, miny - pad, maxy + pad)
        c0, c1 = int((ext[0] - b[0]) / g.res), int((ext[1] - b[0]) / g.res)
        r0, r1 = int((b[3] - ext[3]) / g.res), int((b[3] - ext[2]) / g.res)
        f = 2
        cl = np.where(sel, chm, np.nan)[r0:r1, c0:c1]
        cl = G.block_reduce(cl, f, np.nanmean)
        if base_full is None and cfg.has("ortho_crop"):
            rr_ = cfg["rasters"]["ortho_crop"]
            gf = g.coarsen(f)
            rgb = G.warp_to_grid(cfg.input("ortho_crop"), gf, [rr_["bands"][q] for q in "RGB"], "average", alpha_band=rr_.get("alpha"))
            gray = np.nanmean(rgb, 0)
            lo, hi = np.nanpercentile(gray, [1, 99.5])
            base_full = 0.12 + 0.45 * np.clip((gray - lo) / (hi - lo), 0, 1)
        bl = base_full[r0 // f:r1 // f, c0 // f:c1 // f] if base_full is not None else None
        lot_map(cl, bl, ext, f"{r.nombre} · altura de planta", cfg.out("figs", "presentacion", f"chm_lote{k}.jpg"), r.geometry)

    tot = stats_block(chm, crop & (lab > 0), extra)
    tot["area_ha"] = float(lots.ha.sum())
    res["total"] = tot
    out = cfg.out("figs", "presentacion", "lotes.json")
    out.write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    import pandas as pd
    flat = []
    for d in res["lotes"] + [dict(tot, nombre="Total")]:
        flat.append({k: v for k, v in d.items() if not isinstance(v, (list, dict))})
    pd.DataFrame(flat).to_csv(cfg.out("estadisticas_lotes.csv"), index=False)
    print("ok", out)


if __name__ == "__main__":
    main()
