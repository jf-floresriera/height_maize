"""Orquestación del pipeline. Cada paso lee/escribe en `outputs/` para poder reanudar.

Pasos (en orden):
  grid      define la grilla común (EPSG:9377, 5 cm) sobre el AOI
  prepare   alinea DEM de mayo, ExG de mayo, índices multiespectrales y el MDS de septiembre
  dtm_a     MDT A desde el vuelo sin cultivo
  roads     perfiles de caminos (si hay vector/caminos.gpkg)
  ground    candidatos a suelo en septiembre + división entrenamiento / reserva
  coreg     sesgo vertical MDS_sept vs MDT_A en zonas estables
  dtm_b     MDT B desde suelo visible en septiembre
  dtm_a2    MDT A ajustado con el suelo visible en septiembre (recomendado)
  dtm_c     MDT C desde la nube de puntos (CSF o clase 2)
  chm       CHM por cada MDT + validación del cero
  zonal     métricas por parcela (o celdas automáticas)
  stats     correlaciones con índices y con datos de campo
"""
from __future__ import annotations

import time
from pathlib import Path

import numpy as np
import pandas as pd

from . import chm as chm_mod
from . import coreg, dtm, grid as gridmod, indices, roads, stats, zonal
from .config import Config
from .grid import Grid
from .io import load_json, read_raster, save_json, write_raster

ALL_STEPS = ["grid", "prepare", "dtm_a", "roads", "ground", "coreg", "dtm_b", "dtm_a2", "dtm_c", "chm", "zonal", "stats"]


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def _grid(cfg: Config) -> Grid:
    return Grid.from_dict(load_json(cfg.out("grid.json")))


def _r(cfg, name):
    p = cfg.out("aligned", f"{name}.tif")
    return read_raster(p) if p.exists() else None


def _w(cfg, name, arr, g, **tags):
    return write_raster(cfg.out("aligned", f"{name}.tif"), arr, g, tags=tags or None)


def field_zone(cfg, g):
    """Zona de lotes = suelo desnudo observado en el vuelo sin cultivo (no excluido del MDT A),
    erosionada 1 m para evitar bordes. Fuera de ella (casas, pasto, árboles) el MDT es interpolado."""
    from scipy import ndimage as ndi
    ex = _r(cfg, "dtm_A_excluded")
    if ex is None:
        return None
    z = ex == 0
    z = ndi.binary_opening(z, structure=np.ones((3, 3), bool), iterations=int(round(1.0 / g.res)))
    z = ndi.binary_erosion(z, structure=np.ones((3, 3), bool), iterations=int(round(1.0 / g.res)))
    dsm = _r(cfg, "dsm_crop")
    if dsm is not None:
        z &= np.isfinite(dsm)
    # solo bloques grandes y continuos (los lotes); descarta calles, patios y bordes del mosaico
    min_area = cfg["metrics"].get("field_min_area_m2", 3000.0)
    lab, n = ndi.label(z)
    if n:
        area = np.bincount(lab.ravel()) * g.res ** 2
        keep = area >= min_area
        keep[0] = False
        z = keep[lab]
    return z


def _wmask(cfg, name, m, g):
    return write_raster(cfg.out("aligned", f"{name}.tif"), m.astype("uint8"), g, nodata=255, dtype="uint8")


# ---------------------------------------------------------------- pasos
def step_grid(cfg: Config):
    crs, res = cfg["project"]["crs"], float(cfg["project"]["res"])
    aoi = cfg.project_path("aoi")
    if aoi and aoi.exists():
        import geopandas as gpd
        b = gpd.read_file(aoi).to_crs(crs).total_bounds
        log(f"AOI desde {aoi.name}")
    else:
        bs = [gridmod.raster_bounds_in(cfg.input(k), crs) for k in ("ms_ortho", "dem_bare") if cfg.has(k)]
        b = gridmod.intersect(*bs)
        log("AOI = intersección de footprints (ms_ortho, dem_bare)")
    g = gridmod.make_grid(b, crs, res)
    save_json(cfg.out("grid.json"), g.to_dict())
    log(f"Grilla {g.width} x {g.height} px  ({g.width*res:.0f} x {g.height*res:.0f} m)  {crs}  {res} m")
    return g


