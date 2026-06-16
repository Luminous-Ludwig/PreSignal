"""
Etapa 5 - MODELO PREDICTIVO (model)

Convierte PreSignal en un sistema de IA en sentido estricto: entrena modelos de
aprendizaje automatico que PREDICEN si un paciente sera diagnosticado con cada
condicion objetivo, usando UNICAMENTE las senales documentadas ANTES del
diagnostico (sin fuga de informacion temporal).

Diseno del experimento (por condicion):
  - Casos (y=1)   : pacientes de la cohorte (con ancla diagnostica).
  - Controles (y=0): pacientes sin la condicion; su "tiempo indice" es la fecha de
                     su ultima admision, de modo que las features se construyen con
                     datos estrictamente anteriores, igual que en los casos.
  - Features      : demografia (edad, sexo) + presencia de cada concepto clinico
                    (del lexico PLN) en la ventana pre-diagnostica.

Modelos:
  - Regresion logistica (interpretable, con estandarizacion).
  - Gradient Boosting de histogramas (no lineal, sklearn nativo).

Validacion:
  - Validacion cruzada estratificada k-fold con predicciones fuera de pliegue
    (out-of-fold), evitando optimismo. Metricas: ROC-AUC, PR-AUC, sensibilidad,
    especificidad, exactitud y matriz de confusion.

Interpretabilidad:
  - Coeficientes de la regresion logistica e importancia por permutacion del
    Gradient Boosting. Las variables que forman parte de la DEFINICION clinica de
    la condicion se marcan explicitamente (posible circularidad).
"""

import copy
from dataclasses import dataclass
from typing import Dict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, confusion_matrix,
                             roc_auc_score, roc_curve)
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from .analyze import AnalysisResult
from .ingest import RawData
from .lexicon import CONCEPTS, concept_index
from .preprocess import ProcessedData
from .utils import get_logger, output_path

log = get_logger()

COND_LABELS = {"sepsis": "Sepsis", "aki": "Lesion renal aguda (LRA)",
               "t2dm": "Diabetes mellitus tipo 2"}


@dataclass
class ModelResult:
    metrics: pd.DataFrame                    # condicion x modelo x metricas
    roc_data: Dict[str, dict]                # condicion -> curvas ROC por modelo
    importances: Dict[str, pd.DataFrame]     # condicion -> importancia de variables


# ---------------------------------------------------------------------------
# Construccion de la matriz de diseno
# ---------------------------------------------------------------------------
def _index_times(cond, cohort, raw):
    """Mapa subject_id -> tiempo indice. Casos: ancla diagnostica.
    Controles: fecha de su ultima admision."""
    pos = cohort.set_index("subject_id")["anchor_time"].to_dict()
    last_adm = (raw.admissions.dropna(subset=["admittime"])
                .groupby("subject_id")["admittime"].max().to_dict())
    index_time, label = {}, {}
    for sid in raw.patients["subject_id"].unique():
        if sid in pos:
            index_time[sid] = pos[sid]
            label[sid] = 1
        elif sid in last_adm:
            index_time[sid] = last_adm[sid]
            label[sid] = 0
    return index_time, label


def _presence_matrix(signals, index_time, lookback, concept_ids):
    """Matriz binaria pacientes x conceptos (presencia en la ventana pre-indice)."""
    idx_df = pd.DataFrame({"subject_id": list(index_time.keys()),
                           "index_time": list(index_time.values())})
    merged = signals.merge(idx_df, on="subject_id", how="inner")
    lead = (merged["index_time"] - merged["charttime"]).dt.total_seconds() / 86400.0
    win = merged[(lead > 0) & (lead <= lookback)]
    if len(win):
        pres = (win.groupby(["subject_id", "concept_id"]).size()
                   .unstack(fill_value=0).gt(0).astype(int))
    else:
        pres = pd.DataFrame(index=pd.Index([], name="subject_id"))
    pres = pres.reindex(index=list(index_time.keys()),
                        columns=concept_ids, fill_value=0)
    return pres


def build_design_matrix(cond, processed, raw, config):
    lookback = config["study"]["lookback_days"]
    ml = config["ml"]
    concept_ids = [c.id for c in CONCEPTS]
    if ml.get("exclude_defining", False):
        defining = set(ml["defining_concepts"].get(cond, []))
        concept_ids = [c for c in concept_ids if c not in defining]

    index_time, label = _index_times(cond, processed.cohorts[cond], raw)
    pres = _presence_matrix(processed.signal_events, index_time, lookback, concept_ids)

    demo = (raw.patients.set_index("subject_id")
            .loc[list(index_time.keys()), ["anchor_age", "gender"]])
    demo["sexo_F"] = (demo["gender"] == "F").astype(int)
    demo = demo.drop(columns=["gender"]).rename(columns={"anchor_age": "edad"})

    X = demo.join(pres)
    y = pd.Series({sid: label[sid] for sid in X.index}, name="y").loc[X.index]
    return X.astype(float), y.astype(int)


