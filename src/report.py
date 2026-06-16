"""
Etapa 4 - REPORTE (report)

Genera todos los productos finales en el directorio outputs/:
  - figures/  : visualizaciones (>= 3) en formato PNG.
  - tables/   : tablas de hallazgos en CSV.
  - reporte_final.md  : informe de resultados en espanol, listo para un articulo.
  - methodology.md    : descripcion detallada de la metodologia.

Las figuras producidas:
  1. fig_frecuencia_<cond>.png   (3) : senales mas frecuentes por condicion.
  2. fig_leadtime_<cond>.png     (3) : distribucion del lead time por senal.
  3. fig_resumen_cohortes.png    (1) : tamano de cohortes (N_cohorte vs N_obs).
  4. fig_dispersion_freq_lead.png(1) : frecuencia vs. antelacion (lead time).
"""

from datetime import datetime

import matplotlib
matplotlib.use("Agg")  # backend sin interfaz grafica
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

from .analyze import AnalysisResult
from .preprocess import ProcessedData
from .utils import get_logger, output_path

log = get_logger()

sns.set_theme(style="whitegrid", context="talk")
PALETTE = {"relevante": "#c0392b", "exploratoria": "#2c7fb8"}
COND_LABELS = {"sepsis": "Sepsis", "aki": "Lesion renal aguda (LRA)",
               "t2dm": "Diabetes mellitus tipo 2"}


# ---------------------------------------------------------------------------
# Figuras
# ---------------------------------------------------------------------------
def _bar_frequency(cond, findings, config):
    if findings is None or len(findings) == 0:
        return None
    top = findings.head(config["study"]["top_n_signals"]).iloc[::-1]
    colors = [PALETTE["relevante"] if r else PALETTE["exploratoria"]
              for r in top["clinicamente_relevante"]]
    fig, ax = plt.subplots(figsize=(11, 7))
    ax.barh(top["senal"], top["frecuencia_obs"] * 100, color=colors)
    ax.set_xlabel("Frecuencia entre pacientes con datos pre-diagnosticos (%)")
    ax.set_title(f"Senales pre-diagnosticas mas frecuentes\n{COND_LABELS.get(cond, cond)}")
    for i, (_, row) in enumerate(top.iterrows()):
        ax.text(row["frecuencia_obs"] * 100 + 1, i,
                f"{row['frecuencia_obs']*100:.0f}%  (n={row['n_pacientes']})",
                va="center", fontsize=11)
    handles = [plt.Rectangle((0, 0), 1, 1, color=PALETTE["relevante"]),
               plt.Rectangle((0, 0), 1, 1, color=PALETTE["exploratoria"])]
    ax.legend(handles, ["Clinicamente relevante", "Exploratoria"],
              loc="lower right", fontsize=11)
    ax.set_xlim(0, 115)
    fig.tight_layout()
    path = output_path(config, "figures", f"fig_frecuencia_{cond}.png")
    fig.savefig(path, dpi=130)
    plt.close(fig)
    return path


def _box_leadtime(cond, findings, patient_leads, config):
    if findings is None or len(findings) == 0:
        return None
    top_ids = findings.head(config["study"]["top_n_signals"])["concept_id"].tolist()
    pl = patient_leads[patient_leads["concept_id"].isin(top_ids)]
    if len(pl) == 0:
        return None
    # Ordenar por mediana de lead time.
    order = (pl.groupby("label_es")["lead_days"].median()
               .sort_values().index.tolist())
    data = [pl[pl["label_es"] == lbl]["lead_days"].values for lbl in order]
    fig, ax = plt.subplots(figsize=(11, 7))
    bp = ax.boxplot(data, vert=False, patch_artist=True, showfliers=True,
                    medianprops=dict(color="black"))
    for patch in bp["boxes"]:
        patch.set_facecolor("#7fcdbb")
        patch.set_alpha(0.9)
    ax.set_yticklabels(order)
    ax.set_xscale("symlog", linthresh=1)  # rango amplio: horas a >1 ano
    ax.set_xlabel("Lead time: dias antes del diagnostico (escala simlog)")
    ax.set_title(f"Antelacion de las senales pre-diagnosticas\n{COND_LABELS.get(cond, cond)}")
    fig.tight_layout()
    path = output_path(config, "figures", f"fig_leadtime_{cond}.png")
    fig.savefig(path, dpi=130)
    plt.close(fig)
    return path