def step_prepare(cfg: Config):
    g = _grid(cfg)
    R = cfg["rasters"]
    if cfg.has("dem_bare"):
        log("DEM de mayo -> grilla (bilinear)")
        _w(cfg, "dem_bare", gridmod.warp_to_grid(cfg.input("dem_bare"), g, 1, "bilinear"), g)
    if cfg.has("rgb_bare"):
        log("RGB de mayo -> grilla (average) -> ExG")
        rr = R["rgb_bare"]
        rgb = gridmod.warp_to_grid(cfg.input("rgb_bare"), g, [rr["bands"][k] for k in "RGB"], "average",
                                   alpha_band=rr.get("alpha"))
        _w(cfg, "exg_bare", indices.exg(*rgb), g)
        del rgb
    if cfg.has("ms_ortho"):
        log("Multiespectral -> grilla (average) -> NDVI, NDRE, GNDVI")
        mr = R["ms_ortho"]
        names = list(mr["bands"].keys())
        arr = gridmod.warp_to_grid(cfg.input("ms_ortho"), g, [mr["bands"][k] for k in names], "average",
                                   src_nodata=mr.get("fill_value"), alpha_band=mr.get("alpha"))
        bands = dict(zip(names, arr))
        for k, v in indices.compute_indices(bands, cfg["metrics"]["indices"]).items():
            _w(cfg, k.lower(), v, g)
        del arr, bands
    for key, name in (("dsm_crop", "dsm_crop"), ("dtm_odm", "dtm_odm")):
        if cfg.has(key):
            log(f"{key} -> grilla (bilinear)")
            _w(cfg, name, gridmod.warp_to_grid(cfg.input(key), g, 1, "bilinear"), g)
        else:
            log(f"(sin {key}: {cfg.input(key)})")


def step_dtm_a(cfg: Config):
    g = _grid(cfg)
    dem, exg = _r(cfg, "dem_bare"), _r(cfg, "exg_bare")
    if dem is None:
        raise FileNotFoundError("Falta aligned/dem_bare.tif: corra el paso prepare")
    p = cfg["dtm"]["bare"]
    log("MDT A: enmascarando objetos y vegetación del vuelo sin cultivo")
    d, excl = dtm.dtm_from_bare_surface(dem, g, exg, p["exg_max"], p["object_window_m"], p["object_height_m"],
                                        p["buffer_m"], p["coarse_res_m"], p["smooth_sigma_m"],
                                        min_patch_m=p.get("min_patch_m", 0.5))
    _w(cfg, "dtm_A", d, g, method="A vuelo sin cultivo")
    _wmask(cfg, "dtm_A_excluded", excl, g)
    log(f"MDT A listo. Excluido {100*excl[np.isfinite(dem)].mean():.1f} % del área")


def step_ground(cfg: Config):
    g = _grid(cfg)
    dsm = _r(cfg, "dsm_crop")
    if dsm is None:
        log("Sin MDS de septiembre: se omite ground")
        return
    p, v = cfg["dtm"]["ground"], cfg["validation"]
    ndvi = _r(cfg, "ndvi")
    excl = None
    rpath = cfg.out("roads_summary.csv")
    if cfg.has("roads") and rpath.exists():
        import geopandas as gpd
        s = pd.read_csv(rpath)
        bad = s.loc[s["exclude"], "line_id"].tolist()
        if bad:
            lines = gpd.read_file(cfg.input("roads"))
            lines = lines.iloc[[i for i in range(len(lines)) if i in bad]]
            excl = gridmod.rasterize_vector(lines, g, lines_buffer=cfg["roads"]["half_width_m"] + 0.5).astype(bool)
            log(f"Excluyendo {len(bad)} caminos con desnivel del suelo de MDT B")
    gm = indices.ground_candidates(dsm, g.res, ndvi, p["ndvi_max"], p["local_min_window_m"], p["local_min_tol_m"], excl,
                                   p.get("max_roughness_m"), p.get("roughness_window_m", 1.0))
    if cfg.has("validation"):
        user = gridmod.rasterize_vector(cfg.input("validation"), g).astype(bool)
        gm &= ~user   # los parches del usuario NUNCA entran al MDT
        _wmask(cfg, "valid_user", user, g)
    train, hold = dtm.split_holdout_blocks(gm, g, v["holdout_block_m"], v["holdout_fraction"], v["seed"])
    _wmask(cfg, "ground_train", train, g)
    _wmask(cfg, "ground_holdout", hold, g)
    log(f"Suelo candidato: {gm.sum():,} px ({100*gm[np.isfinite(dsm)].mean():.1f} %); reserva {hold.sum():,} px")


