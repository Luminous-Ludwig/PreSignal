"""
PreSignal - Dashboard interactivo (Etapa 2: interfaz de usuario)
================================================================

Interfaz web construida con Streamlit que permite explorar de forma interactiva:
  1. Resumen del estudio y las cohortes.
  2. Senales clinicas pre-diagnosticas (frecuencia y antelacion).
  3. El modelo predictivo (curvas ROC, metricas, importancia de variables).
  4. Un PREDICTOR INDIVIDUAL: el usuario define las senales de un paciente
     hipotetico y el modelo estima su riesgo en vivo.

Ejecucion:
    streamlit run app.py        (desde la carpeta PreSignal/)

El dashboard es autocontenido: calcula todo en memoria (con cache) a partir del
dataset MIMIC-IV Demo; no requiere ejecutar antes `python main.py`.
"""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from src import analyze, ingest, preprocess
from src.lexicon import CONCEPTS
from src.model import (_evaluate, _importances, _make_models,
                       build_design_matrix, COND_LABELS)
from src.utils import load_config

st.set_page_config(page_title="PreSignal", page_icon="🩺", layout="wide")

CONDS = ["sepsis", "aki", "t2dm"]


# ---------------------------------------------------------------------------
# Carga del pipeline (cacheada: se ejecuta una sola vez)
# ---------------------------------------------------------------------------
@st.cache_resource(show_spinner="Cargando MIMIC-IV Demo y procesando senales...")
def load_pipeline():
    config = load_config()
    raw = ingest.run(config)
    processed = preprocess.run(raw, config)
    analysis = analyze.run(processed, raw, config)
    return config, raw, processed, analysis


@st.cache_resource(show_spinner="Entrenando y validando modelos...")
def load_models():
    config, raw, processed, analysis = load_pipeline()
    out = {}
    for cond in CONDS:
        X, y = build_design_matrix(cond, processed, raw, config)
        if y.sum() < 5:
            continue
        models = _make_models(config["study"]["random_seed"])
        evals, roc = {}, {}
        for name, mdl in models.items():
            m, curve = _evaluate(mdl, X, y, config["ml"]["n_splits"],
                                 config["ml"]["test_threshold"],
                                 config["study"]["random_seed"])
            evals[name] = m
            roc[name] = curve
        imp = _importances(cond, _make_models(config["study"]["random_seed"]),
                           X, y, config, config["study"]["random_seed"])
        # Modelo final entrenado con todos los datos para predecir en vivo.
        final = _make_models(config["study"]["random_seed"])["Regresion logistica"]
        final.fit(X, y)
        out[cond] = {"X_cols": list(X.columns), "evals": evals, "roc": roc,
                     "imp": imp, "final": final, "prevalencia": float(y.mean())}
    return out


config, raw, processed, analysis = load_pipeline()
models = load_models()

# ---------------------------------------------------------------------------
# Cabecera
# ---------------------------------------------------------------------------
st.title("🩺 PreSignal")
st.markdown("### Descubrimiento de senales clinicas **pre-diagnosticas**")
st.caption("Dataset: MIMIC-IV Clinical Database Demo v2.2 (PhysioNet) · "
           "Sepsis · Lesion renal aguda · Diabetes tipo 2")

cond_sel = st.sidebar.selectbox(
    "Condicion objetivo", CONDS,
    format_func=lambda c: COND_LABELS.get(c, c))
st.sidebar.markdown("---")
st.sidebar.markdown(
    "**PreSignal** identifica que senales aparecen en los registros hospitalarios "
    "**antes** del diagnostico formal, con cuanta antelacion, y entrena modelos de "
    "IA que predicen el diagnostico a partir de ellas.")
st.sidebar.info("Demostracion academica con 100 pacientes. No es una herramienta "
                "clinica. Ver limitaciones en cada seccion.")

tab_resumen, tab_senales, tab_modelo, tab_pred = st.tabs(
    ["📊 Resumen", "🔬 Senales pre-diagnosticas", "🤖 Modelo predictivo",
     "🧮 Predictor individual"])


