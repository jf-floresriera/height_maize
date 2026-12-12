"""Carga de configuración y resolución de rutas portables (Windows, Linux, Colab)."""
from __future__ import annotations

import copy
import os
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG = REPO_ROOT / "config" / "project.yaml"


def in_colab() -> bool:
    try:
        import google.colab  # noqa: F401
        return True
    except ImportError:
        return False


class Config(dict):
    """dict con utilidades de rutas. Acceso: cfg['dtm']['bare']['exg_max']."""

    @property
    def data_root(self) -> Path:
        root = os.environ.get("MAIZEH_DATA_ROOT") or self.get("data_root", ".")
        p = Path(root).expanduser()
        return p if p.is_absolute() else (REPO_ROOT / p).resolve()

    @property
    def out_dir(self) -> Path:
        o = Path(os.environ.get("MAIZEH_OUTPUTS") or self.get("outputs", "outputs"))
        o = o if o.is_absolute() else self.data_root / o
        o.mkdir(parents=True, exist_ok=True)
        return o

    def input(self, key: str) -> Path | None:
        """Ruta absoluta de un insumo declarado en `inputs` (None si no está declarado)."""
        rel = self.get("inputs", {}).get(key)
        if not rel:
            return None
        p = Path(rel)
        return p if p.is_absolute() else self.data_root / p

    def has(self, key: str) -> bool:
        p = self.input(key)
        return p is not None and p.exists()

    def out(self, *parts: str) -> Path:
        p = self.out_dir.joinpath(*parts)
        p.parent.mkdir(parents=True, exist_ok=True)
        return p

    def project_path(self, key: str) -> Path | None:
        rel = self["project"].get(key)
        if not rel:
            return None
        p = Path(rel)
        return p if p.is_absolute() else self.data_root / p


def _deep_update(base: dict, upd: dict) -> dict:
    for k, v in upd.items():
        if isinstance(v, dict) and isinstance(base.get(k), dict):
            _deep_update(base[k], v)
        else:
            base[k] = v
    return base


def load_config(path: str | os.PathLike | None = None, **overrides) -> Config:
    """Carga project.yaml. `overrides` permite sobrescribir claves anidadas:
    load_config(dtm={'method': 'B'})."""
    path = Path(path) if path else DEFAULT_CONFIG
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    data = _deep_update(copy.deepcopy(data), overrides)
    return Config(data)