def step_roads(cfg: Config):
    if not cfg.has("roads"):
        log("Sin vector/caminos.gpkg: se omite el diagnóstico de caminos")
        return
    import geopandas as gpd
    g = _grid(cfg)
    lines = gpd.read_file(cfg.input("roads"))
    lines["line_id"] = range(len(lines))
    ras = {k: a for k in ("dsm_crop", "dtm_A", "dem_bare") if (a := _r(cfg, k)) is not None}
    pr = cfg["roads"]
    table, prof = roads.road_profiles(lines, ras, g, pr["half_width_m"], pr["gap_m"], pr["outer_m"], pr["step_m"], "line_id")
    table.to_csv(cfg.out("roads_transects.csv"), index=False)
    ref = "dsm_crop" if "dsm_crop" in ras else "dem_bare"
    summ = roads.road_bias_summary(table, ref, pr["bias_tol_m"])
    summ.to_csv(cfg.out("roads_summary.csv"), index=False)
    roads.plot_profiles(prof, pr["half_width_m"], cfg.out("figs", "perfiles_caminos.png"))
    log("Caminos:\n" + summ.to_string(index=False))


def step_coreg(cfg: Config):
    g = _grid(cfg)
    dsm, dtm_a = _r(cfg, "dsm_crop"), _r(cfg, "dtm_A")
    if dsm is None or dtm_a is None:
        log("Sin MDS de septiembre o sin MDT A: se omite coreg")
        return
    if cfg.has("stable"):
        stable = gridmod.rasterize_vector(cfg.input("stable"), g).astype(bool)
        src = "zonas_estables.gpkg"
    elif cfg["coreg"]["auto_stable_if_missing"]:
        gm = _r(cfg, "ground_train")
        exA = _r(cfg, "dtm_A_excluded")
        stable = (gm == 1) & (exA == 0)
        src = "auto: suelo en septiembre y en mayo"
    else:
        stable = None
    res = dict(source=src if stable is not None else "ninguna", offset=0.0)
    if stable is not None:
        res.update(coreg.vertical_offset(dsm, dtm_a, stable))
        try:
            res["horizontal"] = coreg.horizontal_shift(dsm, dtm_a, g.res, stable)
        except Exception as e:  # diagnóstico opcional
            res["horizontal"] = f"no calculado: {e}"
    res["applied"] = bool(cfg["coreg"]["apply_vertical"])
    save_json(cfg.out("coreg.json"), res)
    log(f"Corregistro ({res['source']}): sesgo vertical {res.get('offset', 0):+.3f} m, NMAD {res.get('nmad', float('nan')):.3f} m, n={res.get('n', 0):,}")


def step_dtm_b(cfg: Config):
    g = _grid(cfg)
    dsm, train = _r(cfg, "dsm_crop"), _r(cfg, "ground_train")
    if dsm is None or train is None:
        log("Sin MDS/suelo de septiembre: se omite MDT B")
        return
    p = cfg["dtm"]["ground"]
    d = dtm.dtm_from_ground_pixels(dsm, train == 1, g, p["cell_m"], p["min_pixels_cell"], p["stat"])
    _w(cfg, "dtm_B", d, g, method="B suelo visible")
    log("MDT B listo")