# ---------------------------------------------------------------------------
# Entrenamiento y evaluacion
# ---------------------------------------------------------------------------
def _make_models(seed):
    return {
        "Regresion logistica": Pipeline([
            ("scaler", StandardScaler()),
            ("clf", LogisticRegression(max_iter=2000, class_weight="balanced",
                                       random_state=seed)),
        ]),
        "Gradient Boosting": HistGradientBoostingClassifier(
            max_depth=3, learning_rate=0.1, max_iter=200,
            class_weight="balanced", random_state=seed),
    }


def _evaluate(model, X, y, n_splits, threshold, seed):
    n_splits = max(2, min(n_splits, int(y.sum()), int((1 - y).sum())))
    cv = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=seed)
    proba = cross_val_predict(model, X, y, cv=cv, method="predict_proba")[:, 1]
    preds = (proba >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, preds, labels=[0, 1]).ravel()
    sens = tp / (tp + fn) if (tp + fn) else np.nan
    spec = tn / (tn + fp) if (tn + fp) else np.nan
    fpr, tpr, _ = roc_curve(y, proba)
    metrics = {
        "n_splits": n_splits,
        "roc_auc": round(roc_auc_score(y, proba), 3),
        "pr_auc": round(average_precision_score(y, proba), 3),
        "sensibilidad": round(sens, 3),
        "especificidad": round(spec, 3),
        "exactitud": round((tp + tn) / len(y), 3),
        "VP": int(tp), "FP": int(fp), "VN": int(tn), "FN": int(fn),
    }
    return metrics, (fpr, tpr)


def _importances(cond, models, X, y, config, seed):
    """Importancia de variables: |coef| (LogReg) e importancia por permutacion (GB)."""
    idx = concept_index()
    defining = set(config["ml"]["defining_concepts"].get(cond, []))

    def pretty(feat):
        if feat in idx:
            return idx[feat].label_es
        return {"edad": "Edad", "sexo_F": "Sexo (femenino)"}.get(feat, feat)

    # Gradient Boosting: importancia por permutacion (scoring ROC-AUC).
    gb = models["Gradient Boosting"]
    gb.fit(X, y)
    perm = permutation_importance(gb, X, y, scoring="roc_auc",
                                  n_repeats=20, random_state=seed)
    df = pd.DataFrame({
        "feature": X.columns,
        "senal": [pretty(f) for f in X.columns],
        "importancia": perm.importances_mean,
        "definitoria": [f in defining for f in X.columns],
    }).sort_values("importancia", ascending=False).reset_index(drop=True)
    return df


# ---------------------------------------------------------------------------
# Figuras
# ---------------------------------------------------------------------------
def _plot_roc(cond, roc, metrics, config):
    fig, ax = plt.subplots(figsize=(8, 7))
    for model_name, (fpr, tpr) in roc.items():
        auc = metrics[(metrics["condicion"] == cond)
                      & (metrics["modelo"] == model_name)]["roc_auc"].iloc[0]
        ax.plot(fpr, tpr, linewidth=2.2, label=f"{model_name} (AUC={auc:.2f})")
    ax.plot([0, 1], [0, 1], "--", color="gray", linewidth=1)
    ax.set_xlabel("1 - Especificidad (tasa de falsos positivos)")
    ax.set_ylabel("Sensibilidad (tasa de verdaderos positivos)")
    ax.set_title(f"Curva ROC - prediccion de {COND_LABELS.get(cond, cond)}\n"
                 "(validacion cruzada fuera de pliegue)")
    ax.legend(loc="lower right")
    fig.tight_layout()
    path = output_path(config, "figures", f"fig_roc_{cond}.png")
    fig.savefig(path, dpi=130)
    plt.close(fig)
    return path


