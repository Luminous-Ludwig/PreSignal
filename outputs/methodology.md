# Metodologia - PreSignal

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
ventana **[ancla - 365 dias, ancla)**, es decir, estrictamente anteriores al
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

Solo se reportan senales presentes en al menos **2**
pacientes. Las senales se ordenan por numero de pacientes y, en empate, por lead time
mediano.

## 7. Reproducibilidad

Todo el pipeline es determinista y se ejecuta con `python main.py`. Los parametros
(codigos ICD, ventana, umbrales) se centralizan en `config.yaml`. Semilla aleatoria:
42.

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
