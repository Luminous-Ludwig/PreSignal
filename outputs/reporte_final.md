# PreSignal: Descubrimiento de senales clinicas pre-diagnosticas

**Informe de resultados** | Generado automaticamente el 2026-06-10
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
**365 dias** antes de la admision indice.

![Resumen de cohortes](figures/fig_resumen_cohortes.png)


| Condicion | N diagnosticados | N con datos previos |
| --- | --- | --- |
| Sepsis | 17 | 14 |
| Lesion renal aguda (LRA) | 35 | 31 |
| Diabetes mellitus tipo 2 | 35 | 31 |


---

## Resultados por condicion


> **Como leer el lead time**: la distribucion es tipicamente bimodal. La mayoria de las senales se documentan en el estudio de urgencias horas antes del ingreso (lead < 1 dia), mientras que un subgrupo de pacientes con encuentros ambulatorios o ingresos previos presenta la senal con semanas o meses de antelacion. Por ello reportamos el lead **maximo** y el numero de pacientes con senales tempranas (>= 7 y >= 30 dias), mas informativos que la mediana para el objetivo de cribado.


### Sepsis

Cohorte: **17** pacientes diagnosticados; **14** con datos en la ventana pre-diagnostica.

- **Neutrofilia**: presente en 86% de los pacientes observados (n=12); antelacion maxima de **273 dias**, con **6** paciente(s) en los que la senal se adelanto >= 7 dias y 4 >= 30 dias al diagnostico.
- **Leucocitosis (leucocitos elevados)**: presente en 79% de los pacientes observados (n=11); antelacion maxima de **273 dias**, con **5** paciente(s) en los que la senal se adelanto >= 7 dias y 5 >= 30 dias al diagnostico.
- **Lactato elevado**: presente en 64% de los pacientes observados (n=9); antelacion maxima de **272 dias**, con **5** paciente(s) en los que la senal se adelanto >= 7 dias y 4 >= 30 dias al diagnostico.


Tabla de hallazgos (senales ordenadas por n.o de pacientes y lead time):

| # | Senal clinica | n pac. | Frec. obs. | Lead mediana (d) | Lead max (d) | n >=7d | n >=30d |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Hiperglucemia (glucosa elevada) | 13 | 0.929 | 0.1 | 288.2 | 5 | 5 |
| 2 | Neutrofilia | 12 | 0.857 | 5.7 | 272.9 | 6 | 4 |
| 3 | Leucocitosis (leucocitos elevados) | 11 | 0.786 | 0.6 | 272.9 | 5 | 5 |
| 4 | Nitrogeno ureico (BUN) elevado | 10 | 0.714 | 54.6 | 231.8 | 5 | 5 |
| 5 | Creatinina elevada | 10 | 0.714 | 15.1 | 272.3 | 5 | 5 |
| 6 | Anemia (hemoglobina baja) | 10 | 0.714 | 0.2 | 272.9 | 4 | 4 |
| 7 | Lactato elevado | 9 | 0.643 | 27.5 | 272.3 | 5 | 4 |
| 8 | INR elevado (coagulopatia) | 9 | 0.643 | 0.1 | 272.3 | 4 | 3 |
| 9 | Transaminasas elevadas (AST/ALT) | 8 | 0.571 | 62.5 | 180.4 | 4 | 4 |
| 10 | Bicarbonato bajo (acidosis metabolica) | 8 | 0.571 | 0.1 | 159.1 | 3 | 3 |
| 11 | Trombocitopenia (plaquetas bajas) | 6 | 0.429 | 117.8 | 272.3 | 4 | 4 |
| 12 | Hipoalbuminemia (albumina baja) | 5 | 0.357 | 107.4 | 271.8 | 3 | 3 |


![Frecuencia sepsis](figures/fig_frecuencia_sepsis.png)


![Lead time sepsis](figures/fig_leadtime_sepsis.png)


### Lesion renal aguda (LRA)

Cohorte: **35** pacientes diagnosticados; **31** con datos en la ventana pre-diagnostica.

- **Creatinina elevada**: presente en 74% de los pacientes observados (n=23); antelacion maxima de **325 dias**, con **9** paciente(s) en los que la senal se adelanto >= 7 dias y 8 >= 30 dias al diagnostico.
- **Nitrogeno ureico (BUN) elevado**: presente en 68% de los pacientes observados (n=21); antelacion maxima de **325 dias**, con **7** paciente(s) en los que la senal se adelanto >= 7 dias y 6 >= 30 dias al diagnostico.
- **Anemia (hemoglobina baja)**: presente en 64% de los pacientes observados (n=20); antelacion maxima de **325 dias**, con **6** paciente(s) en los que la senal se adelanto >= 7 dias y 6 >= 30 dias al diagnostico.


Tabla de hallazgos (senales ordenadas por n.o de pacientes y lead time):

