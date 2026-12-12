#!/usr/bin/env python
"""Serie de mapas cartográficos (A3 horizontal, escala fija) con todos los elementos del mapa.

Cada hoja lleva: marco con coordenadas (EPSG:9377), cuadrícula, título, leyenda, flecha de norte,
escala gráfica y numérica, mapas de ubicación (Colombia y Valle del Cauca), límites de los lotes,
sistema de referencia, fuentes, autor y fecha.

Salidas:
    outputs/mapas/NN_nombre.png      300 dpi, tema claro (impresión)
    outputs/mapas/atlas_mapas.pdf    todas las hojas en un PDF
    outputs/mapas/oscuro/NN_nombre.jpg  tema oscuro para la presentación

    python scripts/make_maps.py [--data-root H:/Drone_valle] [--autor "Nombre"] [--fig-res 0.10]

Límites administrativos: geoBoundaries (Runfola et al., 2020), se descargan a data/ref/ si faltan.
"""
import argparse
import os
import sys
import urllib.request
from datetime import date
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.patheffects as pe  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.backends.backend_pdf import PdfPages  # noqa: E402
from matplotlib.colors import BoundaryNorm, LinearSegmentedColormap, ListedColormap  # noqa: E402
from matplotlib.patches import Patch, Polygon, Rectangle  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

from maizeh import grid as G  # noqa: E402
from maizeh.config import load_config  # noqa: E402
from maizeh.io import load_json, read_raster  # noqa: E402

PAGE_W, PAGE_H = 42.0, 29.7            # A3 horizontal, cm
SCALES = [1000, 1250, 1500, 2000, 2500, 3000, 4000, 5000]
HEIGHT_CMAP = LinearSegmentedColormap.from_list("altura", ["#3B0F70", "#2C7FB8", "#21B47E", "#C7E020", "#FDE725", "#FF8C42"])
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
GB = "https://github.com/wmgeolab/geoBoundaries/raw/9469f09/releaseData/gbOpen/COL/{lvl}/geoBoundaries-COL-{lvl}_simplified.geojson"

THEMES = {
    "claro": dict(bg="white", fg="#111827", muted="#4B5563", grid="#6B7280", frame="#111827", panel="#F3F4F6",
                  nodata="#E5E7EB", lot="#111827", halo="white", basemap=(0.55, 1.0), dpi=300),
    "oscuro": dict(bg="#0B1220", fg="#EEF2F7", muted="#9AA7B8", grid="#64748B", frame="#CBD5E1", panel="#111A2E",
                   nodata="#1E293B", lot="#F8FAFC", halo="#0B1220", basemap=(0.10, 0.55), dpi=170),
}


# ----------------------------------------------------------------------------- utilidades
def fx(x):
    return x / PAGE_W


def fy(y):
    return y / PAGE_H


def fmt_num(v, dec=0):
    s = f"{v:,.{dec}f}"
    return s.replace(",", " ").replace(".", ",")


def ensure_ref(ref_dir: Path):
    ref_dir.mkdir(parents=True, exist_ok=True)
    out = {}
    for lvl in ("ADM1", "ADM2"):
        p = ref_dir / f"col_{lvl.lower()}.geojson"
        if not p.exists():
            try:
                urllib.request.urlretrieve(GB.format(lvl=lvl), p)
            except Exception as e:  # sin red: los mapas salen sin recuadros de ubicación
                print("no se pudo descargar", lvl, e)
                continue
        out[lvl] = p
    return out


def nice_step(span_m):
    for s in (10, 20, 25, 50, 100, 200, 250, 500):
        if span_m / s <= 6:
            return s
    return 1000