# ---------------------------------------------------------------------------
# TAB 1 - Resumen
# ---------------------------------------------------------------------------
with tab_resumen:
    st.subheader("Cohortes del estudio")
    c1, c2, c3 = st.columns(3)
    for col, cond in zip((c1, c2, c3), CONDS):
        s = analysis.cohort_sizes[cond]
        col.metric(COND_LABELS.get(cond, cond),
                   f"{s['N_cohorte']} casos",
                   f"{s['N_obs']} con datos previos")

    st.markdown(f"""
**Pregunta de investigacion**

> *¿Que senales clinicas documentadas en los registros hospitalarios de rutina
> aparecen de forma mas consistente en los N dias previos a un diagnostico formal
> de una condicion, y con cuanta antelacion aparecen?*

**Metodologia (resumen)**

- **Ancla diagnostica**: fecha de la primera admision que codifica la condicion (ICD-9/10).
- **Ventana pre-diagnostica**: {config['study']['lookback_days']} dias antes del ancla.
- **Senales**: laboratorio anormal, cultivos positivos y mediciones ambulatorias,
  mapeados a conceptos clinicos mediante un motor de PLN basado en regex.
- **Modelo**: regresion logistica y Gradient Boosting con validacion cruzada.
""")
    st.dataframe(
        pd.DataFrame([
            {"Condicion": COND_LABELS.get(c, c),
             "Casos (N)": analysis.cohort_sizes[c]["N_cohorte"],
             "Con datos previos": analysis.cohort_sizes[c]["N_obs"]}
            for c in CONDS]),
        hide_index=True, width="stretch")


# ---------------------------------------------------------------------------
# TAB 2 - Senales pre-diagnosticas
# ---------------------------------------------------------------------------
with tab_senales:
    st.subheader(f"Senales pre-diagnosticas — {COND_LABELS.get(cond_sel, cond_sel)}")
    findings = analysis.findings[cond_sel]
    if findings is None or len(findings) == 0:
        st.warning("No se identificaron senales por encima del umbral minimo.")
    else:
        top_n = st.slider("Numero de senales a mostrar", 3,
                          int(len(findings)), min(10, len(findings)))
        sub = findings.head(top_n)

        col1, col2 = st.columns([3, 2])
        with col1:
            st.markdown("**Frecuencia entre pacientes observados (%)**")
            chart_df = sub[["senal", "frecuencia_obs"]].copy()
            chart_df["frecuencia_obs"] *= 100
            chart_df = chart_df.set_index("senal")
            st.bar_chart(chart_df, horizontal=True, height=420)
        with col2:
            st.markdown("**Antelacion (lead time)**")
            st.bar_chart(sub.set_index("senal")[["lead_max_dias"]], height=420)

        st.markdown("**Tabla de hallazgos**")
        show = sub[["rango", "senal", "origen", "n_pacientes", "frecuencia_obs",
                    "lead_mediana_dias", "lead_max_dias",
                    "n_pac_lead_ge7d", "n_pac_lead_ge30d"]]
        st.dataframe(show.rename(columns={
            "rango": "#", "senal": "Senal", "origen": "Origen",
            "n_pacientes": "n pac.", "frecuencia_obs": "Frec. obs.",
            "lead_mediana_dias": "Lead mediana (d)", "lead_max_dias": "Lead max (d)",
            "n_pac_lead_ge7d": "n >=7d", "n_pac_lead_ge30d": "n >=30d"}),
            hide_index=True, width="stretch")
        st.caption("La distribucion del lead time es bimodal: la mayoria de senales "
                   "se documentan horas antes del ingreso (urgencias), mientras que "
                   "un subgrupo aparece con semanas o meses de antelacion.")


