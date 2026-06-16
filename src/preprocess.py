"""
Etapa 2 - PREPROCESAMIENTO (preprocess)

Realiza tres tareas:

  (A) DEFINICION DE COHORTES
      Para cada condicion objetivo (sepsis, LRA, DM2) identifica el "ancla
      diagnostica": la admision mas temprana cuyo conjunto de diagnosticos ICD
      contiene un codigo de la condicion. La fecha de admision (admittime) de esa
      admision indice marca el momento del diagnostico formal.

  (B) EXTRACCION DE SENALES MEDIANTE PLN (lexico clinico)
      Convierte los eventos estructurados (laboratorio, microbiologia, OMR) en
      "senales clinicas" canonicas. Para cada evento:
        1. Se determina si es ANORMAL (laboratorio: valor fuera del rango de
           referencia; OMR: umbrales configurables; microbiologia: aislamiento
           de microorganismo).
        2. Se aplica el lexico de regex sobre el texto clinico (etiqueta de la
           prueba, tipo de muestra) para asignar el/los concepto(s) clinico(s).

  (C) CONSOLIDACION
      Produce una tabla unica `signal_events` con una fila por (paciente, senal,
      marca temporal), que la etapa de analisis cruzara con las ventanas
      pre-diagnosticas.
"""

from dataclasses import dataclass
from typing import Dict

import numpy as np
import pandas as pd

from .ingest import RawData
from .lexicon import concepts_for_source
from .utils import get_logger, processed_path

log = get_logger()


@dataclass
class ProcessedData:
    cohorts: Dict[str, pd.DataFrame]   # condicion -> [subject_id, anchor_time, index_hadm_id]
    signal_events: pd.DataFrame        # [subject_id, concept_id, source, charttime, detail]


# ---------------------------------------------------------------------------
# (A) Cohortes
# ---------------------------------------------------------------------------
def _code_matches(code: str, version: int, icd9_prefixes, icd10_prefixes) -> bool:
    prefixes = icd9_prefixes if version == 9 else icd10_prefixes
    return any(code.startswith(p) for p in prefixes)


def build_cohorts(raw: RawData, config: dict) -> Dict[str, pd.DataFrame]:
    """Construye la cohorte (con ancla diagnostica) de cada condicion."""
    admit = raw.admissions[["hadm_id", "admittime"]].dropna(subset=["admittime"])
    diag = raw.diagnoses.merge(admit, on="hadm_id", how="inner")

    cohorts = {}
    for cond, spec in config["conditions"].items():
        mask = diag.apply(
            lambda r: _code_matches(str(r.icd_code), int(r.icd_version),
                                    spec["icd9_prefixes"], spec["icd10_prefixes"]),
            axis=1,
        )
        sub = diag[mask]
        # Admision indice = la mas temprana que codifica la condicion.
        idx = (sub.sort_values("admittime")
                  .groupby("subject_id", as_index=False)
                  .first()[["subject_id", "admittime", "hadm_id"]])
        idx = idx.rename(columns={"admittime": "anchor_time", "hadm_id": "index_hadm_id"})
        cohorts[cond] = idx.reset_index(drop=True)
        log.info("  Cohorte %-6s: %2d pacientes con diagnostico de %s",
                 cond, len(idx), spec["nombre_es"])
    return cohorts


# ---------------------------------------------------------------------------
# (B) Extraccion de senales
# ---------------------------------------------------------------------------
def _lab_direction(df: pd.DataFrame) -> pd.Series:
    """Direccion de anormalidad de cada resultado de laboratorio."""
    val = pd.to_numeric(df["valuenum"], errors="coerce")
    lo = pd.to_numeric(df["ref_range_lower"], errors="coerce")
    hi = pd.to_numeric(df["ref_range_upper"], errors="coerce")
    direction = pd.Series(np.where(val > hi, "high",
                          np.where(val < lo, "low", None)), index=df.index)
    return direction


def extract_lab_signals(raw: RawData) -> pd.DataFrame:
    """Mapea resultados de laboratorio anormales a conceptos clinicos."""
    lab = raw.labevents.merge(
        raw.d_labitems[["itemid", "label"]], on="itemid", how="left")
    lab = lab.dropna(subset=["charttime"]).copy()
    lab["direction"] = _lab_direction(lab)
    lab = lab[lab["direction"].notna()]   # solo resultados anormales

    rows = []
    for concept in concepts_for_source("lab"):
        # 1) coincidencia de texto (PLN regex) sobre la etiqueta de la prueba
        label_mask = lab["label"].apply(concept.matches_text)
        # 2) coincidencia de direccion de anormalidad
        dir_mask = lab["direction"] == concept.direction
        hit = lab[label_mask & dir_mask]
        if len(hit):
            rows.append(pd.DataFrame({
                "subject_id": hit["subject_id"].values,
                "concept_id": concept.id,
                "source": "lab",
                "charttime": hit["charttime"].values,
                "detail": hit["label"].astype(str).values + " = "
                          + hit["valuenum"].astype(str).values,
            }))
    return pd.concat(rows, ignore_index=True) if rows else _empty_signals()