# ----------------------------------------------------------------------------- datos
class Data:
    def __init__(self, cfg, fig_res):
        self.cfg = cfg
        g = G.Grid.from_dict(load_json(cfg.out("grid.json")))
        f = max(1, int(round(fig_res / g.res)))
        self.g, self.f, self.gf = g, f, g.coarsen(f)
        dsm = self.layer("dsm_crop")
        ok = np.isfinite(dsm)
        rows, cols = np.where(ok)
        b = self.gf.bounds
        r = self.gf.res
        pad = 6.0
        x0 = np.floor((b[0] + cols.min() * r - pad) / 10) * 10
        x1 = np.ceil((b[0] + (cols.max() + 1) * r + pad) / 10) * 10
        y1 = np.ceil((b[3] - rows.min() * r + pad) / 10) * 10
        y0 = np.floor((b[3] - (rows.max() + 1) * r - pad) / 10) * 10
        self.extent = (x0, x1, y0, y1)
        self.valid = ok
        self._cache = {}

    def crop(self, a):
        """Recorta un arreglo de la grilla gruesa al extent del mapa (rellenando con NaN)."""
        b, r = self.gf.bounds, self.gf.res
        x0, x1, y0, y1 = self.extent
        c0, c1 = int(round((x0 - b[0]) / r)), int(round((x1 - b[0]) / r))
        r0, r1 = int(round((b[3] - y1) / r)), int(round((b[3] - y0) / r))
        shp = (r1 - r0, c1 - c0) + a.shape[2:]
        out = np.full(shp, np.nan, dtype="float32")
        sr0, sc0 = max(r0, 0), max(c0, 0)
        sr1, sc1 = min(r1, a.shape[0]), min(c1, a.shape[1])
        out[sr0 - r0:sr1 - r0, sc0 - c0:sc1 - c0] = a[sr0:sr1, sc0:sc1]
        return out

    def layer(self, name, reducer=np.nanmean):
        p = self.cfg.out("aligned", f"{name}.tif")
        if not p.exists():
            return None
        a = read_raster(p)
        return G.block_reduce(a, self.f, reducer) if self.f > 1 else a

    def get(self, name, reducer=np.nanmean):
        if name not in self._cache:
            a = self.layer(name, reducer)
            self._cache[name] = None if a is None else self.crop(a)
        return self._cache[name]

    def rgb(self, key):
        if key in self._cache:
            return self._cache[key]
        cfg = self.cfg
        if not cfg.has(key):
            return None
        rr = cfg["rasters"][key]
        a = G.warp_to_grid(cfg.input(key), self.gf, [rr["bands"][k] for k in "RGB"], "average", alpha_band=rr.get("alpha"))
        img = np.moveaxis(a, 0, -1)
        lo, hi = np.nanpercentile(img, [1, 99.5])
        img = np.clip((img - lo) / (hi - lo), 0, 1)
        self._cache[key] = self.crop(img)
        return self._cache[key]

    def ms(self):
        """Bandas multiespectrales (G, R, RE, NIR) en reflectancia aproximada (DN / 32 768)."""
        if "ms" in self._cache:
            return self._cache["ms"]
        cfg = self.cfg
        if not cfg.has("ms_ortho"):
            return None
        mr = cfg["rasters"]["ms_ortho"]
        names = list(mr["bands"].keys())
        arr = G.warp_to_grid(cfg.input("ms_ortho"), self.gf, [mr["bands"][k] for k in names], "average",
                             src_nodata=mr.get("fill_value"), alpha_band=mr.get("alpha"))
        self._cache["ms"] = {k: self.crop(v) / 32768.0 for k, v in zip(names, arr)}
        return self._cache["ms"]

    def lot_mask(self):
        """Arreglo con el número de lote (1..n) de cada píxel del mapa; 0 fuera de lotes."""
        if "lot_mask" not in self._cache:
            from rasterio import features
            from affine import Affine
            x0, x1, y0, y1 = self.extent
            r = self.gf.res
            shp = (int(round((y1 - y0) / r)), int(round((x1 - x0) / r)))
            lots = self.lots()
            self._cache["lot_mask"] = features.rasterize([(gm, i + 1) for i, gm in enumerate(lots.geometry)], out_shape=shp,
                                                         transform=Affine(r, 0, x0, 0, -r, y1), fill=0, dtype="uint8")
        return self._cache["lot_mask"]

    def lots(self):
        """Polígonos de los lotes analizados a partir de zona_lotes.tif."""
        if "lots" in self._cache:
            return self._cache["lots"]
        import geopandas as gpd
        from rasterio import features
        from shapely.geometry import shape
        zl = read_raster(self.cfg.out("aligned", "zona_lotes.tif"))
        f = max(1, int(round(0.5 / self.g.res)))
        z = G.block_reduce(np.where(zl == 1, 1.0, 0.0), f, np.nanmean)
        z = (z >= 0.5).astype("uint8")
        gz = self.g.coarsen(f)
        geoms = [shape(s) for s, v in features.shapes(z, mask=z == 1, transform=gz.transform) if v == 1]
        gdf = gpd.GeoDataFrame(geometry=geoms, crs=self.g.crs)
        from shapely.geometry import Polygon as SPoly

        def fill_small(p, min_hole=400.0):
            if p.geom_type != "Polygon":
                return p
            return SPoly(p.exterior, [r for r in p.interiors if SPoly(r).area >= min_hole])
        gdf["geometry"] = gdf.buffer(0.6).buffer(-0.6).simplify(0.4).apply(fill_small)
        gdf = gdf[gdf.area >= 1000].copy()
        gdf["cy"] = gdf.centroid.y
        gdf = gdf.sort_values("cy", ascending=False).reset_index(drop=True)
        gdf["nombre"] = [f"Lote {i + 1}" for i in range(len(gdf))]
        gdf["ha"] = gdf.area / 1e4
        self._cache["lots"] = gdf
        return gdf


def hillshade(z, res, az=315, alt=45):
    zz = np.where(np.isfinite(z), z, np.nanmedian(z))
    gy, gx = np.gradient(zz, res)
    slope = np.arctan(np.hypot(gx, gy))
    aspect = np.arctan2(-gx, gy)
    a, e = np.radians(az), np.radians(alt)
    hs = np.sin(e) * np.cos(slope) + np.cos(e) * np.sin(slope) * np.cos(a - aspect)
    hs[~np.isfinite(z)] = np.nan
    return np.clip(hs, 0, 1)


def gray_base(D, th):
    """Ortomosaico de septiembre en grises, aclarado u oscurecido según el tema."""
    rgb = D.rgb("ortho_crop")
    if rgb is None:
        return None
    g = np.nanmean(rgb, axis=-1)
    lo, hi = th["basemap"]
    g = lo + (hi - lo) * g
    a = np.isfinite(rgb).all(-1)
    return np.dstack([np.nan_to_num(g)] * 3 + [a.astype(float)])