def _cohort_overview(cohort_sizes, config):
    conds = list(cohort_sizes.keys())
    n_cohorte = [cohort_sizes[c]["N_cohorte"] for c in conds]
    n_obs = [cohort_sizes[c]["N_obs"] for c in conds]
    x = range(len(conds))
    fig, ax = plt.subplots(figsize=(10, 6))
    w = 0.38
    ax.bar([i - w/2 for i in x], n_cohorte, width=w, label="N total diagnosticados",
           color="#2c7fb8")
    ax.bar([i + w/2 for i in x], n_obs, width=w,
           label="N con datos pre-diagnosticos", color="#7fcdbb")
    ax.set_xticks(list(x))
    ax.set_xticklabels([COND_LABELS.get(c, c) for c in conds], rotation=10)
    ax.set_ylabel("Numero de pacientes")
    ax.set_title("Cohortes por condicion objetivo (MIMIC-IV Demo)")
    for i, (a, b) in enumerate(zip(n_cohorte, n_obs)):
        ax.text(i - w/2, a + 0.2, str(a), ha="center", fontsize=12)
        ax.text(i + w/2, b + 0.2, str(b), ha="center", fontsize=12)
    ax.legend()
    fig.tight_layout()
    path = output_path(config, "figures", "fig_resumen_cohortes.png")
    fig.savefig(path, dpi=130)
    plt.close(fig)
    return path


def _scatter_freq_lead(findings_all, config):
    rows = []
    for cond, f in findings_all.items():
        if f is None or len(f) == 0:
            continue
        tmp = f.copy()
        tmp["condicion"] = COND_LABELS.get(cond, cond)
        rows.append(tmp)
    if not rows:
        return None
    allf = pd.concat(rows, ignore_index=True)
    fig, ax = plt.subplots(figsize=(11, 7))
    for cond_label, grp in allf.groupby("condicion"):
        ax.scatter(grp["lead_mediana_dias"], grp["frecuencia_obs"] * 100,
                   s=grp["n_pacientes"] * 40, alpha=0.6, label=cond_label,
                   edgecolors="white", linewidths=1)
    ax.set_xlabel("Lead time mediano (dias antes del diagnostico)")
    ax.set_ylabel("Frecuencia entre pacientes observados (%)")
    ax.set_title("Frecuencia vs. antelacion de las senales pre-diagnosticas\n"
                 "(tamano del punto = n.o de pacientes)")
    ax.legend(title="Condicion", fontsize=11)
    fig.tight_layout()
    path = output_path(config, "figures", "fig_dispersion_freq_lead.png")
    fig.savefig(path, dpi=130)
    plt.close(fig)
    return path


# ---------------------------------------------------------------------------
# Tablas y documentos
# ---------------------------------------------------------------------------
def _md_table(df, columns, headers):
    """Convierte un DataFrame a una tabla Markdown."""
    lines = ["| " + " | ".join(headers) + " |",
             "| " + " | ".join(["---"] * len(headers)) + " |"]
    for _, row in df[columns].iterrows():
        lines.append("| " + " | ".join(str(row[c]) for c in columns) + " |")
    return "\n".join(lines)


def _combined_findings(findings_all, config):
    rows = []
    for cond, f in findings_all.items():
        if f is None or len(f) == 0:
            continue
        tmp = f.copy()
        tmp.insert(0, "condicion", cond)
        rows.append(tmp)
    combined = pd.concat(rows, ignore_index=True) if rows else pd.DataFrame()
    combined.to_csv(output_path(config, "tables", "hallazgos_combinados.csv"),
                    index=False, encoding="utf-8")
    return combined


def _write_cohort_table(cohort_sizes, config):
    df = pd.DataFrame([
        {"condicion": COND_LABELS.get(c, c),
         "N_diagnosticados": s["N_cohorte"],
         "N_con_datos_previos": s["N_obs"]}
        for c, s in cohort_sizes.items()
    ])
    df.to_csv(output_path(config, "tables", "resumen_cohortes.csv"),
              index=False, encoding="utf-8")
    return df


