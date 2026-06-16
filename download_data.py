"""
Descarga del dataset MIMIC-IV Clinical Database Demo v2.2 (PhysioNet).

Este subconjunto es de ACCESO PUBLICO y NO requiere credenciales. El script
descarga el archivo ZIP oficial y lo descomprime en PreSignal/data/raw/.

Uso:
    python download_data.py

Si los datos ya existen, no se vuelven a descargar (idempotente).
"""

import sys
import zipfile
from pathlib import Path

import requests

from src.utils import PROJECT_ROOT, get_logger

log = get_logger()

URL = ("https://physionet.org/static/published-projects/mimic-iv-demo/"
       "mimic-iv-clinical-database-demo-2.2.zip")
RAW_DIR = PROJECT_ROOT / "data" / "raw"
EXTRACTED_DIR = RAW_DIR / "mimic-iv-clinical-database-demo-2.2"


def main() -> int:
    if (EXTRACTED_DIR / "hosp" / "admissions.csv.gz").exists():
        log.info("El dataset ya esta presente en %s. Nada que hacer.", EXTRACTED_DIR)
        return 0

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    zip_path = RAW_DIR / "mimic-iv-demo.zip"

    log.info("Descargando MIMIC-IV Demo (~15 MB) desde PhysioNet...")
    with requests.get(URL, stream=True, timeout=180) as resp:
        resp.raise_for_status()
        with open(zip_path, "wb") as fh:
            for chunk in resp.iter_content(chunk_size=1 << 16):
                fh.write(chunk)
    log.info("Descarga completa: %.1f MB", zip_path.stat().st_size / 1e6)

    log.info("Descomprimiendo...")
    with zipfile.ZipFile(zip_path) as zf:
        zf.extractall(RAW_DIR)
    log.info("Datos listos en %s", EXTRACTED_DIR)
    return 0


if __name__ == "__main__":
    sys.exit(main())
