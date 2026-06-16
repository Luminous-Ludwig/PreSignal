# Detección de señales clínicas pre-diagnósticas en registros hospitalarios de rutina: un estudio de prueba de concepto sobre MIMIC-IV para sepsis, lesión renal aguda y diabetes tipo 2

**Autor(es):** Luis Fernando Gonzalez Robledo¹

¹ Investigador independiente

**Autor de correspondencia:** luisrobledo1452@gmail.com

**Preprint** — versión 1.0. Este manuscrito no ha sido revisado por pares.

---

## Resumen

**Antecedentes.** Numerosos eventos clínicos graves están precedidos por
alteraciones medibles en los registros hospitalarios de rutina. Cuantificar qué
señales preceden al diagnóstico formal, y con cuánta antelación, es un primer paso
hacia sistemas de cribado y alerta temprana. Presentamos **PreSignal**, un pipeline
reproducible que combina procesamiento de lenguaje natural (PLN) basado en reglas,
estadística descriptiva y aprendizaje automático para responder esta pregunta.

**Métodos.** Estudio observacional retrospectivo sobre el subconjunto público
**MIMIC-IV Clinical Database Demo v2.2** (100 pacientes, 275 admisiones). Se
definieron tres cohortes mediante códigos ICD-9/ICD-10: sepsis, lesión renal aguda
(LRA) y diabetes mellitus tipo 2 (DM2). Para cada paciente, el **ancla diagnóstica**
fue la fecha de la primera admisión que codifica la condición. Un motor de PLN por
expresiones regulares mapeó el texto clínico de las tablas (etiquetas de laboratorio,
microbiología, mediciones ambulatorias) a 26 **conceptos clínicos** canónicos. Se
identificaron las señales anómalas en la ventana de 365 días previa al ancla y se
calculó su frecuencia y su antelación (*lead time*). Posteriormente se entrenaron
modelos de regresión logística y *Gradient Boosting* con validación cruzada
estratificada para predecir cada condición, y un análisis de ablación evaluó el valor
predictivo de las señales no definitorias.

**Resultados.** Las señales pre-diagnósticas más frecuentes fueron clínicamente
coherentes: en LRA, creatinina elevada (74.2 % de los pacientes observados; máxima
antelación 325 días; 8 pacientes ≥30 días) y nitrógeno ureico elevado (67.7 %); en
DM2, hiperglucemia (67.7 %) e hipertensión ambulatoria (32.3 %; hasta 335 días antes;
9 pacientes ≥30 días). El mejor modelo predictivo alcanzó un ROC-AUC de **0.72** en
LRA (*Gradient Boosting*; sensibilidad 0.57, especificidad 0.75) y **0.68** en DM2
(regresión logística), mientras que en sepsis el rendimiento fue cercano al azar
(0.48). El análisis de ablación mostró que en LRA el AUC descendía de 0.72 a 0.45 al
excluir las señales definitorias (creatinina, urea, TFG), evidenciando que el poder
predictivo dependía sustancialmente de los marcadores que definen la condición.

**Conclusiones.** PreSignal demuestra de forma reproducible que es posible cuantificar
señales pre-diagnósticas y su antelación a partir de datos hospitalarios de rutina. Si
bien el tamaño del subconjunto de demostración limita la inferencia, la metodología es
transparente, escalable a MIMIC-IV completo y directamente extensible a notas clínicas
de texto libre. El análisis de ablación subraya la importancia de distinguir señales
predictivas independientes de aquellas que son circulares por definición.

**Palabras clave:** señales pre-diagnósticas; alerta temprana; MIMIC-IV; sepsis;
lesión renal aguda; diabetes tipo 2; aprendizaje automático; procesamiento de lenguaje
natural clínico.

---

## 1. Introducción

El reconocimiento temprano de condiciones como la sepsis, la lesión renal aguda (LRA)
y la diabetes mellitus tipo 2 (DM2) tiene un impacto directo en los desenlaces
clínicos. Estas condiciones rara vez aparecen de forma instantánea: dejan un rastro de
alteraciones documentadas (resultados de laboratorio anómalos, cultivos positivos,
signos vitales o antropométricos alterados) en los días, semanas o meses previos al
diagnóstico formal. La explotación sistemática de ese rastro es la base de los sistemas
de alerta temprana, un área de investigación activa en informática biomédica.

