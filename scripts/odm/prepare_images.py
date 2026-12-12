#!/usr/bin/env python
"""Copia solo las fotos RGB (*_D.JPG) de una carpeta de vuelo DJI a <proyecto>/images y reporta
el estado RTK (MRK: Q=50 fijo, 16 flotante, 1 single) para verificar la calidad de posicionamiento.

Uso:
    python scripts/odm/prepare_images.py DJI_202609041144_047_Lorenza E:/odm_projects/sept_047
"""
import shutil
import sys
from collections import Counter
from pathlib import Path


def main(src, project):
    src, project = Path(src), Path(project)
    img = project / "images"
    img.mkdir(parents=True, exist_ok=True)
    n = 0
    for f in sorted(src.glob("*_D.JPG")):
        d = img / f.name
        if not d.exists() or d.stat().st_size != f.stat().st_size:
            shutil.copy2(f, d)
        n += 1
    print(f"{n} fotos RGB en {img}")
    for mrk in src.glob("*_Timestamp.MRK"):
        q = Counter(line.split()[-1] for line in mrk.read_text().splitlines() if line.strip())
        print(f"RTK {mrk.name}: {dict(q)}  (50,Q = fijo)")


if __name__ == "__main__":
    main(*sys.argv[1:3])