def step_dtm_a2(cfg: Config):
    g = _grid(cfg)
    dsm, dA, train = _r(cfg, "dsm_crop"), _r(cfg, "dtm_A"), _r(cfg, "ground_train")
    if dsm is None or dA is None or train is None:
        log("Faltan MDS, MDT A o suelo: se omite MDT A2")
        return
    p = cfg["dtm"].get("refine", {})
    fz = field_zone(cfg, g)
    gm = (train == 1) & (fz if (fz is not None and p.get("only_field_zone", True)) else True)
    d, surf = dtm.refine_with_ground(dA, dsm, gm, g, p.get("cell_m", 10.0), p.get("min_pixels", 200),
                                     p.get("max_dist_m", 80.0), p.get("clip_m", 0.15))
    _w(cfg, "dtm_A2", d, g, method="A2 = A + residuo suave del suelo visible")
    _w(cfg, "dtm_A2_ajuste", surf, g)
    log(f"MDT A2 listo. Ajuste aplicado: mediana {np.nanmedian(surf)*100:+.1f} cm, P5-P95 "
        f"{np.nanpercentile(surf,5)*100:+.1f} a {np.nanpercentile(surf,95)*100:+.1f} cm")


def step_dtm_c(cfg: Config):
    if not cfg.has("pointcloud"):
        log("Sin nube de puntos: se omite MDT C")
        return
    g = _grid(cfg)
    p = cfg["dtm"]["pointcloud"]
    use_csf = p["use_csf"]
    if use_csf:
        try:
            import CSF  # noqa: F401
        except ImportError:
            log("CSF no instalado (pip install cloth-simulation-filter): se usa clase 2 (SMRF de ODM)")
            use_csf = False
    d = dtm.dtm_from_pointcloud(cfg.input("pointcloud"), g, use_csf, p.get("crs"), p["cell_m"],
                                cloth_resolution=p["csf_cloth_resolution"], rigidness=p["csf_rigidness"],
                                class_threshold=p["csf_class_threshold"]) if use_csf else \
        dtm.dtm_from_pointcloud(cfg.input("pointcloud"), g, False, p.get("crs"), p["cell_m"])
    _w(cfg, "dtm_C", d, g, method="C nube de puntos " + ("CSF" if use_csf else "clase 2"))
    log("MDT C listo")


def step_chm(cfg: Config):
    g = _grid(cfg)
    dsm = _r(cfg, "dsm_crop")
    if dsm is None:
        log("Sin MDS de septiembre: no se puede calcular el CHM")
        return
    off = 0.0
    cj = cfg.out("coreg.json")
    if cj.exists() and cfg["coreg"]["apply_vertical"]:
        off = float(load_json(cj).get("offset", 0.0))
    chms = {}
    for name in ("A", "A2", "B", "C", "odm"):
        d = _r(cfg, f"dtm_{name}")
        if d is None:
            continue
        o = off if name == "A" else 0.0      # B, C y ODM salen del mismo vuelo que el MDS
        c = chm_mod.compute_chm(dsm, d, o)
        _w(cfg, f"chm_{name}", c, g, dtm=name, vertical_offset=o)
        chms[name] = c
    masks = {}
    for nm, fn in (("reserva_auto", "ground_holdout"), ("parches_usuario", "valid_user"), ("suelo_sept_todo", "ground_train")):
        m = _r(cfg, fn)
        if m is not None:
            masks[nm] = m == 1
    fz = field_zone(cfg, g)
    if fz is not None:
        _wmask(cfg, "zona_lotes", fz, g)
        for nm in list(masks):
            masks[nm + "_en_lotes"] = masks[nm] & fz
    if masks:
        t = chm_mod.validation_table(chms, masks, cfg["validation"]["target_rmse_m"])
        t.to_csv(cfg.out("validacion_cero.csv"), index=False)
        log("Validación del cero (m):\n" + t.round(4).to_string(index=False))
        log("Nota: 'suelo_sept_todo' NO es independiente para el MDT B (lo usó para interpolar).")
        log("Nota: MDT C y ODM salen de la misma nube que el MDS: sobre suelo desnudo coinciden por construcción.")