La mayoría de los trabajos en esta línea utilizan datos de acceso restringido y
modelos de difícil reproducción. En este estudio adoptamos el enfoque opuesto:
construimos un pipeline **completamente reproducible y abierto** sobre el subconjunto
público de MIMIC-IV, y lo orientamos a una pregunta de investigación explícita:

> *¿Qué señales clínicas documentadas en los registros hospitalarios de rutina
> aparecen de forma más consistente en los N días previos a un diagnóstico formal de
> una condición, y con cuánta antelación aparecen?*

Nuestras contribuciones son: (i) un motor de PLN clínico basado en reglas que unifica
datos estructurados heterogéneos en conceptos clínicos canónicos; (ii) una
cuantificación de la frecuencia y la antelación de las señales pre-diagnósticas para
tres condiciones; (iii) modelos predictivos validados de forma cruzada; y (iv) un
análisis de ablación que distingue las señales con valor predictivo independiente de
las que son circulares por definición. Todo el código y los resultados son públicos.

## 2. Métodos

### 2.1 Fuente de datos

Se utilizó el subconjunto **MIMIC-IV Clinical Database Demo v2.2** (PhysioNet),
de acceso público y sin necesidad de credenciales, que contiene 100 pacientes y 275
admisiones con datos estructurados de hospitalización. Las tablas empleadas fueron
`patients`, `admissions`, `diagnoses_icd`, `d_icd_diagnoses`, `labevents`,
`d_labitems`, `microbiologyevents` y `omr` (registro médico ambulatorio).

### 2.2 Definición de cohortes y ancla diagnóstica

Cada condición se definió mediante un conjunto de códigos ICD-9/ICD-10 (emparejamiento
por prefijo): sepsis (ICD-9 038*, 99591, 99592, 78552; ICD-10 A40*, A41*, R652*), LRA
(ICD-9 5845–5849; ICD-10 N17*) y DM2 (ICD-9 250.x0/250.x2; ICD-10 E11*). El **ancla
diagnóstica** de cada paciente fue la fecha de admisión (`admittime`) de la primera
hospitalización que codifica la condición, tomada como aproximación del momento del
diagnóstico formal.

### 2.3 Extracción de señales mediante PLN

Se implementó un motor de PLN basado en expresiones regulares que mapea el texto
clínico de los registros (etiqueta de la prueba de laboratorio, tipo de muestra
microbiológica, nombre de la medición ambulatoria) a un conjunto de **26 conceptos
clínicos canónicos** (p. ej. *leucocitosis*, *creatinina elevada*, *hiperglucemia*,
*hemocultivo positivo*). La anormalidad se determinó así: en laboratorio, valor fuera
del rango de referencia de la propia prueba, con dirección (alto/bajo) coincidente con
la definición del concepto; en microbiología, aislamiento de un microorganismo; en OMR,
umbrales clínicos (hipertensión ≥140/90 mmHg, hipotensión <90 mmHg sistólica, obesidad
IMC ≥30 kg/m²). El subconjunto *Demo* no incluye notas de texto libre (módulo
MIMIC-IV-Note, de acceso credencializado); el mismo motor es directamente aplicable a
dichas notas.

### 2.4 Ventana pre-diagnóstica y lead time

Para cada par (paciente, señal) se consideraron únicamente las apariciones dentro de la
ventana **[ancla − 365 días, ancla)**, estrictamente anteriores al diagnóstico. El
*lead time* de un paciente para una señal fue el número de días entre su **primera**
aparición en la ventana y el ancla. Por señal se calcularon la frecuencia (sobre la
cohorte total y sobre los pacientes con datos observables en la ventana), el lead time
(mediana, máximo, percentiles) y el número de pacientes con señales tempranas (≥7 y
≥30 días).

### 2.5 Modelado predictivo

