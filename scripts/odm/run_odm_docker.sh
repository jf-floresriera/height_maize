#!/usr/bin/env bash
# Fotogrametría con OpenDroneMap en Docker (Linux / macOS / Windows con Docker Desktop + WSL2).
# Uso:  bash scripts/odm/run_odm_docker.sh /ruta/odm_projects sept_047
#   /ruta/odm_projects/sept_047/images/  <- solo las fotos RGB (*_D.JPG)
set -euo pipefail
BASE="${1:?carpeta base de proyectos}"
NAME="${2:?nombre del proyecto}"
docker run --rm -v "${BASE}:/datasets" opendronemap/odm \
  --project-path /datasets "${NAME}" \
  --dsm --dtm \
  --pc-quality high --feature-quality high \
  --dem-resolution 2.5 --orthophoto-resolution 1.5 \
  --smrf-threshold 0.25 --smrf-window 15
