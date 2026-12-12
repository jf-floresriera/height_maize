#!/usr/bin/env python
"""Ejecuta el pipeline completo o pasos sueltos.

Ejemplos:
    python scripts/run_pipeline.py                         # todos los pasos
    python scripts/run_pipeline.py --steps grid prepare dtm_a
    python scripts/run_pipeline.py --data-root /content/data --steps chm zonal stats
"""
import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from maizeh.config import load_config  # noqa: E402
from maizeh.pipeline import ALL_STEPS, run  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=None, help="ruta a project.yaml")
    ap.add_argument("--data-root", default=None, help="carpeta de datos (sobrescribe data_root)")
    ap.add_argument("--steps", nargs="+", default=ALL_STEPS, choices=ALL_STEPS)
    a = ap.parse_args()
    if a.data_root:
        os.environ["MAIZEH_DATA_ROOT"] = a.data_root
    cfg = load_config(a.config)
    print(f"data_root = {cfg.data_root}\noutputs   = {cfg.out_dir}")
    run(cfg, a.steps)


if __name__ == "__main__":
    main()