Se planteó una clasificación binaria por condición (caso vs. control). Los casos
fueron los pacientes de cada cohorte; los controles, los pacientes sin la condición,
con tiempo índice en su última admisión, de modo que las variables se construyeran con
datos estrictamente previos en ambos grupos. Las variables de entrada fueron la
demografía (edad, sexo) y la presencia de cada concepto clínico en la ventana
pre-diagnóstica. Se entrenaron dos modelos: **regresión logística** (con
estandarización) y **Gradient Boosting de histogramas**, ambos con
`class_weight='balanced'`. La evaluación se realizó con **validación cruzada
estratificada de 5 pliegues** y predicciones fuera de pliegue, reportando ROC-AUC,
PR-AUC, sensibilidad, especificidad y exactitud al umbral 0.5.

### 2.6 Análisis de ablación

Para evaluar la posible **circularidad** (algunas señales forman parte de la definición
clínica de la condición), se repitió el modelado excluyendo las señales definitorias de
cada condición (sepsis: hemocultivo positivo; LRA: creatinina, urea, TFG; DM2:
hiperglucemia, HbA1c) y se comparó el rendimiento.

### 2.7 Reproducibilidad y ética

Todo el pipeline es determinista (semilla fija) y se ejecuta con un único comando. Los
parámetros se centralizan en un archivo de configuración. MIMIC-IV está des-identificado
conforme a HIPAA; las fechas están desplazadas aleatoriamente por paciente, lo que
**preserva los intervalos temporales** usados en este análisis.

## 3. Resultados

### 3.1 Cohortes

Las tres cohortes y el número de pacientes con datos observables en la ventana
pre-diagnóstica se resumen en la Tabla 1 y la Figura 1.

**Tabla 1.** Cohortes por condición.

| Condición | Casos (N) | Con datos previos (N_obs) |
| --- | --- | --- |
| Sepsis | 17 | 14 |
| Lesión renal aguda (LRA) | 35 | 31 |
| Diabetes mellitus tipo 2 (DM2) | 35 | 31 |

![Figura 1](figures/fig_resumen_cohortes.png)

**Figura 1.** Tamaño de las cohortes y pacientes con datos pre-diagnósticos.

### 3.2 Señales pre-diagnósticas más frecuentes

Las señales más frecuentes fueron clínicamente coherentes con cada condición
(Tabla 2, Figura 2). En LRA destacaron la creatinina elevada (74.2 %) y el nitrógeno
ureico elevado (67.7 %); en DM2, la hiperglucemia (67.7 %) y la hipertensión
ambulatoria (32.3 %); en sepsis, la neutrofilia (85.7 %) y la leucocitosis (78.6 %).

**Tabla 2.** Principales señales pre-diagnósticas por condición (frecuencia sobre
pacientes observados; antelación máxima; nº de pacientes con la señal ≥30 días antes).

| Condición | Señal | Frec. obs. | Lead máx. (d) | n ≥30 d |
| --- | --- | --- | --- | --- |
| Sepsis | Neutrofilia | 0.86 | 273 | 4 |
| Sepsis | Leucocitosis | 0.79 | 273 | 5 |
| Sepsis | Creatinina elevada | 0.71 | 272 | 5 |
| LRA | Creatinina elevada | 0.74 | 325 | 8 |
| LRA | Nitrógeno ureico (BUN) elevado | 0.68 | 325 | 6 |
| LRA | Anemia | 0.65 | 325 | 6 |
| DM2 | Hiperglucemia | 0.68 | 228 | 5 |
| DM2 | Hipertensión (ambulatoria) | 0.32 | 335 | 9 |
| DM2 | Neutrofilia | 0.45 | 125 | 5 |

![Figura 2](figures/fig_frecuencia_aki.png)

**Figura 2.** Señales pre-diagnósticas más frecuentes en LRA (las figuras equivalentes
para sepsis y DM2 se incluyen en el material complementario:
`fig_frecuencia_sepsis.png`, `fig_frecuencia_t2dm.png`). En rojo, señales
clínicamente relevantes para la condición.

### 3.3 Antelación (lead time)