def step_zonal(cfg: Config):
    g = _grid(cfg)
    method = cfg["dtm"]["method"]
    c = _r(cfg, f"chm_{method}")
    if c is None:
        log(f"Sin chm_{method}: se omite zonal")
        return
    m = cfg["metrics"]
    if cfg.has("plots"):
        import geopandas as gpd
        units = gpd.read_file(cfg.input("plots"))
        if "plot_id" not in units.columns:
            units["plot_id"] = [f"P{i+1:03d}" for i in range(len(units))]
    fz = field_zone(cfg, g) if m.get("only_field_zone", True) else None
    if not cfg.has("plots"):
        base = np.isfinite(c) & (fz if fz is not None else True)
        units = zonal.grid_units(g, base, m["grid_unit_m"])
        log(f"Sin parcelas.gpkg: {len(units)} celdas automáticas de {m['grid_unit_m']} m (zona de lotes)")
    extra = {k: a for k in m["indices"] if (a := _r(cfg, k.lower())) is not None}
    out = zonal.zonal_metrics(units, g, c, fz, extra, m["percentiles"], m["crop_min_height_m"], m["min_pixels_unit"],
                              max_height=m.get("crop_max_height_m"))
    out.to_file(cfg.out("metricas_parcelas.gpkg"), driver="GPKG")
    out.drop(columns="geometry").to_csv(cfg.out("metricas_parcelas.csv"), index=False)
    hc = [x for x in out.columns if x.startswith("h_")]
    log(f"Métricas para {out['h_mean'].notna().sum()} unidades. Resumen:\n" + out[hc].describe().round(3).to_string())


def step_stats(cfg: Config):
    p = cfg.out("metricas_parcelas.csv")
    if not p.exists():
        log("Sin métricas: se omite stats")
        return
    df = pd.read_csv(p)
    hc = [c for c in df.columns if c.startswith("h_")]
    ic = [c for c in df.columns if c.endswith("_mean") and not c.startswith("h_")]
    corr = stats.correlation_table(df, hc, ic)
    corr.to_csv(cfg.out("correlacion_altura_indices.csv"), index=False)
    log("Correlación altura vs índices (top 10):\n" + corr.head(10).round(3).to_string(index=False))
    figs = cfg.out("figs", "x").parent
    if len(corr):
        best = corr.iloc[0]
        stats.scatter(df, best["altura"], best["indice"], figs / "altura_vs_indice.png")
    if cfg.has("field"):
        f = cfg.input("field")
        field = pd.read_excel(f) if f.suffix.lower() in (".xlsx", ".xls") else pd.read_csv(f)
        tab, merged = stats.compare_with_field(df, field)
        tab.to_csv(cfg.out("ajuste_campo.csv"), index=False)
        log("Ajuste CHM vs campo:\n" + tab.round(3).to_string(index=False))
        b = tab.iloc[0]["metrica"]
        stats.scatter(merged, "altura_campo_m", b, figs / "chm_vs_campo.png", one_to_one=True)
    else:
        log("Sin datos de campo (field/alturas_campo.csv)")


STEP_FUNCS = {
    "grid": step_grid, "prepare": step_prepare, "dtm_a": step_dtm_a, "ground": step_ground,
    "roads": step_roads, "coreg": step_coreg, "dtm_b": step_dtm_b, "dtm_c": step_dtm_c,
    "dtm_a2": step_dtm_a2, "chm": step_chm, "zonal": step_zonal, "stats": step_stats,
}


def run(cfg: Config, steps=None):
    steps = steps or ALL_STEPS
    for s in steps:
        t = time.time()
        log(f"==== paso {s} ====")
        STEP_FUNCS[s](cfg)
        log(f"---- {s} en {time.time()-t:.0f}s")