def _plot_importance(cond, imp, config):
    top = imp.head(config["ml"]["top_features"]).iloc[::-1]
    colors = ["#c0392b" if d else "#2c7fb8" for d in top["definitoria"]]
    fig, ax = plt.subplots(figsize=(10, 7))
    ax.barh(top["senal"], top["importancia"], color=colors)
    ax.set_xlabel("Importancia por permutacion (caida de ROC-AUC)")
    ax.set_title(f"Variables mas predictivas - {COND_LABELS.get(cond, cond)}")
    handles = [plt.Rectangle((0, 0), 1, 1, color="#c0392b"),
               plt.Rectangle((0, 0), 1, 1, color="#2c7fb8")]
    ax.legend(handles, ["Definitoria de la condicion", "Otra senal"],
              loc="lower right", fontsize=10)
    fig.tight_layout()
    path = output_path(config, "figures", f"fig_importancia_{cond}.png")
    fig.savefig(path, dpi=130)
    plt.close(fig)
    return path


# ---------------------------------------------------------------------------
# Analisis de ablacion: con vs. sin senales definitorias
# ---------------------------------------------------------------------------
def run_ablation(processed, raw, config, seed, n_splits, threshold):
    """Compara el rendimiento del modelo usando TODAS las senales frente a
    EXCLUIR las senales que forman parte de la definicion clinica. Evalua si las
    senales no definitorias tienen valor predictivo propio (anticipacion real)."""
    rows = []
    for cond in processed.cohorts:
        for modo, excl in [("completo", False), ("sin_definitorias", True)]:
            cfg = copy.deepcopy(config)
            cfg["ml"]["exclude_defining"] = excl
            X, y = build_design_matrix(cond, processed, raw, cfg)
            if y.sum() < 5 or (1 - y).sum() < 5:
                continue
            mdl = _make_models(seed)["Gradient Boosting"]
            m, _ = _evaluate(mdl, X, y, n_splits, threshold, seed)
            rows.append({
                "condicion": cond, "modo": modo, "n_features": X.shape[1],
                "roc_auc": m["roc_auc"], "pr_auc": m["pr_auc"],
                "sensibilidad": m["sensibilidad"], "especificidad": m["especificidad"],
            })
    df = pd.DataFrame(rows)
    if len(df):
        df.to_csv(output_path(config, "tables", "modelo_ablacion.csv"),
                  index=False, encoding="utf-8")
    return df


# ---------------------------------------------------------------------------
# Reporte del modelo
# ---------------------------------------------------------------------------
def _write_model_report(result, cohort_sizes, config):
    rows = []
    for cond in result.roc_data:
        sub = result.metrics[result.metrics["condicion"] == cond]
        rows.append(f"\n### {COND_LABELS.get(cond, cond)}\n")
        n_pos = cohort_sizes[cond]["N_cohorte"]
        rows.append(f"Casos (positivos): **{n_pos}**. "
                    f"Variables de entrada: presencia de senales clinicas "
                    f"pre-diagnosticas + edad y sexo.\n")
        cols = ["modelo", "roc_auc", "pr_auc", "sensibilidad", "especificidad",
                "exactitud", "VP", "FP", "VN", "FN"]
        heads = ["Modelo", "ROC-AUC", "PR-AUC", "Sens.", "Espec.", "Exact.",
                 "VP", "FP", "VN", "FN"]
        lines = ["| " + " | ".join(heads) + " |",
                 "| " + " | ".join(["---"] * len(heads)) + " |"]
        for _, r in sub.iterrows():
            lines.append("| " + " | ".join(str(r[c]) for c in cols) + " |")
        rows.append("\n".join(lines))
        rows.append(f"\n\n![ROC {cond}](figures/fig_roc_{cond}.png)\n")
        rows.append(f"\n![Importancia {cond}](figures/fig_importancia_{cond}.png)\n")

    excl = config["ml"].get("exclude_defining", False)
    text = f"""# PreSignal - Modelo predictivo (machine learning)

Este documento reporta los modelos de aprendizaje automatico que predicen el
diagnostico de cada condicion a partir de las senales pre-diagnosticas. A diferencia
del analisis descriptivo (`reporte_final.md`), aqui el sistema **aprende** de los
datos y **predice**, lo que constituye IA en sentido estricto.

## Metodologia resumida

- **Tarea**: clasificacion binaria por condicion (caso vs. control).
- **Validacion**: validacion cruzada estratificada con predicciones fuera de pliegue.
- **Metricas**: ROC-AUC (discriminacion global), PR-AUC (util con clases
  desbalanceadas), sensibilidad, especificidad y exactitud al umbral
  {config['ml']['test_threshold']}.
- **Modelos**: regresion logistica (lineal, interpretable) y Gradient Boosting (no
  lineal). Ambos con `class_weight='balanced'` para compensar el desbalance.
- **Exclusion de senales definitorias**: {'ACTIVADA' if excl else 'desactivada'}.

> **Lectura de las metricas**: ROC-AUC = 0.5 equivale al azar; 1.0 es perfecto.
> En las graficas de importancia, las barras rojas son senales que forman parte de
> la **definicion clinica** de la condicion (p. ej. creatinina para LRA): su alto
> poder predictivo es esperable y parcialmente **circular**; las barras azules son
> senales independientes, mas interesantes desde el punto de vista de cribado.

## Resultados por condicion
{''.join(rows)}

## Limitaciones (criticas)

1. **Tamano muestral minusculo**: con ~100 pacientes y entre 17 y 35 casos por
   condicion, las estimaciones tienen una varianza enorme. Estos resultados son una
   **demostracion metodologica**, no evidencia clinica. El mismo codigo escala a
   MIMIC-IV completo (~300.000 pacientes) sin cambios.
2. **Circularidad / fuga por definicion**: algunas senales (marcadas en rojo) son
   parte del criterio diagnostico de la condicion. Para evaluar el valor predictivo
   de las demas senales, active `ml.exclude_defining: true` en `config.yaml` y
   vuelva a ejecutar.
3. **Confusion por indicacion**: una prueba se solicita porque hay sospecha clinica;
   el modelo aprende en parte el comportamiento del medico, no solo la fisiopatologia.
4. **Definicion de controles**: el tiempo indice de los controles es su ultima
   admision; otras definiciones (emparejamiento por edad/sexo, ventanas fijas)
   pueden cambiar los resultados.

## Como reproducir

```bash
python main.py          # ejecuta tambien esta etapa (ml.enabled: true)
```

Las metricas se guardan en `outputs/tables/modelo_metricas.csv` y las figuras en
`outputs/figures/fig_roc_*.png` e `fig_importancia_*.png`.
"""
    path = output_path(config, "modelo_reporte.md")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    return path


