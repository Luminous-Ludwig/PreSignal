# PreSignal — Descubrimiento de señales clínicas pre-diagnósticas

> Pipeline de investigación clínica reproducible que identifica y cuantifica las
> **señales que aparecen en los registros hospitalarios de rutina ANTES** del
> diagnóstico formal de **sepsis**, **lesión renal aguda (LRA)** y **diabetes
> mellitus tipo 2 (DM2)**, usando el subconjunto público **MIMIC-IV Demo**.

---

## 1. Motivación

Muchos eventos clínicos graves no son repentinos: dejan un rastro de señales
medibles (alteraciones de laboratorio, cultivos positivos, signos vitales
anómalos) en los días, semanas o meses previos al diagnóstico formal. **PreSignal**
extrae ese rastro de forma sistemática y responde a la pregunta de investigación:

> *"¿Qué señales clínicas documentadas en los registros hospitalarios de rutina
> aparecen de forma más consistente en los N días previos a un diagnóstico formal
> de [condición], y con cuánta antelación aparecen?"*

El resultado es una base cuantitativa para sistemas de **cribado y alerta temprana**.

---

## 2. Resultados de un vistazo

Tras ejecutar el pipeline sobre MIMIC-IV Demo (100 pacientes, 275 admisiones):

| Condición | N diagnosticados | N con datos previos | Señales relevantes detectadas |
| --- | --- | --- | --- |
| Sepsis | 17 | 14 | leucocitosis, lactato elevado, hemocultivo positivo… |
| LRA | 35 | 31 | creatinina elevada, BUN elevado, hiperpotasemia… |
| DM2 | 35 | 31 | hiperglucemia, HbA1c elevada, obesidad, hipertensión… |

Las salidas completas (figuras, tablas, informe) se generan en
[outputs/](outputs/). Ver el informe final en
[outputs/reporte_final.md](outputs/reporte_final.md) y la metodología detallada en
[outputs/methodology.md](outputs/methodology.md).

---

## 3. Arquitectura del pipeline

El pipeline es **modular**, con una etapa por archivo, orquestadas por `main.py`:

```
                 ┌──────────────┐
  MIMIC-IV Demo  │  ingest.py   │  Etapa 1: carga de tablas (.csv.gz)
  (CSV.gz)  ───▶ └──────┬───────┘
                        ▼
                 ┌──────────────┐  Etapa 2: define cohortes por ICD y extrae
                 │preprocess.py │  señales clínicas con PLN (lexicon.py)
                 └──────┬───────┘
                        ▼
                 ┌──────────────┐  Etapa 3: cruza señales con la ventana
                 │  analyze.py  │  pre-diagnóstica y calcula frecuencia + lead time
                 └──────┬───────┘
                        ▼
                 ┌──────────────┐  Etapa 4: figuras, tablas y documentos
                 │  report.py   │
                 └──────────────┘
```

```
PreSignal/
├── main.py              # Orquestador end-to-end
├── download_data.py     # Descarga automática del dataset (sin credenciales)
├── config.yaml          # Parámetros del estudio (ICD, ventana, umbrales)
├── requirements.txt
├── src/
│   ├── ingest.py        # Etapa 1: carga de datos
│   ├── preprocess.py    # Etapa 2: cohortes + extracción de señales (PLN)
│   ├── analyze.py       # Etapa 3: señales pre-diagnósticas + lead time
│   ├── report.py        # Etapa 4: visualizaciones, tablas y reporte
│   ├── model.py         # Etapa 5: modelo predictivo (ML) + validación cruzada
│   ├── lexicon.py       # Léxico clínico (motor de PLN basado en regex)
│   └── utils.py         # Configuración, logging y rutas
├── data/
│   ├── raw/             # Dataset MIMIC-IV Demo (descargado)
│   └── processed/       # Artefactos intermedios (señales, cohortes)
└── outputs/
    ├── figures/         # ≥ 3 visualizaciones (PNG)
    ├── tables/          # Tablas de hallazgos (CSV)
    ├── reporte_final.md # Informe de resultados
    └── methodology.md   # Metodología detallada
```

---

## 4. Metodología (resumen)

1. **Cohortes**: para cada condición se seleccionan los pacientes con un código
   ICD-9/ICD-10 objetivo (`config.yaml`). El **ancla diagnóstica** es la fecha de
   admisión de la primera hospitalización que codifica la condición.
2. **Extracción de señales con PLN**: un motor de expresiones regulares
   (`src/lexicon.py`) mapea el texto clínico de las tablas (etiquetas de pruebas de
   laboratorio, tipos de muestra microbiológica, mediciones ambulatorias) a
   **conceptos clínicos canónicos** (p. ej. *creatinina elevada*, *hiperglucemia*).
   La anormalidad se determina con los rangos de referencia de cada prueba y con
   umbrales clínicos configurables.
3. **Ventana pre-diagnóstica**: solo se consideran las señales en
   `[ancla − 365 días, ancla)`, estrictamente anteriores al diagnóstico.
