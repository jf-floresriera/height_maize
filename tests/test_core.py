"""Pruebas con datos sintéticos (no requieren los rasters reales). Ejecutar: pytest -q"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from maizeh import chm, coreg, dtm, indices, stats, zonal  # noqa: E402
from maizeh.grid import block_reduce, make_grid  # noqa: E402

RES = 0.05


@pytest.fixture
def scene():
    """Terreno inclinado + casa de 3 m + 'maíz' de 2 m en hileras."""
    g = make_grid((1000, 2000, 1060, 2060), "EPSG:9377", RES)  # 60 x 60 m
    yy, xx = np.mgrid[0:g.height, 0:g.width] * RES
    terrain = (1080 + 0.02 * xx + 0.01 * yy).astype("float32")
    house = np.zeros(g.shape, bool)
    house[200:300, 200:300] = True                # 5 x 5 m
    crop = np.zeros(g.shape, bool)
    crop[600:1100, 100:1100] = (np.arange(1000) % 16 < 10)[None, :]   # hileras, suelo entre surcos
    return g, terrain, house, crop


def test_grid_snapping():
    g = make_grid((1000.013, 2000.02, 1010.04, 2005.0), "EPSG:9377", 0.05)
    assert g.transform.c / 0.05 == pytest.approx(round(g.transform.c / 0.05), abs=1e-6)
    assert g.width == 201 and g.height == 100


def test_indices():
    nir, red = np.array([0.5, 0.4]), np.array([0.1, 0.4])
    np.testing.assert_allclose(indices.ndvi(nir, red), [0.6667, 0.0], atol=1e-3)
    assert np.isnan(indices.ndvi(np.array([0.0]), np.array([0.0])))[0]


def test_dtm_a_removes_house(scene):
    g, terrain, house, _ = scene
    dem = terrain + 3.0 * house
    d, excl = dtm.dtm_from_bare_surface(dem, g, None, object_window_m=8, object_height_m=0.3, buffer_m=0.3)
    assert excl[250, 250]
    err = (d - terrain)[house]
    assert np.nanmax(np.abs(err)) < 0.05          # la casa quedó rellenada con el terreno


def test_dtm_b_and_chm(scene):
    g, terrain, _, crop = scene
    dsm = terrain + 2.0 * crop
    ground = indices.local_minimum_mask(dsm, RES, 3.0, 0.1)
    train, hold = dtm.split_holdout_blocks(ground, g, 4, 0.2, 1)
    assert hold.sum() > 0 and not (train & hold).any()
    d = dtm.dtm_from_ground_pixels(dsm, train, g, cell_m=1.0, min_pixels=5)
    c = chm.compute_chm(dsm, d)
    v = chm.zero_validation(c, hold, "B")
    assert abs(v["bias"]) < 0.02 and v["rmse"] < 0.05
    assert np.nanmedian(c[crop]) == pytest.approx(2.0, abs=0.05)


def test_coreg_offset(scene):
    g, terrain, _, _ = scene
    off = coreg.vertical_offset(terrain + 0.12, terrain, np.ones(g.shape, bool))
    assert off["offset"] == pytest.approx(0.12, abs=1e-4)


def test_zonal_percentiles(scene):
    g, terrain, _, crop = scene
    c = np.where(crop, 2.0, 0.0).astype("float32")
    units = zonal.grid_units(g, np.isfinite(c), 10.0)
    out = zonal.zonal_metrics(units, g, c, min_height=0.2, min_pixels=50)
    k = out["h_p95"].notna()
    assert k.any() and np.allclose(out.loc[k, "h_p95"], 2.0)


def test_block_reduce():
    a = np.arange(16, dtype="float32").reshape(4, 4)
    np.testing.assert_allclose(block_reduce(a, 2, np.nanmean), [[2.5, 4.5], [10.5, 12.5]])


def test_fit_metrics():
    obs = np.array([1.0, 1.5, 2.0, 2.5])
    m = stats.fit_metrics(obs, obs - 0.1)
    assert m["r2"] == pytest.approx(1.0) and m["bias"] == pytest.approx(-0.1)
