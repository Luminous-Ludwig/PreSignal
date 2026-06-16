"""
Lexico clinico de PreSignal.

Este modulo implementa el componente de PLN (Procesamiento de Lenguaje Natural)
basado en expresiones regulares. Su funcion es mapear el texto clinico libre que
acompana a cada registro estructurado (etiquetas de pruebas de laboratorio, nombres
de pruebas microbiologicas, nombres de mediciones ambulatorias) hacia un conjunto
finito de CONCEPTOS CLINICOS canonicos (por ejemplo, "leucocitosis", "creatinina
elevada", "hiperglucemia").

Cada concepto define:
  - id            : identificador interno en ingles (convencion de codigo).
  - label_es      : etiqueta legible en espanol usada en reportes y figuras.
  - source        : origen del dato ('lab', 'micro' u 'omr').
  - patterns      : lista de expresiones regulares aplicadas sobre el texto clinico.
  - direction     : direccion de anormalidad que activa la senal
                    ('high', 'low' o 'positive').
  - conditions    : condiciones objetivo para las que el concepto es clinicamente
                    relevante (sepsis, aki, t2dm). Solo se usa para resaltar
                    hallazgos; la deteccion de senales es independiente del codigo.
  - category      : agrupador tematico para las visualizaciones.

NOTA METODOLOGICA: el mismo motor de regex es directamente aplicable al texto libre
de las notas clinicas de MIMIC-IV-Note (acceso credencializado). En el subconjunto
publico "demo" no existen notas de texto libre, por lo que el lexico se aplica a los
campos de texto presentes en las tablas estructuradas.
"""

import re
from dataclasses import dataclass, field
from typing import List


@dataclass(frozen=True)
class ClinicalConcept:
    id: str
    label_es: str
    source: str            # 'lab' | 'micro' | 'omr'
    direction: str         # 'high' | 'low' | 'positive'
    patterns: List[str]
    conditions: List[str] = field(default_factory=list)
    category: str = "general"

    def compiled(self):
        return [re.compile(p, re.IGNORECASE) for p in self.patterns]

    def matches_text(self, text: str) -> bool:
        if not isinstance(text, str):
            return False
        return any(rx.search(text) for rx in self.compiled())