4. **Lead time**: días entre la **primera** aparición de la señal y el ancla.
5. **Agregación**: por señal y condición se calculan frecuencia (sobre la cohorte y
   sobre los pacientes con datos previos), lead time (mediana, máximo, percentiles) y
   número de pacientes con señales tempranas (≥ 7 y ≥ 30 días).

Detalle completo en [outputs/methodology.md](outputs/methodology.md).

> **Nota sobre las notas clínicas**: el subconjunto *Demo* no incluye notas de texto
> libre (módulo MIMIC-IV-Note, acceso credencializado). El motor de PLN basado en
> regex es directamente reutilizable sobre dichas notas; en este estudio se aplica al
> texto presente en las tablas estructuradas.

---

## 5. Reproducción

### Requisitos
- Python 3.10+ (probado con 3.14).
- Las dependencias de [requirements.txt](requirements.txt).

### Pasos

```bash
# 1. (Opcional) crear y activar un entorno virtual
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate      # Linux / macOS

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Descargar el dataset MIMIC-IV Demo (acceso público, sin credenciales)
python download_data.py

# 4. Ejecutar el pipeline completo (incluye el modelo predictivo)
python main.py

# 5. (Opcional) Lanzar el dashboard interactivo
streamlit run app.py
```

El dashboard se abre en el navegador (http://localhost:8501) con cuatro secciones:
resumen, señales pre-diagnósticas, modelo predictivo y un **predictor individual**
donde se define un paciente hipotético y el modelo estima su riesgo en vivo.

El pipeline tarda unos segundos y deja todos los productos en `outputs/`.
Es determinista: misma entrada → mismos resultados.

> El comando `python main.py` puede ejecutarse desde la raíz del repositorio
> (`python PreSignal/main.py`) o desde dentro de `PreSignal/`; las rutas se
> resuelven automáticamente respecto a la raíz del proyecto.

---

## 6. Salidas generadas

| Archivo | Descripción |
| --- | --- |
| `outputs/figures/fig_frecuencia_*.png` | Señales más frecuentes por condición (3) |
| `outputs/figures/fig_leadtime_*.png` | Distribución del lead time por señal (3) |
| `outputs/figures/fig_resumen_cohortes.png` | Tamaño de las cohortes |
| `outputs/figures/fig_dispersion_freq_lead.png` | Frecuencia vs. antelación |
| `outputs/figures/fig_roc_*.png` | Curvas ROC del modelo predictivo (ML) |
| `outputs/figures/fig_importancia_*.png` | Variables más predictivas por condición |
| `outputs/tables/hallazgos_*.csv` | Tabla de hallazgos por condición |
| `outputs/tables/hallazgos_combinados.csv` | Todas las señales (consolidado) |
| `outputs/tables/modelo_metricas.csv` | Métricas del modelo (ROC-AUC, sens., espec.) |
| `outputs/tables/modelo_ablacion.csv` | Ablación: AUC con vs. sin señales definitorias |
| `outputs/reporte_final.md` | Informe descriptivo de resultados en español |
| `outputs/modelo_reporte.md` | Informe del modelo predictivo (ML) |
| `outputs/paper_medrxiv.md` | **Manuscrito completo estilo medRxiv (preprint)** |
| `outputs/methodology.md` | Metodología detallada |

### Generar el PDF del manuscrito

El manuscrito [outputs/paper_medrxiv.md](outputs/paper_medrxiv.md) se puede convertir a
PDF o Word con [Pandoc](https://pandoc.org):

```bash
cd outputs
pandoc paper_medrxiv.md -o paper_medrxiv.pdf       # requiere LaTeX para PDF
pandoc paper_medrxiv.md -o paper_medrxiv.docx      # Word, sin dependencias extra
```

Alternativamente, abre el `.md` en VS Code y usa "Markdown PDF" o la vista previa.

---

## 7. Limitaciones y ética

- El subconjunto *Demo* (100 pacientes) es **ilustrativo**; los resultados no son
  evidencia clínica. El pipeline escala directamente a MIMIC-IV completo
  (~300.000 pacientes) con acceso credencializado.
- MIMIC-IV está des-identificado conforme a HIPAA; las fechas están desplazadas
  aleatoriamente por paciente, lo que **preserva los intervalos temporales** usados
  en este análisis.
- Posible **confusión por indicación**: algunas señales se miden precisamente porque
  ya existe sospecha clínica.

---

## 8. Cita del dataset

Johnson, A., Bulgarelli, L., Pollard, T., Celi, L. A., Mark, R., & Horng, S. (2023).
*MIMIC-IV Clinical Database Demo* (version 2.2). PhysioNet.
https://doi.org/10.13026/dp1f-ex47

---

## 9. Autoría y cita

**Autor:** Luis Fernando Gonzalez Robledo · luisrobledo1452@gmail.com

Si utilizas este proyecto, cítalo como:

> Gonzalez Robledo, L. F. (2026). *PreSignal: Descubrimiento de señales clínicas
> pre-diagnósticas en MIMIC-IV.* Repositorio de software. GitHub.

Licencia del código: **MIT** (ver [LICENSE](LICENSE)). Los datos de MIMIC-IV se
distribuyen por separado bajo sus propios términos (PhysioNet).

---

*PreSignal — proyecto de portafolio para investigación en IA clínica aplicada.*
