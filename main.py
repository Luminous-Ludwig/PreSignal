"""
PreSignal - Pipeline de descubrimiento de senales clinicas pre-diagnosticas
===========================================================================

Orquestador end-to-end. Ejecuta las cuatro etapas en orden:

    1. INGESTA        (src/ingest.py)      - carga MIMIC-IV Demo
    2. PREPROCESO     (src/preprocess.py)  - cohortes + extraccion de senales (PLN)
    3. ANALISIS       (src/analyze.py)     - senales pre-diagnosticas + lead time
    4. REPORTE        (src/report.py)      - figuras, tablas y documentos
    5. MODELO         (src/model.py)       - prediccion ML + validacion cruzada

Uso:
    python main.py

Salidas (en PreSignal/outputs/):
    figures/   tables/   reporte_final.md   methodology.md
"""

import sys
import time

from src import analyze, ingest, model, preprocess, report
from src.utils import ensure_dirs, get_logger, load_config

log = get_logger()


def main() -> int:
    t0 = time.time()
    log.info("############################################################")
    log.info("#  PreSignal - Descubrimiento de senales pre-diagnosticas  #")
    log.info("############################################################")

    config = load_config()
    ensure_dirs(config)

    raw = ingest.run(config)
    processed = preprocess.run(raw, config)
    result = analyze.run(processed, raw, config)
    summary = report.run(result, processed, config)
    model.run(processed, raw, result, config)

    elapsed = time.time() - t0
    log.info("============================================================")
    log.info("PIPELINE COMPLETADO en %.1f s", elapsed)
    log.info("  Figuras generadas : %d (descriptivas) + ROC/importancia (ML)",
             summary["n_figures"])
    log.info("  Reporte descriptivo: %s", summary["report"])
    log.info("  Reporte del modelo : PreSignal/outputs/modelo_reporte.md")
    log.info("  Metodologia        : %s", summary["methodology"])
    log.info("  Tablas             : PreSignal/outputs/tables/")
    log.info("============================================================")
    return 0


if __name__ == "__main__":
    sys.exit(main())