def _write_report(result, processed, figs, config):
    f_freq, f_lead, f_cohort, f_scatter = figs
    n_total = processed.signal_events["subject_id"].nunique()
    today = datetime.now().strftime("%Y-%m-%d")

    parts = []
    parts.append(f"""# PreSignal: Descubrimiento de senales clinicas pre-diagnosticas

**Informe de resultados** | Generado automaticamente el {today}
Dataset: MIMIC-IV Clinical Database Demo v2.2 (PhysioNet, acceso publico)

---

## Resumen ejecutivo

PreSignal analiza registros hospitalarios de rutina para identificar que **senales
clinicas** (resultados de laboratorio anormales, cultivos positivos y mediciones
ambulatorias) aparecen de forma consistente **antes** del diagnostico formal de tres
condiciones de alto impacto: **sepsis**, **lesion renal aguda (LRA)** y **diabetes
mellitus tipo 2 (DM2)**. Para cada senal se cuantifica su frecuencia en la cohorte y
su *lead time* (cuantos dias se adelanta al diagnostico).

La pregunta de investigacion es:

> *"Que senales clinicas documentadas en los registros hospitalarios de rutina
> aparecen de forma mas consistente en los N dias previos a un diagnostico formal
> de [condicion], y con cuanta antelacion aparecen?"*

---

## Datos y cohortes

El estudio utiliza el subconjunto publico **MIMIC-IV Demo** (100 pacientes, 275
admisiones). Las cohortes se definieron mediante codigos diagnosticos ICD-9/ICD-10
(ver `methodology.md`). La ventana de observacion pre-diagnostica fue de
**{config['study']['lookback_days']} dias** antes de la admision indice.

![Resumen de cohortes](figures/{f_cohort.name})

""")

    # Tabla de cohortes
    cohort_df = _write_cohort_table(result.cohort_sizes, config)
    parts.append(_md_table(cohort_df,
                 ["condicion", "N_diagnosticados", "N_con_datos_previos"],
                 ["Condicion", "N diagnosticados", "N con datos previos"]))
    parts.append("\n\n---\n\n## Resultados por condicion\n")
    parts.append(
        "\n> **Como leer el lead time**: la distribucion es tipicamente bimodal. La "
        "mayoria de las senales se documentan en el estudio de urgencias horas antes "
        "del ingreso (lead < 1 dia), mientras que un subgrupo de pacientes con "
        "encuentros ambulatorios o ingresos previos presenta la senal con semanas o "
        "meses de antelacion. Por ello reportamos el lead **maximo** y el numero de "
        "pacientes con senales tempranas (>= 7 y >= 30 dias), mas informativos que la "
        "mediana para el objetivo de cribado.\n")

    cols = ["rango", "senal", "n_pacientes", "frecuencia_obs",
            "lead_mediana_dias", "lead_max_dias", "n_pac_lead_ge7d", "n_pac_lead_ge30d"]
    heads = ["#", "Senal clinica", "n pac.", "Frec. obs.",
             "Lead mediana (d)", "Lead max (d)", "n >=7d", "n >=30d"]

    for cond in result.findings:
        f = result.findings[cond]
        parts.append(f"\n### {COND_LABELS.get(cond, cond)}\n")
        sizes = result.cohort_sizes[cond]
        parts.append(f"Cohorte: **{sizes['N_cohorte']}** pacientes diagnosticados; "
                     f"**{sizes['N_obs']}** con datos en la ventana pre-diagnostica.\n")
        if f is None or len(f) == 0:
            parts.append("\n_No se identificaron senales que superaran el umbral "
                         "minimo de pacientes._\n")
            continue
        # Top senales clinicamente relevantes para el texto narrativo.
        rel = f[f["clinicamente_relevante"]].head(3)
        if len(rel):
            bullets = []
            for _, r in rel.iterrows():
                bullets.append(
                    f"- **{r['senal']}**: presente en {r['frecuencia_obs']*100:.0f}% "
                    f"de los pacientes observados (n={r['n_pacientes']}); antelacion "
                    f"maxima de **{r['lead_max_dias']:.0f} dias**, con "
                    f"**{int(r['n_pac_lead_ge7d'])}** paciente(s) en los que la senal "
                    f"se adelanto >= 7 dias y {int(r['n_pac_lead_ge30d'])} >= 30 dias "
                    f"al diagnostico.")
            parts.append("\n".join(bullets) + "\n")
        parts.append("\nTabla de hallazgos (senales ordenadas por n.o de pacientes y lead time):\n")
        parts.append(_md_table(f.head(config["study"]["top_n_signals"]), cols, heads))
        ff = f_freq.get(cond)
        fl = f_lead.get(cond)
        if ff:
            parts.append(f"\n\n![Frecuencia {cond}](figures/{ff.name})\n")
        if fl:
            parts.append(f"\n![Lead time {cond}](figures/{fl.name})\n")

    parts.append("\n---\n\n## Vision integrada\n")
    if f_scatter:
        parts.append(f"\n![Frecuencia vs lead time](figures/{f_scatter.name})\n")
    parts.append("""
La figura de dispersion relaciona, para cada senal, su frecuencia (eje Y) con su
antelacion mediana (eje X). Las senales situadas arriba a la derecha son las mas
valiosas desde el punto de vista de cribado: aparecen en muchos pacientes y con
bastante antelacion al diagnostico formal.
""")

    parts.append("""
---

## Limitaciones

1. **Tamano muestral**: el subconjunto *Demo* contiene solo 100 pacientes; los
   resultados son ilustrativos y no deben interpretarse como evidencia clinica.
   El pipeline esta disenado para escalar directamente a MIMIC-IV completo
   (~300.000 pacientes) con acceso credencializado.
2. **Ausencia de notas de texto libre**: el subconjunto publico no incluye notas
   clinicas (modulo MIMIC-IV-Note, acceso credencializado). El componente de PLN
   se aplica por tanto al texto de las tablas estructuradas (etiquetas de pruebas,
   tipos de muestra). El motor de regex es directamente reutilizable sobre notas.
3. **Ancla diagnostica**: se usa la fecha de admision de la primera hospitalizacion
   que codifica la condicion como aproximacion del momento del diagnostico, ya que
   MIMIC no provee una marca temporal exacta del diagnostico.
4. **Confusion por indicacion**: muchas senales se miden precisamente porque existe
   sospecha clinica; el adelanto observado refleja el proceso asistencial real, no
   necesariamente causalidad fisiopatologica.

---

## Conclusiones

PreSignal demuestra, de forma reproducible y end-to-end, que es posible cuantificar
de manera sistematica las senales pre-diagnosticas y su antelacion a partir de
registros hospitalarios de rutina. La metodologia es transparente, configurable y
escalable, y constituye una base solida para estudios de cribado temprano y para
sistemas de alerta clinica.

*Generado por el pipeline PreSignal. Reproducir con `python main.py`. Ver
`methodology.md` para el detalle metodologico.*
""")

    text = "\n".join(parts)
    path = output_path(config, "reporte_final.md")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    return path