La distribución del lead time fue **bimodal**: la mayoría de las señales se documentaron
en el estudio de urgencias horas antes del ingreso, mientras que un subgrupo de
pacientes con encuentros previos las presentó con semanas o meses de antelación
(Figura 3). En LRA, 8 pacientes mostraron creatinina elevada ≥30 días antes del
diagnóstico; en DM2, 9 pacientes presentaron hipertensión ambulatoria ≥30 días antes.

![Figura 3](figures/fig_dispersion_freq_lead.png)

**Figura 3.** Frecuencia frente a antelación mediana de cada señal; el tamaño del punto
es proporcional al número de pacientes. Las señales arriba a la derecha son las más
valiosas para el cribado.

### 3.4 Modelos predictivos

Los resultados de la validación cruzada se muestran en la Tabla 3. El mejor rendimiento
se obtuvo en LRA (ROC-AUC 0.72 con *Gradient Boosting*) y DM2 (0.68 con regresión
logística). En sepsis el rendimiento fue cercano al azar (0.48), atribuible al carácter
agudo de la condición y al reducido número de casos. La Figura 4 muestra las curvas ROC
para LRA y la Figura 5 las variables más predictivas.

**Tabla 3.** Rendimiento de los modelos (validación cruzada de 5 pliegues).

| Condición | Modelo | ROC-AUC | PR-AUC | Sensib. | Especif. |
| --- | --- | --- | --- | --- | --- |
| Sepsis | Regresión logística | 0.48 | 0.38 | 0.29 | 0.68 |
| Sepsis | Gradient Boosting | 0.43 | 0.20 | 0.18 | 0.72 |
| LRA | Regresión logística | 0.64 | 0.53 | 0.40 | 0.80 |
| **LRA** | **Gradient Boosting** | **0.72** | **0.58** | **0.57** | **0.75** |
| **DM2** | **Regresión logística** | **0.68** | **0.53** | **0.69** | **0.68** |
| DM2 | Gradient Boosting | 0.51 | 0.35 | 0.46 | 0.65 |

![Figura 4](figures/fig_roc_aki.png)

**Figura 4.** Curvas ROC para la predicción de LRA (validación cruzada fuera de
pliegue).

![Figura 5](figures/fig_importancia_aki.png)

**Figura 5.** Variables más predictivas para LRA (importancia por permutación). En rojo,
las señales que forman parte de la definición clínica de la condición.

### 3.5 Análisis de ablación

Al excluir las señales definitorias, el rendimiento en LRA descendió marcadamente, de
un ROC-AUC de 0.72 a 0.45 (Tabla 4), lo que indica que el poder predictivo dependía
sustancialmente de la creatinina y la urea. En DM2 y sepsis el efecto fue menor, en
parte por el rendimiento ya limitado del modelo no lineal con estos datos.

**Tabla 4.** Ablación: ROC-AUC del *Gradient Boosting* con todas las señales frente a
la exclusión de las señales definitorias.

| Condición | Completo | Sin señales definitorias |
| --- | --- | --- |
| Sepsis | 0.43 | 0.43 |
| LRA | 0.72 | 0.45 |
| DM2 | 0.51 | 0.52 |

## 4. Discusión

Este estudio demuestra que un pipeline abierto y reproducible puede cuantificar de
manera sistemática las señales que preceden al diagnóstico formal de tres condiciones
relevantes, así como su antelación. Las señales identificadas son clínicamente
plausibles —creatinina y urea para LRA, hiperglucemia para DM2, marcadores
inflamatorios para sepsis— lo que aporta validez aparente al método.

El hallazgo de que un subgrupo de pacientes presenta señales con semanas o meses de
antelación (hasta 325–335 días) es coherente con la idea de que las condiciones
crónicas o subagudas dejan huellas tempranas explotables para el cribado. En
particular, la presencia de hipertensión ambulatoria meses antes del diagnóstico de DM2
refleja el conocido agrupamiento del síndrome metabólico.