# ---------------------------------------------------------------------------
# TAB 3 - Modelo predictivo
# ---------------------------------------------------------------------------
with tab_modelo:
    st.subheader(f"Modelo predictivo — {COND_LABELS.get(cond_sel, cond_sel)}")
    if cond_sel not in models:
        st.warning("Casos insuficientes para entrenar un modelo en esta condicion.")
    else:
        info = models[cond_sel]
        metric_df = pd.DataFrame(info["evals"]).T.reset_index(names="Modelo")
        cols = ["Modelo", "roc_auc", "pr_auc", "sensibilidad", "especificidad",
                "exactitud", "VP", "FP", "VN", "FN"]
        st.dataframe(metric_df[cols].rename(columns={
            "roc_auc": "ROC-AUC", "pr_auc": "PR-AUC", "sensibilidad": "Sens.",
            "especificidad": "Espec.", "exactitud": "Exact."}),
            hide_index=True, width="stretch")

        col1, col2 = st.columns(2)
        with col1:
            fig, ax = plt.subplots(figsize=(6, 5))
            for name, (fpr, tpr) in info["roc"].items():
                auc = info["evals"][name]["roc_auc"]
                ax.plot(fpr, tpr, lw=2, label=f"{name} (AUC={auc:.2f})")
            ax.plot([0, 1], [0, 1], "--", color="gray", lw=1)
            ax.set_xlabel("1 - Especificidad"); ax.set_ylabel("Sensibilidad")
            ax.set_title("Curva ROC (validacion cruzada)")
            ax.legend(loc="lower right", fontsize=9)
            st.pyplot(fig)
        with col2:
            imp = info["imp"].head(config["ml"]["top_features"]).iloc[::-1]
            fig2, ax2 = plt.subplots(figsize=(6, 5))
            colors = ["#c0392b" if d else "#2c7fb8" for d in imp["definitoria"]]
            ax2.barh(imp["senal"], imp["importancia"], color=colors)
            ax2.set_xlabel("Importancia por permutacion")
            ax2.set_title("Variables mas predictivas")
            st.pyplot(fig2)
        st.caption("Barras rojas: senales que forman parte de la definicion clinica "
                   "de la condicion (poder predictivo parcialmente circular).")
        st.info("AUC = 0.5 equivale al azar; 1.0 es perfecto. Resultados con ~100 "
                "pacientes: demostracion metodologica, no evidencia clinica.")


# ---------------------------------------------------------------------------
# TAB 4 - Predictor individual
# ---------------------------------------------------------------------------
with tab_pred:
    st.subheader(f"Predictor individual — {COND_LABELS.get(cond_sel, cond_sel)}")
    if cond_sel not in models:
        st.warning("Modelo no disponible para esta condicion.")
    else:
        info = models[cond_sel]
        st.markdown("Defina el perfil de un paciente hipotetico y obtenga el "
                    "riesgo estimado por el modelo (regresion logistica).")

        colA, colB = st.columns(2)
        edad = colA.slider("Edad", 18, 95, 65)
        sexo_f = 1 if colB.radio("Sexo", ["Masculino", "Femenino"]) == "Femenino" else 0

        st.markdown("**Senales clinicas presentes antes del diagnostico:**")
        # Agrupar conceptos por categoria para una seleccion ordenada.
        present = {}
        by_cat = {}
        for c in CONCEPTS:
            if c.id in info["X_cols"]:
                by_cat.setdefault(c.category, []).append(c)
        cat_cols = st.columns(2)
        for i, (cat, concepts) in enumerate(sorted(by_cat.items())):
            with cat_cols[i % 2]:
                st.markdown(f"*{cat}*")
                for c in concepts:
                    present[c.id] = st.checkbox(c.label_es, key=f"chk_{c.id}")

        # Construir el vector de features en el mismo orden que X_cols.
        row = {}
        for col in info["X_cols"]:
            if col == "edad":
                row[col] = edad
            elif col == "sexo_F":
                row[col] = sexo_f
            else:
                row[col] = int(present.get(col, False))
        x = pd.DataFrame([row])[info["X_cols"]].astype(float)
        proba = float(info["final"].predict_proba(x)[0, 1])

        st.markdown("---")
        m1, m2 = st.columns(2)
        m1.metric("Riesgo estimado", f"{proba*100:.1f}%")
        m2.metric("Prevalencia en la cohorte", f"{info['prevalencia']*100:.1f}%",
                  help="Riesgo base si no se conociera ninguna senal.")
        st.progress(min(max(proba, 0.0), 1.0))
        if proba >= info["prevalencia"]:
            st.warning("Riesgo por ENCIMA de la prevalencia basal de la cohorte.")
        else:
            st.success("Riesgo por debajo de la prevalencia basal de la cohorte.")
        st.caption("Estimacion ilustrativa de un modelo entrenado con ~100 pacientes. "
                   "No constituye consejo medico.")