# ---------------------------------------------------------------------------
# Definicion del lexico de conceptos clinicos
# ---------------------------------------------------------------------------
CONCEPTS: List[ClinicalConcept] = [
    # --- Hematologia / inflamacion (relevante para sepsis) ---
    ClinicalConcept(
        "leukocytosis", "Leucocitosis (leucocitos elevados)", "lab", "high",
        [r"\bwhite\s+blood\s+cells?\b", r"\bwbc\b"],
        conditions=["sepsis"], category="Hematologia/Inflamacion"),
    ClinicalConcept(
        "leukopenia", "Leucopenia (leucocitos bajos)", "lab", "low",
        [r"\bwhite\s+blood\s+cells?\b", r"\bwbc\b"],
        conditions=["sepsis"], category="Hematologia/Inflamacion"),
    ClinicalConcept(
        "neutrophilia", "Neutrofilia", "lab", "high",
        [r"\bneutrophils?\b"],
        conditions=["sepsis"], category="Hematologia/Inflamacion"),
    ClinicalConcept(
        "bandemia", "Bandemia (formas en banda elevadas)", "lab", "high",
        [r"\bbands?\b"],
        conditions=["sepsis"], category="Hematologia/Inflamacion"),
    ClinicalConcept(
        "thrombocytopenia", "Trombocitopenia (plaquetas bajas)", "lab", "low",
        [r"\bplatelet\s+count\b", r"\bplatelets?\b"],
        conditions=["sepsis"], category="Hematologia/Inflamacion"),
    ClinicalConcept(
        "anemia", "Anemia (hemoglobina baja)", "lab", "low",
        [r"\bhemoglobin\b(?!\s*a1c)"],
        conditions=["aki", "t2dm"], category="Hematologia/Inflamacion"),

    # --- Funcion renal (relevante para AKI) ---
    ClinicalConcept(
        "creatinine_high", "Creatinina elevada", "lab", "high",
        [r"\bcreatinine\b"],
        conditions=["aki"], category="Funcion renal"),
    ClinicalConcept(
        "bun_high", "Nitrogeno ureico (BUN) elevado", "lab", "high",
        [r"\burea\s+nitrogen\b", r"\bbun\b"],
        conditions=["aki"], category="Funcion renal"),
    ClinicalConcept(
        "hyperkalemia", "Hiperpotasemia (potasio elevado)", "lab", "high",
        [r"\bpotassium\b"],
        conditions=["aki"], category="Funcion renal"),
    ClinicalConcept(
        "hypokalemia", "Hipopotasemia (potasio bajo)", "lab", "low",
        [r"\bpotassium\b"],
        conditions=["aki"], category="Funcion renal"),
    ClinicalConcept(
        "egfr_low", "Tasa de filtracion glomerular (TFG) reducida", "lab", "low",
        [r"\begfr\b", r"glomerular\s+filtration"],
        conditions=["aki"], category="Funcion renal"),

    # --- Metabolico / glucemia (relevante para T2DM) ---
    ClinicalConcept(
        "hyperglycemia", "Hiperglucemia (glucosa elevada)", "lab", "high",
        [r"\bglucose\b"],
        conditions=["t2dm"], category="Metabolico"),
    ClinicalConcept(
        "hba1c_high", "Hemoglobina glicosilada (HbA1c) elevada", "lab", "high",
        [r"hemoglobin\s+a1c", r"\bhba1c\b", r"%?\s*hemoglobin\s+a1c"],
        conditions=["t2dm"], category="Metabolico"),

    # --- Acido-base / perfusion (relevante para sepsis) ---
    ClinicalConcept(
        "lactate_high", "Lactato elevado", "lab", "high",
        [r"\blactate\b"],
        conditions=["sepsis"], category="Acido-base/Perfusion"),
    ClinicalConcept(
        "bicarbonate_low", "Bicarbonato bajo (acidosis metabolica)", "lab", "low",
        [r"\bbicarbonate\b"],
        conditions=["sepsis", "aki"], category="Acido-base/Perfusion"),
    ClinicalConcept(
        "anion_gap_high", "Brecha anionica elevada", "lab", "high",
        [r"\banion\s+gap\b"],
        conditions=["sepsis", "aki"], category="Acido-base/Perfusion"),
    ClinicalConcept(
        "acidemia", "Acidemia (pH bajo)", "lab", "low",
        [r"^\s*ph\s*$", r"\bph\b"],
        conditions=["sepsis"], category="Acido-base/Perfusion"),

    # --- Funcion hepatica / coagulacion (disfuncion organica en sepsis) ---
    ClinicalConcept(
        "bilirubin_high", "Bilirrubina total elevada", "lab", "high",
        [r"\bbilirubin"],
        conditions=["sepsis"], category="Disfuncion organica"),
    ClinicalConcept(
        "inr_high", "INR elevado (coagulopatia)", "lab", "high",
        [r"\binr\b"],
        conditions=["sepsis"], category="Disfuncion organica"),
    ClinicalConcept(
        "transaminases_high", "Transaminasas elevadas (AST/ALT)", "lab", "high",
        [r"aminotransferase", r"\bast\b", r"\balt\b"],
        conditions=["sepsis"], category="Disfuncion organica"),
    ClinicalConcept(
        "hypoalbuminemia", "Hipoalbuminemia (albumina baja)", "lab", "low",
        [r"\balbumin\b"],
        conditions=["sepsis", "aki"], category="Disfuncion organica"),

    # --- Microbiologia (relevante para sepsis) ---
    ClinicalConcept(
        "positive_blood_culture", "Hemocultivo positivo", "micro", "positive",
        [r"\bblood\s+culture\b", r"\bblood\b"],
        conditions=["sepsis"], category="Microbiologia"),
    ClinicalConcept(
        "positive_urine_culture", "Urocultivo positivo", "micro", "positive",
        [r"\burine\b"],
        conditions=["sepsis", "aki"], category="Microbiologia"),
    ClinicalConcept(
        "positive_culture_other", "Cultivo positivo (otro foco)", "micro", "positive",
        [r".+"],
        conditions=["sepsis"], category="Microbiologia"),

    # --- Signos vitales / antropometria ambulatoria (OMR) ---
    ClinicalConcept(
        "hypertension", "Presion arterial elevada (hipertension)", "omr", "high",
        [r"\bblood\s+pressure\b"],
        conditions=["t2dm", "aki"], category="Signos vitales"),
    ClinicalConcept(
        "hypotension", "Hipotension (presion arterial baja)", "omr", "low",
        [r"\bblood\s+pressure\b"],
        conditions=["sepsis"], category="Signos vitales"),
    ClinicalConcept(
        "obesity", "Indice de masa corporal elevado (obesidad)", "omr", "high",
        [r"\bbmi\b", r"body\s+mass\s+index"],
        conditions=["t2dm"], category="Signos vitales"),
]


def concepts_for_source(source: str) -> List[ClinicalConcept]:
    """Devuelve los conceptos cuyo origen coincide con `source`."""
    return [c for c in CONCEPTS if c.source == source]


def concept_index() -> dict:
    """Mapa id -> ClinicalConcept para busquedas rapidas."""
    return {c.id: c for c in CONCEPTS}