El análisis de ablación constituye, a nuestro juicio, el aporte metodológico más
importante: distinguir entre señales con valor predictivo **independiente** y señales
**circulares** por definición es esencial para una interpretación honesta. El descenso
del AUC de 0.72 a 0.45 en LRA al retirar la creatinina ilustra que gran parte del
rendimiento aparente puede deberse a marcadores que, de hecho, definen la condición.

## 5. Limitaciones

Las limitaciones son sustanciales y condicionan toda interpretación. **Primero**, el
subconjunto *Demo* contiene solo 100 pacientes (17–35 casos por condición); las
estimaciones tienen una varianza muy alta y los resultados deben considerarse una
**demostración metodológica**, no evidencia clínica. **Segundo**, el ancla diagnóstica
es una aproximación basada en la fecha de admisión, no en la marca temporal exacta del
diagnóstico. **Tercero**, existe **confusión por indicación**: una prueba se solicita
porque hay sospecha clínica, de modo que el modelo aprende en parte el comportamiento
asistencial. **Cuarto**, la ausencia de notas de texto libre en el subconjunto público
restringe el PLN al texto de las tablas estructuradas. **Quinto**, la definición de los
controles (tiempo índice en la última admisión) es una de varias posibles y puede
influir en los resultados.

El pipeline está diseñado para escalar sin cambios a MIMIC-IV completo (~300 000
pacientes) con acceso credencializado, lo que permitiría superar la mayoría de estas
limitaciones y aplicar el motor de PLN a las notas clínicas.

## 6. Conclusiones

PreSignal ofrece una base reproducible y transparente para el estudio de señales
pre-diagnósticas y su antelación a partir de registros hospitalarios de rutina,
integrando PLN clínico, análisis estadístico y aprendizaje automático con validación
cruzada y análisis de ablación. Aunque la escala del conjunto de demostración impide
conclusiones clínicas, la metodología es directamente trasladable a cohortes completas
y constituye un marco sólido para investigación en cribado y alerta temprana.

## Disponibilidad de datos y código

El dataset MIMIC-IV Demo es de acceso público en PhysioNet. El código completo, la
configuración y todos los productos (figuras, tablas, reportes) son reproducibles con
`python main.py`; el dashboard interactivo se lanza con `streamlit run app.py`.

## Financiación y conflictos de interés

Este trabajo no recibió financiación específica. El autor declara no tener conflictos de interés.

## Referencias

1. Johnson AEW, Bulgarelli L, Shen L, et al. MIMIC-IV, a freely accessible electronic
   health record dataset. *Scientific Data*. 2023;10:1.
2. Johnson A, Bulgarelli L, Pollard T, Celi LA, Mark R, Horng S. MIMIC-IV Clinical
   Database Demo (version 2.2). *PhysioNet*. 2023. doi:10.13026/dp1f-ex47.
3. Goldberger AL, Amaral LAN, Glass L, et al. PhysioBank, PhysioToolkit, and PhysioNet.
   *Circulation*. 2000;101(23):e215–e220.
4. Singer M, Deutschman CS, Seymour CW, et al. The Third International Consensus
   Definitions for Sepsis and Septic Shock (Sepsis-3). *JAMA*. 2016;315(8):801–810.
5. Kidney Disease: Improving Global Outcomes (KDIGO) Acute Kidney Injury Work Group.
   KDIGO Clinical Practice Guideline for Acute Kidney Injury. *Kidney Int Suppl*.
   2012;2(1):1–138.
6. American Diabetes Association. Classification and Diagnosis of Diabetes: Standards of
   Medical Care in Diabetes. *Diabetes Care*. 2021;44(Suppl 1):S15–S33.
7. Tomašev N, Glorot X, Rae JW, et al. A clinically applicable approach to continuous
   prediction of future acute kidney injury. *Nature*. 2019;572:116–119.
8. Henry KE, Hager DN, Pronovost PJ, Saria S. A targeted real-time early warning score
   (TREWScore) for septic shock. *Science Translational Medicine*. 2015;7(299):299ra122.

---

*Manuscrito generado en el marco del proyecto PreSignal. Las cifras provienen de la
ejecución reproducible del pipeline sobre MIMIC-IV Demo v2.2.*