# ----------------------------------------------------------------------------- hoja
class Sheet:
    def __init__(self, D, th, scale_den):
        self.D, self.th, self.S = D, th, scale_den
        x0, x1, y0, y1 = D.extent
        self.map_w = (x1 - x0) / scale_den * 100
        self.map_h = (y1 - y0) / scale_den * 100
        self.fig = plt.figure(figsize=(PAGE_W / 2.54, PAGE_H / 2.54), facecolor=th["bg"])
        self.ml, self.mb = 2.2, 1.9
        self.ax = self.fig.add_axes([fx(self.ml), fy(self.mb), fx(self.map_w), fy(self.map_h)])
        self.ax.set_facecolor(th["nodata"])
        self.px0 = self.px = self.ml + self.map_w + 2.0   # inicio del panel
        self.pw = PAGE_W - 1.2 - self.px                  # ancho del panel
        self.cw = (self.pw - 1.0) / 2 if self.pw > 18 else self.pw   # dos columnas si cabe
        self.px2 = self.px + self.cw + 1.0 if self.pw > 18 else self.px

    # --- marco y cuadrícula
    def frame(self):
        th, ax = self.th, self.ax
        x0, x1, y0, y1 = self.D.extent
        ax.set_xlim(x0, x1)
        ax.set_ylim(y0, y1)
        ax.set_aspect("equal", adjustable="box")
        step = nice_step(max(x1 - x0, y1 - y0) / 1.5)
        xs = np.arange(np.ceil(x0 / step) * step, x1 + 1e-6, step)
        ys = np.arange(np.ceil(y0 / step) * step, y1 + 1e-6, step)
        ax.set_xticks(xs)
        ax.set_yticks(ys)
        ax.set_xticklabels([fmt_num(v) for v in xs])
        ax.set_yticklabels([fmt_num(v) for v in ys], rotation=90, va="center")
        ax.tick_params(which="both", direction="in", length=6, width=1.0, color=th["frame"], labelsize=7.5,
                       labelcolor=th["fg"], top=True, right=True, labeltop=True, labelright=True)
        for lab in ax.get_yticklabels(which="both"):
            lab.set_rotation(90)
        ax.grid(True, color=th["grid"], lw=0.5, ls=(0, (4, 4)), alpha=0.8)
        ax.set_axisbelow(False)
        for s in ax.spines.values():
            s.set_color(th["frame"])
            s.set_linewidth(1.6)
        ax.set_xlabel("Este (m) · EPSG:9377", fontsize=8, color=th["muted"], labelpad=4)
        ax.set_ylabel("Norte (m) · EPSG:9377", fontsize=8, color=th["muted"], labelpad=4)
        # borde exterior de la hoja (línea de neto)
        self.fig.add_artist(Rectangle((fx(0.5), fy(0.5)), fx(PAGE_W - 1.0), fy(PAGE_H - 1.0), transform=self.fig.transFigure,
                                      fill=False, lw=2.0, ec=th["frame"]))
        self.fig.add_artist(Rectangle((fx(0.62), fy(0.62)), fx(PAGE_W - 1.24), fy(PAGE_H - 1.24), transform=self.fig.transFigure,
                                      fill=False, lw=0.6, ec=th["frame"]))
        # separador del panel
        self.fig.add_artist(Line2D([fx(self.px - 0.6)] * 2, [fy(0.62), fy(PAGE_H - 0.62)], transform=self.fig.transFigure,
                                   lw=0.8, color=th["frame"]))

    def image(self, arr, **kw):
        x0, x1, y0, y1 = self.D.extent
        return self.ax.imshow(arr, extent=(x0, x1, y0, y1), interpolation="bilinear", zorder=1, **kw)

    def lots(self, labels=True):
        th = self.th
        lots = self.D.lots()
        lots.boundary.plot(ax=self.ax, color=th["halo"], lw=3.2, zorder=5)
        lots.boundary.plot(ax=self.ax, color=th["lot"], lw=1.3, zorder=6)
        if labels:
            for _, r in lots.iterrows():
                p = r.geometry.representative_point()
                self.ax.text(p.x, p.y, f"{r.nombre}\n{fmt_num(r.ha, 2)} ha", ha="center", va="center", fontsize=9,
                             fontweight="bold", color=th["fg"], zorder=7,
                             path_effects=[pe.withStroke(linewidth=3, foreground=th["halo"])])
        x0, x1, y0, y1 = self.D.extent
        self.ax.set_xlim(x0, x1)
        self.ax.set_ylim(y0, y1)

    # --- panel lateral
    def text(self, x, y, s, **kw):
        kw.setdefault("color", self.th["fg"])
        return self.fig.text(fx(x), fy(y), s, **kw)

    def header(self, num, title, subtitle, project):
        x, top = self.px, PAGE_H - 1.5
        self.text(x, top, project.upper(), fontsize=9, fontweight="bold", color="#16A34A" if self.th["bg"] == "white" else "#A3E635")
        self.text(x, top - 1.05, f"Mapa {num}. {title}", fontsize=17, fontweight="bold", va="top", wrap=True)
        self.text(x, top - 2.45, subtitle, fontsize=10, color=self.th["muted"], va="top")
        return top - 3.4

    def legend_colorbar(self, y, mappable, label, ticks=None, extra=None):
        th = self.th
        self.text(self.px, y, "Leyenda", fontsize=11, fontweight="bold", va="top")
        cax = self.fig.add_axes([fx(self.px), fy(y - 1.65), fx(min(self.cw, 11.0)), fy(0.45)])
        cb = self.fig.colorbar(mappable, cax=cax, orientation="horizontal", ticks=ticks)
        cb.outline.set_edgecolor(th["frame"])
        cb.outline.set_linewidth(0.8)
        cb.ax.tick_params(labelsize=8, colors=th["fg"], length=3)
        cb.set_label(label, fontsize=9, color=th["fg"], labelpad=3)
        return self.legend_items(y - 2.95, extra)

    def legend_classes(self, y, items, title="Leyenda", extra=None):
        self.text(self.px, y, title, fontsize=11, fontweight="bold", va="top")
        return self.legend_items(y - 0.75, list(items) + list(extra or []))

    def legend_items(self, y, items):
        th = self.th
        items = list(items or []) + [("line", th["lot"], "Límite de lote analizado")]
        for kind, color, label in items:
            if kind == "line":
                self.fig.add_artist(Line2D([fx(self.px), fx(self.px + 0.9)], [fy(y - 0.17)] * 2, transform=self.fig.transFigure,
                                           color=th["halo"], lw=4))
                self.fig.add_artist(Line2D([fx(self.px), fx(self.px + 0.9)], [fy(y - 0.17)] * 2, transform=self.fig.transFigure,
                                           color=color, lw=1.6))
            elif kind == "dot":
                self.fig.add_artist(Line2D([fx(self.px + 0.45)], [fy(y - 0.17)], transform=self.fig.transFigure, marker="s",
                                           ms=7, color=color, mec=th["frame"], mew=0.4))
            else:
                self.fig.add_artist(Rectangle((fx(self.px), fy(y - 0.38)), fx(0.9), fy(0.42), transform=self.fig.transFigure,
                                              fc=color, ec=th["frame"], lw=0.5))
            self.text(self.px + 1.2, y - 0.17, label, fontsize=8.5, va="center")
            y -= 0.6
        return y - 0.3

    def location(self, y, ref):
        """Dos recuadros: Colombia (departamento resaltado) y Valle del Cauca (municipio resaltado)."""
        th = self.th
        if not ref:
            return y
        import geopandas as gpd
        from shapely.geometry import Point
        from pyproj import Transformer
        x0, x1, y0, y1 = self.D.extent
        lon, lat = Transformer.from_crs(self.D.g.crs, 4326, always_xy=True).transform((x0 + x1) / 2, (y0 + y1) / 2)
        pt = Point(lon, lat)
        self.text(self.px, y, "Localización", fontsize=11, fontweight="bold", va="top")
        y -= 0.45
        h = 5.4
        w = (self.cw - 0.6) / 2
        adm1 = gpd.read_file(ref["ADM1"])
        dep = adm1[adm1.contains(pt)]
        land, hi, hi2 = ("#E5E7EB", "#86EFAC", "#16A34A") if th["bg"] == "white" else ("#243049", "#3F6212", "#A3E635")
        ax1 = self.fig.add_axes([fx(self.px), fy(y - 0.6 - h), fx(w), fy(h)])
        adm1.plot(ax=ax1, color=land, edgecolor=th["muted"], lw=0.25)
        dep.plot(ax=ax1, color=hi, edgecolor=th["fg"], lw=0.6)
        ax1.plot(lon, lat, "o", ms=4.5, color="#DC2626", mec="white", mew=0.8)
        ax1.set_xlim(-79.5, -66.7)
        ax1.set_ylim(-4.4, 12.7)
        ax1.set_title("Colombia", fontsize=8.5, color=th["fg"], pad=3)
        ax2 = self.fig.add_axes([fx(self.px + w + 0.6), fy(y - 0.6 - h), fx(w), fy(h)])
        dname = dep.shapeName.iloc[0] if len(dep) else ""
        mun_name = ""
        if "ADM2" in ref and len(dep):
            adm2 = gpd.read_file(ref["ADM2"])
            adm2 = adm2[adm2.representative_point().within(dep.geometry.iloc[0].buffer(0.01))]
            mun = adm2[adm2.contains(pt)]
            adm2.plot(ax=ax2, color=land, edgecolor=th["muted"], lw=0.25)
            mun.plot(ax=ax2, color=hi2, edgecolor=th["fg"], lw=0.6)
            mun_name = mun.shapeName.iloc[0] if len(mun) else ""
        else:
            dep.plot(ax=ax2, color=land, edgecolor=th["fg"], lw=0.5)
        ax2.plot(lon, lat, "o", ms=4.5, color="#DC2626", mec="white", mew=0.8)
        ax2.set_title(dname + (f" · {mun_name}" if mun_name else ""), fontsize=8.5, color=th["fg"], pad=3)
        for a in (ax1, ax2):
            a.set_aspect(1 / np.cos(np.radians(lat)))
            a.set_xticks([])
            a.set_yticks([])
            a.set_facecolor("#DBEAFE" if th["bg"] == "white" else "#0E1A33")
            for s in a.spines.values():
                s.set_color(th["frame"])
                s.set_linewidth(0.8)
        self.loc = dict(lon=lon, lat=lat, mun=mun_name, dep=dname)
        return y - 0.6 - h - 0.9

    def north_scale(self, y):
        th = self.th
        # flecha de norte (dos mitades)
        nx, ny, s = self.px + 0.9, y - 2.4, 1.0
        L = [(nx, ny + 1.6 * s), (nx - 0.55 * s, ny - 0.2 * s), (nx, ny + 0.25 * s)]
        R = [(nx, ny + 1.6 * s), (nx + 0.55 * s, ny - 0.2 * s), (nx, ny + 0.25 * s)]
        tf = lambda pts: [(fx(a), fy(b)) for a, b in pts]  # noqa: E731
        self.fig.add_artist(Polygon(tf(L), closed=True, transform=self.fig.transFigure, fc=th["fg"], ec=th["fg"], lw=0.8))
        self.fig.add_artist(Polygon(tf(R), closed=True, transform=self.fig.transFigure, fc=th["bg"], ec=th["fg"], lw=0.8))
        self.text(nx, ny + 1.75 * s, "N", ha="center", va="bottom", fontsize=14, fontweight="bold")
        # escala gráfica con segmentos alternos
        sx = self.px + 2.6
        bar_m = 100 if self.S <= 2500 else 200
        segs = [0, bar_m / 4, bar_m / 2, bar_m]
        to_cm = lambda m: m / self.S * 100  # noqa: E731
        by = y - 1.6
        for i in range(len(segs) - 1):
            a, b = to_cm(segs[i]), to_cm(segs[i + 1])
            self.fig.add_artist(Rectangle((fx(sx + a), fy(by)), fx(b - a), fy(0.22), transform=self.fig.transFigure,
                                          fc=th["fg"] if i % 2 == 0 else th["bg"], ec=th["fg"], lw=0.8))
        for m in segs:
            self.text(sx + to_cm(m), by - 0.12, fmt_num(m), ha="center", va="top", fontsize=8)
        self.text(sx + to_cm(bar_m) + 0.35, by + 0.11, "m", va="center", fontsize=8)
        self.text(sx, by + 0.55, f"Escala 1:{fmt_num(self.S)}", fontsize=11, fontweight="bold", va="bottom")
        self.text(sx, by - 0.75, "Hoja A3 impresa al 100 %", fontsize=7.5, color=th["muted"], va="top")
        return y - 3.6

    def metadata(self, y, lines, autor):
        th = self.th
        self.text(self.px, y, "Información cartográfica", fontsize=11, fontweight="bold", va="top")
        y -= 0.75
        import textwrap
        chars = max(20, int((self.cw - 3.8) / 0.148))      # ~0,165 cm por carácter a 7,8 pt
        for k, v in lines:
            self.text(self.px, y, k, fontsize=7.8, fontweight="bold", va="top")
            wrapped = textwrap.fill(v, chars)
            self.text(self.px + 3.6, y, wrapped, fontsize=7.8, va="top", color=th["muted"], linespacing=1.3)
            y -= 0.42 * (wrapped.count("\n") + 1) + 0.2
        today = date.today()
        self.text(self.px0, 1.15, f"Elaboró: {autor}  ·  {MESES[today.month - 1]} de {today.year}", fontsize=8, color=th["muted"])
        return y

    def stats(self, y, groups, label, unit, dec=2, hist=True):
        """Tabla y histograma por lote. groups: lista de (nombre, área_ha, valores)."""
        th = self.th
        x = self.px0
        self.text(x, y, f"Estadísticas por lote · {label}", fontsize=11, fontweight="bold", va="top")
        y -= 0.85
        cols = ["Lote", "Área (ha)", "Media", "Mediana", "P5", "P95", "Desv. est."]
        xs = [x, x + 2.0, x + 4.0, x + 5.9, x + 7.8, x + 9.5, x + 11.2]
        for cx, c in zip(xs, cols):
            self.text(cx, y, c, fontsize=8, fontweight="bold", va="top")
        y -= 0.3
        self.fig.add_artist(Line2D([fx(x), fx(x + 13.0)], [fy(y)] * 2, transform=self.fig.transFigure, color=th["frame"], lw=0.8))
        y -= 0.2
        palette = ["#2563EB", "#DC2626", "#059669", "#D97706", "#7C3AED"]
        for i, (name, ha, v) in enumerate(groups):
            v = v[np.isfinite(v)]
            if v.size == 0:
                row = [name, fmt_num(ha, 2)] + ["–"] * 5
            else:
                q = np.percentile(v, [5, 50, 95])
                row = [name, fmt_num(ha, 2), fmt_num(v.mean(), dec), fmt_num(q[1], dec), fmt_num(q[0], dec), fmt_num(q[2], dec), fmt_num(v.std(), dec)]
            for j, (cx, c) in enumerate(zip(xs, row)):
                self.text(cx, y, c, fontsize=8, va="top", color=palette[i % 5] if j == 0 and hist else th["fg"],
                          fontweight="bold" if j == 0 else "normal")
            y -= 0.48
        self.text(x, y - 0.05, f"Unidades: {unit}" if unit else "", fontsize=7.2, color=th["muted"], va="top")
        if hist and any(np.isfinite(g[2]).any() for g in groups):
            hx = x + 14.0
            hw = PAGE_W - 1.6 - hx
            if hw > 5:
                ax = self.fig.add_axes([fx(hx), fy(y - 0.2), fx(hw), fy(self._ytbl - (y - 0.2) - 0.6)])
                allv = np.concatenate([g[2][np.isfinite(g[2])] for g in groups])
                lo, hi = np.percentile(allv, [0.5, 99.5])
                for i, (name, ha, v) in enumerate(groups):
                    v = v[np.isfinite(v)]
                    if v.size:
                        ax.hist(v, bins=60, range=(lo, hi), histtype="step", lw=1.6, color=palette[i % 5], density=True, label=name)
                ax.set_facecolor(th["bg"])
                ax.tick_params(labelsize=7, colors=th["fg"])
                ax.set_yticks([])
                for sp in ("top", "right", "left"):
                    ax.spines[sp].set_visible(False)
                ax.spines["bottom"].set_color(th["frame"])
                ax.set_xlabel(label + (f" ({unit})" if unit else ""), fontsize=8, color=th["fg"])
                ax.legend(fontsize=7.5, frameon=False, labelcolor=th["fg"])
        return y

    def save(self, path, pdf=None):
        self.fig.savefig(path, dpi=self.th["dpi"], facecolor=self.th["bg"])
        if pdf is not None:
            pdf.savefig(self.fig, facecolor=self.th["bg"])
        plt.close(self.fig)


