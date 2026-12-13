# Exploración local de datasets retinianos

> **¿Vas a seguir el proyecto con Claude Code?** Empieza por [`AGENTS.md`](AGENTS.md), [`docs/CONECTORES.md`](docs/CONECTORES.md) (preparación, una vez) y [`docs/PLAN_1_DIA.md`](docs/PLAN_1_DIA.md) (plan activo). El paper IEEE está en [`paper/latex/`](paper/latex/).

Este primer módulo genera un inventario reproducible y figuras descriptivas de
las etiquetas disponibles. No entrena modelos ni calcula métricas de rendimiento.
Las imágenes originales no se copian ni modifican.

Los datasets, imágenes retinianas, tablas de etiquetas por imagen, pesos de
modelos y documentos de referencia no forman parte del repositorio Git. Deben
obtenerse y utilizarse localmente, respetando sus licencias y condiciones de
acceso.

## Ejecución

Desde la carpeta del proyecto:

```powershell
python -m pip install -r requirements.txt
python src\explore_datasets.py
```

Las rutas, los nombres de etiquetas y el tamaño de la muestra de resoluciones
están en `configs/exploration.json`. La muestra de dimensiones usa semilla 42 y
hasta 100 imágenes por dataset.

## Salidas

El script escribe en `results/exploration/`:

- `dataset_inventory.csv`: tamaños, particiones, resoluciones muestreadas y
  estado de verificación de licencias/identificadores.
- `class_counts.csv`: conteos de las etiquetas que constan en los metadatos.
- `exploratory_glaucoma_label_counts.png`: conteos de RG/NRG en
  EyePACS-AIROGS-light v2.
- `exploratory_amd_label_counts.png`: conteos de ARMD en las particiones
  publicadas de RFMiD.
- `exploratory_eyeq_quality_counts.png`: códigos en los CSV de EyeQ; esos CSV
  no incluyen las imágenes.

## Particiones y auditoría de duplicados

```powershell
python src\build_splits.py
```

El script conserva las carpetas train/validation/test existentes, comprueba el
emparejamiento entre etiquetas e imágenes, exporta `splits.csv` y un CSV por
dataset bajo `results/splits/`, calcula MD5 por bloques y registra grupos
duplicados exactos que crucen particiones. También guarda SHA-256 de los CSV de
particiones en `partition_audit.json`.

El origen no identifica un `patient_id` verificable para estos conjuntos; los
campos `patient_id` y `eye` quedan vacíos. Por tanto, las particiones se
preservan como pide el prompt, pero **no se certifican como separadas por
paciente**. El manifiesto lo marca `UNVERIFIED`; hace falta resolver esa
limitación antes de presentar resultados como evaluación libre de fuga por
paciente. Las etiquetas de RFMiD se exportan como ARMD; el paquete local no trae
una etiqueta GL de glaucoma. Los CSV EyeQ no se incluyen en `splits.csv` porque
no hay imágenes EyeQ correspondientes en la carpeta.

## Figuras para el paper

```powershell
python src\create_paper_figures.py
```

El comando genera ocho figuras basadas en los datos locales bajo
`results/paper_figures/`, cada una en PNG a 300 dpi y PDF vectorial, junto a su
CSV de datos y `figure_catalog.csv` con captions y el alcance de cada figura.
Incluyen tamaños de partición, distribuciones de etiquetas, prevalencia ARMD,
códigos de EyeQ, presupuesto nominal de etiquetas 1/10/100% y características
de resolución/aspect ratio.

Son figuras exploratorias y de diseño experimental: no representan AUC,
sensibilidad, embeddings ni una comparación de modelos. No se deben presentar
como resultados RETFound/DINOv2/SVM/QSVM.

## Comparación que responde la pregunta del preprint

Las ocho figuras anteriores **no responden** cuánto rinden RETFound frente a
DINOv2 ni si QSVM mejora a SVM-RBF: resumen los datos disponibles y el diseño
de etiquetas. No existen aún métricas de experimentos en esta carpeta. No se
generan gráficas de rendimiento sin resultados medidos.

Cuando los experimentos produzcan `results/model_performance.csv`, generar
las curvas comparativas con:

```powershell
python src\plot_model_comparisons.py --input results\model_performance.csv
```

El CSV requiere una fila por método, fracción y semilla, con estas columnas:
`task,test_dataset,embedding_model,classifier,label_fraction,seed,train_subset_hash,pca_components,n_train,test_auc,sensitivity_at_fixed_specificity,specificity_target,selected_threshold,threshold_source`.
El generador produce curvas de AUC y sensibilidad por 1/10/100% de etiquetas,
medias y desviaciones entre cinco semillas, además de `paired_model_effects.csv`
con RETFound−DINOv2 y QSVM−SVM-RBF emparejados. Rechaza resultados si el test es
EyePACS/AIROGS, si un umbral se eligió con el test, si faltan semillas o si los
pares QSVM/SVM-RBF no usan el mismo subconjunto y dimensión PCA.
`train_subset_hash` debe identificar de forma determinista los mismos ejemplos
de entrenamiento (por ejemplo, SHA-256 de las rutas ordenadas); así se pueden
emparejar los cinco resultados entre RETFound, DINOv2, SVM-RBF y QSVM.

Este generador prepara la visualización, no entrena los modelos ni suple los
datos faltantes: la respuesta principal requiere métricas reales en un test
externo no EyePACS. El archivo de métricas todavía no existe.

RFMiD contiene la etiqueta ARMD, pero no una columna GL de glaucoma. El
inventario deja constancia de esa ausencia y no la infiere a partir de otras
etiquetas. La presencia de particiones o de un campo `ID` tampoco confirma una
partición por paciente. Los conteos de rendimiento RETFound/DINOv2/SVM/QSVM
quedan pendientes de embeddings, protocolo experimental validado y
`DATA_BRIEF.md`.

## Bloqueos actuales

- `DATA_BRIEF.md`, requerido como fuente de verdad por el prompt de proyecto,
  no estaba presente al generar este primer inventario.
- La licencia local de RFMiD indica CC BY 4.0. Las condiciones aplicables a
  EyePACS-AIROGS-light v2 y a las imágenes de EyeQ aún deben confirmarse.
- No se identificó un ID de paciente verificable para EyePACS-AIROGS-light v2
  ni para RFMiD; no se deben crear particiones por paciente hasta resolverlo.
