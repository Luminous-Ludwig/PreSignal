# PreSignal - Modelo predictivo (machine learning)

Este documento reporta los modelos de aprendizaje automatico que predicen el
diagnostico de cada condicion a partir de las senales pre-diagnosticas. A diferencia
del analisis descriptivo (`reporte_final.md`), aqui el sistema **aprende** de los
datos y **predice**, lo que constituye IA en sentido estricto.

## Metodologia resumida

- **Tarea**: clasificacion binaria por condicion (caso vs. control).
- **Validacion**: validacion cruzada estratificada con predicciones fuera de pliegue.
- **Metricas**: ROC-AUC (discriminacion global), PR-AUC (util con clases
  desbalanceadas), sensibilidad, especificidad y exactitud al umbral
  0.5.
- **Modelos**: regresion logistica (lineal, interpretable) y Gradient Boosting (no
  lineal). Ambos con `class_weight='balanced'` para compensar el desbalance.
- **Exclusion de senales definitorias**: desactivada.

> **Lectura de las metricas**: ROC-AUC = 0.5 equivale al azar; 1.0 es perfecto.
> En las graficas de importancia, las barras rojas son senales que forman parte de
> la **definicion clinica** de la condicion (p. ej. creatinina para LRA): su alto
> poder predictivo es esperable y parcialmente **circular**; las barras azules son
> senales independientes, mas interesantes desde el punto de vista de cribado.

## Resultados por condicion

### Sepsis
Casos (positivos): **17**. Variables de entrada: presencia de senales clinicas pre-diagnosticas + edad y sexo.
| Modelo | ROC-AUC | PR-AUC | Sens. | Espec. | Exact. | VP | FP | VN | FN |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Regresion logistica | 0.483 | 0.376 | 0.294 | 0.675 | 0.61 | 5 | 27 | 56 | 12 |
| Gradient Boosting | 0.428 | 0.201 | 0.176 | 0.723 | 0.63 | 3 | 23 | 60 | 14 |

![ROC sepsis](figures/fig_roc_sepsis.png)

![Importancia sepsis](figures/fig_importancia_sepsis.png)

### Lesion renal aguda (LRA)
Casos (positivos): **35**. Variables de entrada: presencia de senales clinicas pre-diagnosticas + edad y sexo.
| Modelo | ROC-AUC | PR-AUC | Sens. | Espec. | Exact. | VP | FP | VN | FN |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Regresion logistica | 0.637 | 0.529 | 0.4 | 0.8 | 0.66 | 14 | 13 | 52 | 21 |
| Gradient Boosting | 0.719 | 0.582 | 0.571 | 0.754 | 0.69 | 20 | 16 | 49 | 15 |

![ROC aki](figures/fig_roc_aki.png)

![Importancia aki](figures/fig_importancia_aki.png)

### Diabetes mellitus tipo 2
Casos (positivos): **35**. Variables de entrada: presencia de senales clinicas pre-diagnosticas + edad y sexo.
| Modelo | ROC-AUC | PR-AUC | Sens. | Espec. | Exact. | VP | FP | VN | FN |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Regresion logistica | 0.68 | 0.529 | 0.686 | 0.677 | 0.68 | 24 | 21 | 44 | 11 |
| Gradient Boosting | 0.509 | 0.353 | 0.457 | 0.646 | 0.58 | 16 | 23 | 42 | 19 |

![ROC t2dm](figures/fig_roc_t2dm.png)

![Importancia t2dm](figures/fig_importancia_t2dm.png)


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