# ----------------------------------------------------------------------------- mapas
def build(D, th, scale, ref, autor, out_dir, ext, pdf=None):
    cfg = D.cfg
    project = "Altura de maíz con dron · Finca La Lorenza"
    method = cfg["dtm"]["method"]
    minh = cfg["metrics"]["crop_min_height_m"]
    maxh = cfg["metrics"].get("crop_max_height_m", 4.0)
    base = gray_base(D, th)
    res_txt = f"{fmt_num(D.g.res * 100)} cm (análisis) · {fmt_num(D.gf.res * 100)} cm (este mapa)"
    common = [
        ("Sistema de referencia", "MAGNA-SIRGAS 2018 / Origen-Nacional (EPSG:9377)"),
        ("Proyección", "Transversa de Mercator · factor 0,9992 · unidades: metros"),
        ("Alturas", "Elipsoidales (GRS80, RTK). La altura de planta es relativa al suelo"),
    ]
    vuelo_sep = ("Vuelo cultivo", "DJI Mavic 3M RTK · 4-sep-2026 · 161 fotos RGB · OpenDroneMap 3.6.2")
    vuelo_may = ("Vuelo terreno", "DJI Mavic 3M RTK · 8-may-2026 (sin cultivo) · Agisoft Metashape")
    limites = ("Límites", "geoBoundaries (Runfola et al., 2020)")
    made = []

    def lot_groups(arr=None, units=None, col=None):
        lots = D.lots()
        out = []
        if units is not None:
            cen = units.copy()
            cen["geometry"] = units.centroid
            for i, r in lots.iterrows():
                sel = cen[cen.within(r.geometry)]
                out.append((r.nombre, r.ha, sel[col].to_numpy(dtype=float)))
        else:
            lm = D.lot_mask()
            for i, r in lots.iterrows():
                out.append((r.nombre, r.ha, arr[lm == i + 1] if arr is not None else np.array([np.nan])))
        return out

    def finish(sh, num, name, extra_meta, stats=None):
        loc = getattr(sh, "loc", None)
        meta = list(common)
        if loc:
            meta.insert(0, ("Ubicación", f"{loc['mun']}, {loc['dep']} · {fmt_num(loc['lat'], 4)}° N, {fmt_num(-loc['lon'], 4)}° O"))
        meta += extra_meta + [("Resolución", res_txt), limites]
        y_meta = sh.metadata(sh._y, meta, autor)
        if stats is not None:
            groups, lab, unit, dec = stats
            sh._ytbl = min(y_meta, sh._ycol1) - 0.5
            sh.stats(sh._ytbl, groups, lab, unit, dec)
        p = out_dir / f"{num:02d}_{name}.{ext}"
        sh.save(p, pdf)
        made.append(p)
        print("ok", p.name)

    def new(num, title, subtitle):
        sh = Sheet(D, th, scale)
        sh.frame()
        sh._y = sh._ytop = sh.header(num, title, subtitle, project)
        return sh

    def tail(sh, y):
        sh._ycol1 = sh.location(y, ref)
        sh.px = sh.px2                       # segunda columna: norte, escala e información
        sh._y = sh.north_scale(sh._ytop + 0.2)

    counter = iter(range(1, 100))
    from scipy import ndimage as ndi
    zl = D.get("zona_lotes", np.nanmax)
    zone = (zl == 1) if zl is not None else None
    ms_src = ("Imagen", "Ortomosaico multiespectral (G, R, RE, NIR) · 4-sep-2026 · Agisoft Metashape")

    chm = D.get(f"chm_{method}")
    c = None
    if chm is not None:
        zz = zone if zone is not None else np.isfinite(chm)
        c = np.where(zz & (chm > minh) & (chm < maxh), chm, np.nan)
    st_h = (lot_groups(c), "Altura de planta", "m", 2) if c is not None else None

    def background(sh):
        if base is not None:
            sh.image(base)

    # ---------------------------------------------------------------- ortomosaicos
    for key, name, title, sub, src in (("ortho_crop", "ortomosaico_sept", "Ortomosaico RGB del cultivo",
                                        "Color verdadero · maíz en senescencia · 4 de septiembre de 2026", vuelo_sep),
                                       ("rgb_bare", "ortomosaico_mayo", "Ortomosaico RGB sin cultivo",
                                        "Color verdadero · suelo preparado · 8 de mayo de 2026", vuelo_may)):
        rgb = D.rgb(key)
        if rgb is None:
            continue
        num = next(counter)
        sh = new(num, title, sub)
        a = np.isfinite(rgb).all(-1)
        sh.image(np.dstack([np.nan_to_num(rgb), a.astype(float)]))
        sh.lots()
        y = sh.legend_classes(sh._y, [("box", th["nodata"], "Fuera del área volada")])
        tail(sh, y)
        finish(sh, num, name, [src], st_h)

    ms = D.ms()
    if ms is not None:
        num = next(counter)
        sh = new(num, "Ortomosaico multiespectral en falso color", "Composición NIR-R-G: la vegetación activa se ve roja · 4-sep-2026")
        fc = np.dstack([ms["NIR"], ms["R"], ms["G"]])
        lo, hi = np.nanpercentile(fc, [1, 99], axis=(0, 1))
        fc = np.clip((fc - lo) / (hi - lo), 0, 1)
        a = np.isfinite(fc).all(-1)
        sh.image(np.dstack([np.nan_to_num(fc), a.astype(float)]))
        sh.lots()
        y = sh.legend_classes(sh._y, [("box", "#C0392B", "Vegetación verde (NIR alto)"), ("box", "#2E86C1", "Suelo / residuos"),
                                      ("box", th["nodata"], "Fuera del área volada")])
        tail(sh, y)
        with np.errstate(divide="ignore", invalid="ignore"):
            nd = (ms["NIR"] - ms["R"]) / (ms["NIR"] + ms["R"])
        finish(sh, num, "falso_color", [ms_src], (lot_groups(nd), "NDVI", "", 2))

    # ---------------------------------------------------------------- superficies
    dtm = D.get(f"dtm_{method}")
    if dtm is not None:
        num = next(counter)
        sh = new(num, "Modelo digital del terreno (MDT)", f"Superficie del suelo sin cultivo · MDT {method} · curvas de nivel cada 0,5 m")
        z = dtm
        lo, hi = np.nanpercentile(z, [1, 99])
        im = sh.image(z, cmap="terrain", vmin=lo - 0.3 * (hi - lo), vmax=hi + 0.1 * (hi - lo))
        sh.image(hillshade(z, D.gf.res), cmap="gray", alpha=0.35, vmin=0, vmax=1)
        zs = ndi.gaussian_filter(np.where(np.isfinite(z), z, np.nanmedian(z)), 10)
        zs[~np.isfinite(z)] = np.nan
        x0, x1, y0, y1 = D.extent
        X, Y = np.linspace(x0, x1, z.shape[1]), np.linspace(y1, y0, z.shape[0])
        lev = np.arange(np.floor(lo), np.ceil(hi) + 0.5, 0.5)
        major = [v for v in lev if abs(v - round(v)) < 1e-6]
        cs = sh.ax.contour(X, Y, zs, levels=lev, colors=th["fg"], linewidths=[0.9 if v in major else 0.4 for v in lev], alpha=0.7, zorder=3)
        sh.ax.clabel(cs, levels=major, fmt=lambda v: fmt_num(v), fontsize=6.5, inline=True)
        veil = (0.97, 0.97, 0.97, 0.62) if th["bg"] == "white" else (0.04, 0.07, 0.13, 0.62)
        out_l = np.zeros(z.shape + (4,))
        out_l[(D.lot_mask() == 0) & np.isfinite(z)] = veil
        sh.image(out_l)
        sh.lots()
        y = sh.legend_colorbar(sh._y, im, "Elevación elipsoidal (m)", extra=[("line", th["fg"], "Curva de nivel (índice cada 1 m)"),
                               ("box", "#F1F5F9" if th["bg"] == "white" else "#1E293B", "Fuera de lotes: no validado (casas y árboles interpolados)")])
        tail(sh, y)
        finish(sh, num, "mdt", [vuelo_may, ("Método", f"MDT {method}: MDS de mayo sin objetos ni vegetación, ajustado con suelo visible de sept.")],
               (lot_groups(z), "Elevación del terreno", "m", 2))

    dsm = D.get("dsm_crop")
    if dsm is not None:
        num = next(counter)
        sh = new(num, "Modelo digital de superficie (MDS)", "Superficie con cultivo, casas y árboles · 4 de septiembre de 2026")
        lo, hi = np.nanpercentile(dsm, [1, 99])
        im = sh.image(dsm, cmap="terrain", vmin=lo - 0.3 * (hi - lo), vmax=hi)
        sh.image(hillshade(dsm, D.gf.res), cmap="gray", alpha=0.45, vmin=0, vmax=1)
        sh.lots()
        y = sh.legend_colorbar(sh._y, im, "Elevación elipsoidal (m)")
        tail(sh, y)
        finish(sh, num, "mds", [vuelo_sep, ("Producto", "Nube densa ODM (42 M puntos) → MDS a 2,5 cm")],
               (lot_groups(dsm), "Elevación de la superficie", "m", 2))

    # ---------------------------------------------------------------- altura por píxel
    v_txt = ""
    val = cfg.out("validacion_cero.csv")
    if val.exists():
        import pandas as pd
        vt = pd.read_csv(val)
        r = vt[(vt.dtm == method) & (vt.conjunto == "reserva_auto_en_lotes")]
        if len(r):
            v_txt = f"RMSE del cero en suelo reservado {fmt_num(r.rmse.iloc[0] * 100, 1)} cm · sesgo {fmt_num(r.bias.iloc[0] * 100, 1)} cm"
    acc = [("Exactitud", v_txt)] if v_txt else []
    if chm is not None:
        vmax = float(np.ceil(np.nanpercentile(c, 99.5) * 2) / 2)
        num = next(counter)
        sh = new(num, "Altura del dosel (CHM)", f"Altura de planta = MDS sept. − MDT {method} · píxeles de cultivo > {fmt_num(minh, 2)} m")
        background(sh)
        im = sh.image(c, cmap=HEIGHT_CMAP, vmin=0, vmax=vmax)
        sh.lots()
        y = sh.legend_colorbar(sh._y, im, "Altura de planta (m)", ticks=np.arange(0, vmax + 0.01, 0.5),
                               extra=[("box", "#9CA3AF" if th["bg"] == "white" else "#334155", "Fondo: ortomosaico sept. en grises")])
        tail(sh, y)
        finish(sh, num, "altura_dosel", [vuelo_sep, vuelo_may] + acc, st_h)

        num = next(counter)
        sh = new(num, "Clases de altura del dosel", "Altura de planta por píxel agrupada en clases de 0,5 m")
        background(sh)
        bounds = [0, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0]
        cols = ["#3B0F70", "#2C7FB8", "#21B47E", "#C7E020", "#FDE725", "#FF8C42"]
        sh.image(c, cmap=ListedColormap(cols), norm=BoundaryNorm(bounds, 6))
        sh.lots()
        labs = ["< 1,0 m", "1,0 – 1,5 m", "1,5 – 2,0 m", "2,0 – 2,5 m", "2,5 – 3,0 m", "> 3,0 m"]
        px_ha = (D.g.res ** 2) / 1e4
        cnt = np.histogram(chm[np.isfinite(c)], bins=bounds)[0] if False else np.histogram(c[np.isfinite(c)], bins=bounds)[0]
        area = cnt * (D.gf.res ** 2) / 1e4
        items = [("box", cc, f"{l}   ({fmt_num(a_, 2)} ha · {fmt_num(n / cnt.sum() * 100, 0)} %)") for cc, l, a_, n in zip(cols, labs, area, cnt)]
        y = sh.legend_classes(sh._y, items, "Leyenda · altura de planta")
        tail(sh, y)
        finish(sh, num, "clases_altura", [vuelo_sep, vuelo_may] + acc, st_h)

    # ---------------------------------------------------------------- altura por unidad
    mp = cfg.out("metricas_parcelas.gpkg")
    if mp.exists():
        import geopandas as gpd
        m = gpd.read_file(mp)
        m = m[m["h_p95"].notna()]
        u = fmt_num(cfg["metrics"]["grid_unit_m"])
        unit_meta = ("Unidad", f"Celda de {u} × {u} m con ≥ {cfg['metrics']['min_pixels_unit']} píxeles de cultivo")
        bounds = [0, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0]
        cols = ["#3B0F70", "#2C7FB8", "#21B47E", "#C7E020", "#FDE725", "#FF8C42"]
        labs = ["< 1,0 m", "1,0 – 1,5 m", "1,5 – 2,0 m", "2,0 – 2,5 m", "2,5 – 3,0 m", "> 3,0 m"]
        for col, name, title, sub in (("h_p95", "p95_unidades", "Altura P95 por unidad de manejo", "Percentil 95: altura de las plantas más altas, robusta a valores extremos"),
                                      ("h_p90", "p90_unidades", "Altura P90 por unidad de manejo", "Percentil 90 de altura de planta"),
                                      ("h_p98", "p98_unidades", "Altura P98 por unidad de manejo", "Percentil 98: se acerca a la punta de la espiga"),
                                      ("h_median", "mediana_unidades", "Altura mediana por unidad de manejo", "Mediana (P50) de altura de planta"),
                                      ("h_mean", "media_unidades", "Altura media por unidad de manejo", "Media de altura de los píxeles de cultivo")):
            if col not in m.columns:
                continue
            num = next(counter)
            sh = new(num, title, f"{sub} · celdas de {u} m · {len(m)} unidades")
            background(sh)
            m.plot(ax=sh.ax, column=col, cmap=ListedColormap(cols), norm=BoundaryNorm(bounds, 6), edgecolor=th["bg"], lw=0.15, zorder=2)
            sh.lots()
            cnt = np.histogram(m[col], bins=bounds)[0]
            items = [("box", cc, f"{l}   ({n} unidades, {fmt_num(n / cnt.sum() * 100, 0)} %)") for cc, l, n in zip(cols, labs, cnt)]
            y = sh.legend_classes(sh._y, items, f"Leyenda · {title.split(' por')[0]}")
            tail(sh, y)
            finish(sh, num, name, [vuelo_sep, unit_meta] + acc, (lot_groups(units=m, col=col), title.split(" por")[0] + " (por unidad)", "m", 2))

        for col, name, title, sub, cmap, lab in (("h_std", "variabilidad_unidades", "Variabilidad de altura por unidad", "Desviación estándar de la altura dentro de cada celda", "magma_r", "Desviación estándar (m)"),
                                                 ("cobertura", "cobertura_unidades", "Cobertura del dosel por unidad", "Fracción de la celda con plantas > 0,20 m", "YlGn", "Cobertura (0–1)")):
            if col not in m.columns:
                continue
            num = next(counter)
            sh = new(num, title, f"{sub} · {len(m)} unidades")
            background(sh)
            vlo, vhi = np.nanpercentile(m[col], [2, 98])
            m.plot(ax=sh.ax, column=col, cmap=cmap, vmin=vlo, vmax=vhi, edgecolor=th["bg"], lw=0.15, zorder=2)
            sm = plt.cm.ScalarMappable(cmap=cmap, norm=plt.Normalize(vlo, vhi))
            sh.lots()
            y = sh.legend_colorbar(sh._y, sm, lab)
            tail(sh, y)
            finish(sh, num, name, [vuelo_sep, unit_meta], (lot_groups(units=m, col=col), lab.split(" (")[0] + " (por unidad)", "m" if col == "h_std" else "", 2))

    # ---------------------------------------------------------------- índices espectrales
    idx_defs = []
    if ms is not None:
        G_, R_, RE, NIR = ms["G"], ms["R"], ms["RE"], ms["NIR"]
        with np.errstate(divide="ignore", invalid="ignore"):
            idx_defs = [
                ("ndvi", "NDVI", "Índice de vegetación de diferencia normalizada (Rouse et al., 1974)", "(NIR − R) / (NIR + R)", (NIR - R_) / (NIR + R_)),
                ("ndre", "NDRE", "Índice de borde rojo normalizado (Barnes et al., 2000)", "(NIR − RE) / (NIR + RE)", (NIR - RE) / (NIR + RE)),
                ("gndvi", "GNDVI", "NDVI verde, sensible a la clorofila (Gitelson et al., 1996)", "(NIR − G) / (NIR + G)", (NIR - G_) / (NIR + G_)),
                ("savi", "SAVI", "Índice ajustado al suelo, L = 0,5 (Huete, 1988)", "1,5 (NIR − R) / (NIR + R + 0,5)", 1.5 * (NIR - R_) / (NIR + R_ + 0.5)),
                ("osavi", "OSAVI", "SAVI optimizado, L = 0,16 (Rondeaux et al., 1996)", "(NIR − R) / (NIR + R + 0,16)", (NIR - R_) / (NIR + R_ + 0.16)),
            ]
    rgb_s = D.rgb("ortho_crop")
    if rgb_s is not None:
        with np.errstate(divide="ignore", invalid="ignore"):
            tot = rgb_s.sum(-1)
            r_, g_, b_ = (rgb_s[..., i] / tot for i in range(3))
            idx_defs.append(("exg", "ExG", "Exceso de verde, imagen RGB (Woebbecke et al., 1995)", "2g − r − b (cromáticas)", 2 * g_ - r_ - b_))
    for n, lab, desc, formula, v in idx_defs:
        num = next(counter)
        sh = new(num, f"Índice {lab}", desc)
        background(sh)
        lo, hi = np.nanpercentile(v[np.isfinite(v)], [2, 98])
        im = sh.image(v, cmap="RdYlGn", vmin=lo, vmax=hi)
        sh.lots()
        med = np.nanmedian(v[zone]) if zone is not None else np.nanmedian(v)
        y = sh.legend_colorbar(sh._y, im, f"{lab} (adimensional) · mediana en lotes {fmt_num(med, 2)}")
        tail(sh, y)
        src = vuelo_sep if n == "exg" else ms_src
        extra = [("Fórmula", formula)]
        if n in ("savi", "osavi"):
            extra.append(("Nota", "Reflectancia aproximada: número digital / 32 768"))
        finish(sh, num, f"indice_{n}", [src] + extra, (lot_groups(v), lab, "", 3))

    # ---------------------------------------------------------------- suelo de validación
    tr, ho = D.get("ground_train", np.nanmax), D.get("ground_holdout", np.nanmax)
    if tr is not None and ho is not None:
        num = next(counter)
        sh = new(num, "Suelo usado para ajustar y validar el cero",
                 f"Suelo visible en sept.: ajuste del MDT y bloques de {fmt_num(cfg['validation']['holdout_block_m'])} m reservados")
        background(sh)
        lay = np.full(tr.shape, -1.0)
        lay[tr == 1] = 0
        lay[ho == 1] = 1
        lay = ndi.maximum_filter(lay, size=3)
        sh.image(np.where(lay >= 0, lay, np.nan), cmap=ListedColormap(["#0EA5E9", "#F97316"]), vmin=0, vmax=1)
        sh.lots()
        y = sh.legend_classes(sh._y, [("box", "#0EA5E9", "Suelo para ajustar el MDT (80 %)"),
                                      ("box", "#F97316", "Suelo reservado para validar (20 %)")])
        tail(sh, y)
        zero = np.where(ho == 1, D.get(f"chm_{method}", np.nanmedian) * 100, np.nan)
        finish(sh, num, "suelo_validacion", [vuelo_sep] + acc + [("Criterio", "NDVI < 0,25, mínimo local (3 m) y rugosidad < 4 cm")],
               (lot_groups(zero), "Altura sobre suelo reservado (debería ser 0)", "cm", 1))
    return made


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-root", default=None)
    ap.add_argument("--fig-res", type=float, default=0.10)
    ap.add_argument("--autor", default="jf-floresriera")
    ap.add_argument("--temas", nargs="+", default=["claro", "oscuro"])
    a = ap.parse_args()
    if a.data_root:
        os.environ["MAIZEH_DATA_ROOT"] = a.data_root
    cfg = load_config()
    plt.rcParams.update({"font.family": "DejaVu Sans"})
    D = Data(cfg, a.fig_res)
    x0, x1, y0, y1 = D.extent
    scale = next((s for s in SCALES if (y1 - y0) / s * 100 <= PAGE_H - 4.2 and (x1 - x0) / s * 100 <= PAGE_W - 22), SCALES[-1])
    print(f"extent {x1 - x0:.0f} × {y1 - y0:.0f} m · escala 1:{scale}")
    ref = ensure_ref(Path(cfg.out("x")).parent.parent / "data" / "ref")
    out = cfg.out("mapas", "x").parent
    out.mkdir(parents=True, exist_ok=True)
    for t in a.temas:
        th = THEMES[t]
        if t == "claro":
            with PdfPages(out / "atlas_mapas.pdf") as pdf:
                build(D, th, scale, ref, a.autor, out, "png", pdf)
        else:
            od = out / "oscuro"
            od.mkdir(exist_ok=True)
            build(D, th, scale, ref, a.autor, od, "jpg")


if __name__ == "__main__":
    main()