def _write_methodology(result, config):
    lookback = config["study"]["lookback_days"]
    text = f"""# Metodologia - PreSignal

## 1. Diseno del estudio

Estudio observacional retrospectivo de descubrimiento de senales sobre el subconjunto
publico **MIMIC-IV Clinical Database Demo v2.2** (PhysioNet). El objetivo es
identificar y cuantificar senales clinicas que preceden al diagnostico formal de
**sepsis**, **lesion renal aguda (LRA)** y **diabetes mellitus tipo 2 (DM2)**.

## 2. Fuente de datos

MIMIC-IV Demo contiene 100 pacientes y 275 admisiones, con datos estructurados de
hospitalizacion (modulo `hosp`) y de cuidados intensivos (modulo `icu`). Tablas
utilizadas: `patients`, `admissions`, `diagnoses_icd`, `d_icd_diagnoses`,
`labevents`, `d_labitems`, `microbiologyevents` y `omr`.

## 3. Definicion de cohortes y ancla diagnostica

Para cada condicion se definio un conjunto de codigos ICD-9 e ICD-10 (emparejamiento
por prefijo, ver `config.yaml`):

- **Sepsis**: ICD-9 038*, 99591, 99592, 78552; ICD-10 A40*, A41*, R652*.
- **LRA**: ICD-9 5845-5849; ICD-10 N17*.
- **DM2**: ICD-9 250x0/250x2 (tipo II); ICD-10 E11*.

El **ancla diagnostica** de cada paciente es la fecha de admision (`admittime`) de la
**primera** hospitalizacion que codifica la condicion, tomada como aproximacion del
momento del diagnostico formal.

## 4. Extraccion de senales mediante PLN (lexico clinico)

Se implemento un motor de **Procesamiento de Lenguaje Natural basado en expresiones
regulares** (`src/lexicon.py`) que mapea el texto clinico de los registros hacia un
conjunto finito de **conceptos clinicos canonicos** (p. ej. *leucocitosis*,
*creatinina elevada*, *hiperglucemia*, *hemocultivo positivo*).

Procedimiento por origen de dato:

- **Laboratorio (`labevents`)**: un resultado se considera anormal si su valor
  numerico esta fuera del rango de referencia de la propia prueba (`ref_range_lower`,
  `ref_range_upper`). La etiqueta textual de la prueba (`d_labitems.label`) se procesa
  con el lexico para asignar el concepto; la direccion de la anormalidad (alto/bajo)
  debe coincidir con la definida en el concepto.
- **Microbiologia (`microbiologyevents`)**: se considera senal positiva el
  aislamiento de un microorganismo (`org_name` no nulo); el tipo de muestra
  (`spec_type_desc`) se procesa para distinguir hemocultivo, urocultivo u otro foco.
- **OMR (`omr`)**: mediciones ambulatorias (presion arterial, IMC) evaluadas contra
  umbrales clinicos configurables (hipertension >= 140/90 mmHg, hipotension < 90 mmHg
  sistolica, obesidad IMC >= 30 kg/m2).

> **Nota**: el subconjunto *Demo* no incluye notas clinicas de texto libre (modulo
> MIMIC-IV-Note, acceso credencializado). El mismo motor de regex es directamente
> aplicable a dichas notas; en este estudio se aplica al texto de las tablas
> estructuradas.

## 5. Ventana pre-diagnostica y lead time

Para cada par (paciente, senal) se consideran unicamente las apariciones dentro de la
ventana **[ancla - {lookback} dias, ancla)**, es decir, estrictamente anteriores al
diagnostico. El **lead time** de un paciente para una senal es el numero de dias entre
su **primera** aparicion en la ventana y el ancla diagnostica (la maxima antelacion).

## 6. Agregacion y metricas

Por cada senal y condicion se calculan:

- **n_pacientes**: pacientes de la cohorte que presentan la senal pre-diagnostica.
- **frecuencia_cohorte** = n_pacientes / N_cohorte (todos los diagnosticados).
- **frecuencia_obs** = n_pacientes / N_obs (pacientes con >= 1 registro en la
  ventana, es decir, observables).
- **lead time**: mediana, media, maximo y percentil 75 (en dias).
- **senales tempranas**: numero de pacientes cuya primera aparicion de la senal se
  adelanta >= 7 dias y >= 30 dias al diagnostico. La distribucion del lead time es
  tipicamente bimodal (estudio de urgencias horas antes del ingreso vs. encuentros
  previos con semanas/meses de antelacion), por lo que estas metricas y el lead
  maximo son mas informativas que la mediana para el objetivo de cribado temprano.

Solo se reportan senales presentes en al menos **{config['study']['min_patients_per_signal']}**
pacientes. Las senales se ordenan por numero de pacientes y, en empate, por lead time
mediano.

## 7. Reproducibilidad

Todo el pipeline es determinista y se ejecuta con `python main.py`. Los parametros
(codigos ICD, ventana, umbrales) se centralizan en `config.yaml`. Semilla aleatoria:
{config['study']['random_seed']}.

## 8. Estructura del codigo

```
PreSignal/
  main.py            Orquestador end-to-end
  config.yaml        Parametros del estudio
  src/
    ingest.py        Etapa 1: carga de datos MIMIC-IV Demo
    preprocess.py    Etapa 2: cohortes + extraccion de senales (PLN)
    analyze.py       Etapa 3: senales pre-diagnosticas + lead time
    report.py        Etapa 4: figuras, tablas y documentos
    lexicon.py       Lexico clinico (motor de regex / PLN)
    utils.py         Configuracion, logging y rutas
  outputs/
    figures/  tables/  reporte_final.md  methodology.md
```

## 9. Consideraciones eticas

MIMIC-IV esta des-identificado conforme a HIPAA y las fechas estan desplazadas
aleatoriamente por paciente (lo que preserva los intervalos temporales usados en este
analisis). El subconjunto *Demo* es de acceso publico y no requiere credenciales.
"""
    path = output_path(config, "methodology.md")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    return path