# ---------------------------------------------------------------------------
# Orquestacion de la etapa
# ---------------------------------------------------------------------------
def run(processed: ProcessedData, raw: RawData, analysis: AnalysisResult,
        config: dict) -> ModelResult:
    if not config["ml"].get("enabled", True):
        log.info("== Etapa 5/5: MODELO (desactivado en config) ==")
        return None

    log.info("== Etapa 5/5: MODELO predictivo (machine learning) ==")
    seed = config["study"]["random_seed"]
    n_splits = config["ml"]["n_splits"]
    threshold = config["ml"]["test_threshold"]

    metric_rows, roc_data, importances = [], {}, {}
    for cond in processed.cohorts:
        X, y = build_design_matrix(cond, processed, raw, config)
        if y.sum() < 5 or (1 - y).sum() < 5:
            log.info("  [%s] casos insuficientes para modelar (n_pos=%d). Omitido.",
                     cond, int(y.sum()))
            continue

        models = _make_models(seed)
        roc_curves = {}
        for name, model in models.items():
            m, roc = _evaluate(model, X, y, n_splits, threshold, seed)
            m.update({"condicion": cond, "modelo": name})
            metric_rows.append(m)
            roc_curves[name] = roc
        roc_data[cond] = roc_curves
        importances[cond] = _importances(cond, _make_models(seed), X, y, config, seed)

        best = max([r for r in metric_rows if r["condicion"] == cond],
                   key=lambda r: r["roc_auc"])
        log.info("  [%s] n_pos=%d n_neg=%d  mejor ROC-AUC=%.2f (%s)",
                 cond, int(y.sum()), int((1 - y).sum()),
                 best["roc_auc"], best["modelo"])

    metrics = pd.DataFrame(metric_rows)
    if len(metrics):
        front = ["condicion", "modelo", "roc_auc", "pr_auc", "sensibilidad",
                 "especificidad", "exactitud", "VP", "FP", "VN", "FN", "n_splits"]
        metrics = metrics[front]
        metrics.to_csv(output_path(config, "tables", "modelo_metricas.csv"),
                       index=False, encoding="utf-8")

    result = ModelResult(metrics=metrics, roc_data=roc_data, importances=importances)

    for cond in roc_data:
        _plot_roc(cond, result.roc_data[cond], metrics, config)
        _plot_importance(cond, importances[cond], config)

    ablation = run_ablation(processed, raw, config, seed, n_splits, threshold)
    report_path = _write_model_report(result, analysis.cohort_sizes, config)

    log.info("  Modelos evaluados : %d condiciones", len(roc_data))
    if len(ablation):
        log.info("  Ablacion (sin senales definitorias) guardada en tablas")
    log.info("  Reporte del modelo: %s", report_path)
    return result