def extract_micro_signals(raw: RawData) -> pd.DataFrame:
    """Mapea cultivos positivos (microorganismo aislado) a conceptos clinicos."""
    micro = raw.micro.copy()
    # Marca temporal: usar charttime si existe, si no chartdate.
    micro["event_time"] = micro["charttime"].fillna(micro["chartdate"])
    micro = micro.dropna(subset=["event_time"])
    # Cultivo positivo = se aislo un microorganismo.
    positive = micro[micro["org_name"].notna() & (micro["org_name"].str.strip() != "")]

    rows = []
    concepts = concepts_for_source("micro")
    for _, ev in positive.iterrows():
        spec = str(ev.get("spec_type_desc", "")) + " " + str(ev.get("test_name", ""))
        # Asignar al concepto mas especifico cuyo patron coincida con el tipo de muestra.
        chosen = None
        for concept in concepts:
            if concept.id == "positive_culture_other":
                continue
            if concept.matches_text(spec):
                chosen = concept
                break
        if chosen is None:
            chosen = next(c for c in concepts if c.id == "positive_culture_other")
        rows.append({
            "subject_id": ev.subject_id,
            "concept_id": chosen.id,
            "source": "micro",
            "charttime": ev.event_time,
            "detail": f"{ev.org_name} ({ev.get('spec_type_desc', '')})",
        })
    return pd.DataFrame(rows) if rows else _empty_signals()


def _parse_bp(value: str):
    """Extrae (sistolica, diastolica) de un texto tipo '120/80'."""
    if not isinstance(value, str) or "/" not in value:
        return (np.nan, np.nan)
    try:
        s, d = value.split("/")[:2]
        return (float(s), float(d))
    except (ValueError, TypeError):
        return (np.nan, np.nan)


def extract_omr_signals(raw: RawData, config: dict) -> pd.DataFrame:
    """Mapea mediciones ambulatorias (OMR) anormales a conceptos clinicos."""
    th = config["omr_thresholds"]
    omr = raw.omr.dropna(subset=["chartdate"]).copy()
    rows = []

    # --- Presion arterial ---
    bp = omr[omr["result_name"].str.contains("blood pressure", case=False, na=False)]
    for _, ev in bp.iterrows():
        sys, dia = _parse_bp(ev.result_value)
        if np.isnan(sys):
            continue
        if sys >= th["systolic_high"] or dia >= th["diastolic_high"]:
            rows.append((ev.subject_id, "hypertension", ev.chartdate,
                         f"TA {ev.result_value} mmHg"))
        if sys < th["systolic_low"]:
            rows.append((ev.subject_id, "hypotension", ev.chartdate,
                         f"TA {ev.result_value} mmHg"))

    # --- Indice de masa corporal ---
    bmi = omr[omr["result_name"].str.contains("bmi", case=False, na=False)]
    bmi_val = pd.to_numeric(bmi["result_value"], errors="coerce")
    obese = bmi[bmi_val >= th["bmi_high"]]
    for _, ev in obese.iterrows():
        rows.append((ev.subject_id, "obesity", ev.chartdate,
                     f"IMC {ev.result_value} kg/m2"))

    if not rows:
        return _empty_signals()
    df = pd.DataFrame(rows, columns=["subject_id", "concept_id", "charttime", "detail"])
    df["source"] = "omr"
    return df[["subject_id", "concept_id", "source", "charttime", "detail"]]


def _empty_signals() -> pd.DataFrame:
    return pd.DataFrame(columns=["subject_id", "concept_id", "source",
                                 "charttime", "detail"])


# ---------------------------------------------------------------------------
# Orquestacion de la etapa
# ---------------------------------------------------------------------------
def run(raw: RawData, config: dict) -> ProcessedData:
    log.info("== Etapa 2/5: PREPROCESAMIENTO y extraccion de senales (PLN) ==")

    cohorts = build_cohorts(raw, config)

    lab_sig = extract_lab_signals(raw)
    micro_sig = extract_micro_signals(raw)
    omr_sig = extract_omr_signals(raw, config)
    signals = pd.concat([lab_sig, micro_sig, omr_sig], ignore_index=True)
    signals["charttime"] = pd.to_datetime(signals["charttime"], errors="coerce")
    signals = signals.dropna(subset=["charttime"]).reset_index(drop=True)

    log.info("  Senales extraidas : %d (lab=%d, micro=%d, omr=%d)",
             len(signals), len(lab_sig), len(micro_sig), len(omr_sig))
    log.info("  Conceptos clinicos distintos detectados: %d",
             signals["concept_id"].nunique())

    # Persistencia de artefactos intermedios.
    signals.to_csv(processed_path(config, "signal_events.csv"), index=False)
    for cond, df in cohorts.items():
        df.to_csv(processed_path(config, f"cohort_{cond}.csv"), index=False)

    return ProcessedData(cohorts=cohorts, signal_events=signals)