# ---------------------------------------------------------------------------
# Orquestacion de la etapa
# ---------------------------------------------------------------------------
def run(result: AnalysisResult, processed: ProcessedData, config: dict) -> dict:
    log.info("== Etapa 4/5: REPORTE (figuras, tablas y documentos) ==")

    f_freq, f_lead = {}, {}
    for cond in result.findings:
        ff = _bar_frequency(cond, result.findings[cond], config)
        fl = _box_leadtime(cond, result.findings[cond],
                           result.patient_leads[cond], config)
        if ff:
            f_freq[cond] = ff
        if fl:
            f_lead[cond] = fl

    f_cohort = _cohort_overview(result.cohort_sizes, config)
    f_scatter = _scatter_freq_lead(result.findings, config)

    _combined_findings(result.findings, config)
    report_path = _write_report(result, processed,
                                (f_freq, f_lead, f_cohort, f_scatter), config)
    method_path = _write_methodology(result, config)

    n_figs = len(f_freq) + len(f_lead) + (1 if f_cohort else 0) + (1 if f_scatter else 0)
    log.info("  Figuras generadas : %d", n_figs)
    log.info("  Reporte           : %s", report_path)
    log.info("  Metodologia       : %s", method_path)

    return {"n_figures": n_figs, "report": report_path, "methodology": method_path}
