"""
Etapa 3 - ANALISIS (analyze)

Responde la pregunta de investigacion:

  "Que senales clinicas documentadas en los registros hospitalarios de rutina
   aparecen de forma mas consistente en los N dias previos a un diagnostico
   formal de [condicion], y con cuanta antelacion aparecen?"

Para cada condicion objetivo:
  1. Toma la cohorte y su ancla diagnostica (admittime de la admision indice).
  2. Define la ventana pre-diagnostica [ancla - lookback_days, ancla).
  3. Selecciona las senales (de la etapa 2) de cada paciente dentro de la ventana.
  4. Para cada par (paciente, senal) calcula el "lead time" = dias entre la
     PRIMERA aparicion de la senal y el ancla (cuanto se adelanta la senal).
  5. Agrega por senal:
        - n_pacientes        : pacientes de la cohorte que presentan la senal.
        - frecuencia_cohorte : n_pacientes / tamano de la cohorte.
        - frecuencia_obs     : n_pacientes / pacientes con datos pre-ventana.
        - lead time          : mediana, media, max y rango intercuartilico (dias).

Denominadores:
  - N_cohorte : todos los pacientes diagnosticados con la condicion.
  - N_obs     : pacientes de la cohorte con al menos un registro (lab/micro/OMR)
                en la ventana pre-diagnostica (es decir, observables).
"""

from dataclasses import dataclass
from typing import Dict

import numpy as np
import pandas as pd

from .ingest import RawData
from .lexicon import concept_index
from .preprocess import ProcessedData
from .utils import get_logger, output_path

log = get_logger()


@dataclass
class AnalysisResult:
    findings: Dict[str, pd.DataFrame]        # condicion -> tabla de hallazgos por senal
    patient_leads: Dict[str, pd.DataFrame]   # condicion -> lead time por (paciente, senal)
    cohort_sizes: Dict[str, dict]            # condicion -> {N_cohorte, N_obs}


def _all_event_times(raw: RawData) -> pd.DataFrame:
    """Tabla [subject_id, event_time] con TODOS los registros temporales
    (laboratorio, microbiologia, OMR), usada para calcular el denominador N_obs."""
    parts = []
    lab = raw.labevents[["subject_id", "charttime"]].dropna()
    lab.columns = ["subject_id", "event_time"]
    parts.append(lab)

    omr = raw.omr[["subject_id", "chartdate"]].dropna()
    omr.columns = ["subject_id", "event_time"]
    parts.append(omr)

    mt = raw.micro.copy()
    mt["event_time"] = mt["charttime"].fillna(mt["chartdate"])
    mt = mt[["subject_id", "event_time"]].dropna()
    parts.append(mt)

    allt = pd.concat(parts, ignore_index=True)
    allt["event_time"] = pd.to_datetime(allt["event_time"], errors="coerce")
    return allt.dropna(subset=["event_time"])


def _observed_denominator(cohort, all_times, lookback_days) -> int:
    """Pacientes de la cohorte con >=1 registro en la ventana pre-diagnostica."""
    merged = cohort.merge(all_times, on="subject_id", how="inner")
    lead = (merged["anchor_time"] - merged["event_time"]).dt.total_seconds() / 86400.0
    in_window = merged[(lead > 0) & (lead <= lookback_days)]
    return in_window["subject_id"].nunique()


def analyze_condition(cond, cohort, signals, all_times, config) -> tuple:
    lookback = config["study"]["lookback_days"]
    idx = concept_index()

    n_cohort = cohort["subject_id"].nunique()
    n_obs = _observed_denominator(cohort, all_times, lookback)

    # Senales de los pacientes de la cohorte dentro de la ventana pre-diagnostica.
    merged = signals.merge(cohort[["subject_id", "anchor_time"]],
                           on="subject_id", how="inner")
    lead_days = (merged["anchor_time"] - merged["charttime"]).dt.total_seconds() / 86400.0
    merged = merged.assign(lead_days=lead_days)
    pre = merged[(merged["lead_days"] > 0) & (merged["lead_days"] <= lookback)].copy()

    # Lead time por paciente y senal = PRIMERA aparicion (lead maximo).
    per_patient = (pre.groupby(["concept_id", "subject_id"], as_index=False)["lead_days"]
                      .max())
    per_patient["condition"] = cond
    per_patient["label_es"] = per_patient["concept_id"].map(
        lambda c: idx[c].label_es if c in idx else c)

    # Agregacion por senal.
    rows = []
    for concept_id, grp in per_patient.groupby("concept_id"):
        concept = idx.get(concept_id)
        n_pat = grp["subject_id"].nunique()
        if n_pat < config["study"]["min_patients_per_signal"]:
            continue
        leads = grp["lead_days"]
        rows.append({
            "concept_id": concept_id,
            "senal": concept.label_es if concept else concept_id,
            "categoria": concept.category if concept else "general",
            "origen": concept.source if concept else "?",
            "clinicamente_relevante": bool(concept and cond in concept.conditions),
            "n_pacientes": n_pat,
            "frecuencia_cohorte": round(n_pat / n_cohort, 3) if n_cohort else 0.0,
            "frecuencia_obs": round(n_pat / n_obs, 3) if n_obs else 0.0,
            "lead_mediana_dias": round(float(leads.median()), 1),
            "lead_media_dias": round(float(leads.mean()), 1),
            "lead_max_dias": round(float(leads.max()), 1),
            "lead_p75_dias": round(float(leads.quantile(0.75)), 1),
            # Senales "tempranas": pacientes cuya primera aparicion se adelanta
            # >= 7 y >= 30 dias al diagnostico (encuentros previos, no solo urgencias).
            "n_pac_lead_ge7d": int((leads >= 7).sum()),
            "n_pac_lead_ge30d": int((leads >= 30).sum()),
        })

    findings = pd.DataFrame(rows)
    if len(findings):
        findings = findings.sort_values(
            ["n_pacientes", "lead_mediana_dias"], ascending=[False, False]
        ).reset_index(drop=True)
        findings.insert(0, "rango", np.arange(1, len(findings) + 1))

    sizes = {"N_cohorte": int(n_cohort), "N_obs": int(n_obs)}
    log.info("  [%s] N_cohorte=%d  N_obs=%d  senales_reportadas=%d",
             cond, n_cohort, n_obs, len(findings))
    return findings, per_patient, sizes


def run(processed: ProcessedData, raw: RawData, config: dict) -> AnalysisResult:
    log.info("== Etapa 3/5: ANALISIS de senales pre-diagnosticas ==")
    all_times = _all_event_times(raw)
    signals = processed.signal_events

    findings, patient_leads, cohort_sizes = {}, {}, {}
    for cond, cohort in processed.cohorts.items():
        f, pl, sizes = analyze_condition(cond, cohort, signals, all_times, config)
        findings[cond] = f
        patient_leads[cond] = pl
        cohort_sizes[cond] = sizes
        # Persistir tabla de hallazgos por condicion.
        out = output_path(config, "tables", f"hallazgos_{cond}.csv")
        f.to_csv(out, index=False, encoding="utf-8")

    return AnalysisResult(findings=findings, patient_leads=patient_leads,
                          cohort_sizes=cohort_sizes)