| # | Senal clinica | n pac. | Frec. obs. | Lead mediana (d) | Lead max (d) | n >=7d | n >=30d |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Hiperglucemia (glucosa elevada) | 25 | 0.806 | 0.1 | 325.4 | 9 | 7 |
| 2 | Creatinina elevada | 23 | 0.742 | 0.2 | 325.4 | 9 | 8 |
| 3 | Nitrogeno ureico (BUN) elevado | 21 | 0.677 | 0.1 | 325.4 | 7 | 6 |
| 4 | Anemia (hemoglobina baja) | 20 | 0.645 | 0.1 | 325.4 | 6 | 6 |
| 5 | Neutrofilia | 20 | 0.645 | 0.1 | 325.4 | 7 | 5 |
| 6 | Leucocitosis (leucocitos elevados) | 15 | 0.484 | 0.3 | 325.4 | 7 | 6 |
| 7 | Lactato elevado | 13 | 0.419 | 0.2 | 235.4 | 5 | 4 |
| 8 | INR elevado (coagulopatia) | 12 | 0.387 | 0.1 | 129.4 | 4 | 3 |
| 9 | Bicarbonato bajo (acidosis metabolica) | 11 | 0.355 | 0.1 | 163.4 | 3 | 2 |
| 10 | Trombocitopenia (plaquetas bajas) | 9 | 0.29 | 0.1 | 124.3 | 3 | 3 |
| 11 | Transaminasas elevadas (AST/ALT) | 8 | 0.258 | 1.3 | 180.4 | 3 | 2 |
| 12 | Hiperpotasemia (potasio elevado) | 8 | 0.258 | 0.1 | 180.4 | 1 | 1 |


![Frecuencia aki](figures/fig_frecuencia_aki.png)


![Lead time aki](figures/fig_leadtime_aki.png)


### Diabetes mellitus tipo 2

Cohorte: **35** pacientes diagnosticados; **31** con datos en la ventana pre-diagnostica.

- **Hiperglucemia (glucosa elevada)**: presente en 68% de los pacientes observados (n=21); antelacion maxima de **228 dias**, con **9** paciente(s) en los que la senal se adelanto >= 7 dias y 5 >= 30 dias al diagnostico.
- **Anemia (hemoglobina baja)**: presente en 48% de los pacientes observados (n=15); antelacion maxima de **115 dias**, con **6** paciente(s) en los que la senal se adelanto >= 7 dias y 4 >= 30 dias al diagnostico.
- **Presion arterial elevada (hipertension)**: presente en 32% de los pacientes observados (n=10); antelacion maxima de **335 dias**, con **10** paciente(s) en los que la senal se adelanto >= 7 dias y 9 >= 30 dias al diagnostico.


Tabla de hallazgos (senales ordenadas por n.o de pacientes y lead time):

| # | Senal clinica | n pac. | Frec. obs. | Lead mediana (d) | Lead max (d) | n >=7d | n >=30d |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Hiperglucemia (glucosa elevada) | 21 | 0.677 | 0.4 | 228.4 | 9 | 5 |
| 2 | Anemia (hemoglobina baja) | 15 | 0.484 | 0.4 | 114.6 | 6 | 4 |
| 3 | Neutrofilia | 14 | 0.452 | 3.7 | 124.5 | 7 | 5 |
| 4 | Leucocitosis (leucocitos elevados) | 12 | 0.387 | 0.2 | 114.6 | 5 | 3 |
| 5 | Presion arterial elevada (hipertension) | 10 | 0.323 | 121.7 | 335.3 | 10 | 9 |
| 6 | Indice de masa corporal elevado (obesidad) | 9 | 0.29 | 0.9 | 335.3 | 4 | 4 |
| 7 | Nitrogeno ureico (BUN) elevado | 9 | 0.29 | 0.6 | 51.7 | 4 | 1 |
| 8 | Creatinina elevada | 9 | 0.29 | 0.6 | 290.3 | 4 | 3 |
| 9 | INR elevado (coagulopatia) | 9 | 0.29 | 0.2 | 104.5 | 3 | 2 |
| 10 | Bicarbonato bajo (acidosis metabolica) | 9 | 0.29 | 0.1 | 290.3 | 2 | 2 |
| 11 | Brecha anionica elevada | 8 | 0.258 | 0.2 | 290.3 | 3 | 3 |
| 12 | Lactato elevado | 8 | 0.258 | 0.1 | 34.2 | 1 | 1 |


![Frecuencia t2dm](figures/fig_frecuencia_t2dm.png)


![Lead time t2dm](figures/fig_leadtime_t2dm.png)


---

## Vision integrada


![Frecuencia vs lead time](figures/fig_dispersion_freq_lead.png)


La figura de dispersion relaciona, para cada senal, su frecuencia (eje Y) con su
antelacion mediana (eje X). Las senales situadas arriba a la derecha son las mas
valiosas desde el punto de vista de cribado: aparecen en muchos pacientes y con
bastante antelacion al diagnostico formal.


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
