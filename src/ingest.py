"""
Etapa 1 - INGESTA (ingest)

Carga las tablas relevantes del subconjunto MIMIC-IV Clinical Database Demo v2.2
desde los archivos CSV comprimidos (.csv.gz) y las expone como DataFrames de pandas
con los tipos de datos correctos (fechas parseadas, codigos ICD como texto para
preservar ceros a la izquierda).

Tablas cargadas:
  - patients            : datos demograficos (1 fila por paciente)
  - admissions          : episodios de hospitalizacion (admittime, dischtime, ...)
  - diagnoses_icd       : diagnosticos codificados (ICD-9/10) por admision
  - d_icd_diagnoses     : diccionario de descripciones de codigos ICD
  - labevents           : resultados de laboratorio con marca temporal (charttime)
  - d_labitems          : diccionario de etiquetas de pruebas de laboratorio
  - microbiologyevents  : cultivos y pruebas microbiologicas
  - omr                 : registro medico ambulatorio (peso, IMC, presion arterial)
"""

from dataclasses import dataclass

import pandas as pd

from .utils import get_logger, raw_path

log = get_logger()


@dataclass
class RawData:
    """Contenedor de las tablas crudas de MIMIC-IV Demo."""
    patients: pd.DataFrame
    admissions: pd.DataFrame
    diagnoses: pd.DataFrame
    d_icd: pd.DataFrame
    labevents: pd.DataFrame
    d_labitems: pd.DataFrame
    micro: pd.DataFrame
    omr: pd.DataFrame


def _read(config, rel, **kwargs):
    path = raw_path(config, rel)
    if not path.exists():
        raise FileNotFoundError(
            f"No se encontro {path}. Ejecute la descarga del dataset MIMIC-IV Demo "
            f"(ver README.md, seccion 'Reproduccion')."
        )
    return pd.read_csv(path, **kwargs)


def run(config: dict) -> RawData:
    """Carga todas las tablas necesarias y devuelve un objeto RawData."""
    log.info("== Etapa 1/5: INGESTA de datos MIMIC-IV Demo ==")

    patients = _read(config, "hosp/patients.csv.gz")
    admissions = _read(
        config, "hosp/admissions.csv.gz",
        parse_dates=["admittime", "dischtime", "deathtime", "edregtime", "edouttime"],
    )
    diagnoses = _read(
        config, "hosp/diagnoses_icd.csv.gz",
        dtype={"icd_code": str, "icd_version": int},
    )
    d_icd = _read(config, "hosp/d_icd_diagnoses.csv.gz", dtype={"icd_code": str})
    labevents = _read(
        config, "hosp/labevents.csv.gz",
        parse_dates=["charttime", "storetime"],
        dtype={"value": str, "flag": str},
    )
    d_labitems = _read(config, "hosp/d_labitems.csv.gz")
    micro = _read(
        config, "hosp/microbiologyevents.csv.gz",
        parse_dates=["chartdate", "charttime"],
        dtype={"org_name": str, "spec_type_desc": str, "test_name": str,
               "interpretation": str},
    )
    omr = _read(config, "hosp/omr.csv.gz", parse_dates=["chartdate"],
                dtype={"result_value": str})

    log.info("  patients          : %5d filas", len(patients))
    log.info("  admissions        : %5d filas (%d pacientes)",
             len(admissions), admissions.subject_id.nunique())
    log.info("  diagnoses_icd     : %5d filas", len(diagnoses))
    log.info("  labevents         : %5d filas", len(labevents))
    log.info("  microbiologyevents: %5d filas", len(micro))
    log.info("  omr               : %5d filas", len(omr))

    return RawData(
        patients=patients, admissions=admissions, diagnoses=diagnoses,
        d_icd=d_icd, labevents=labevents, d_labitems=d_labitems,
        micro=micro, omr=omr,
    )
