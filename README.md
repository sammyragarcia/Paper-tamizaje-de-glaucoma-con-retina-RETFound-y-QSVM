# Tamizaje de glaucoma con pocas etiquetas: RETFound, DINOv2 y QSVM simulado

Repositorio del preprint *Embeddings de RETFound y kernels cuánticos simulados para el tamizaje de glaucoma con pocas etiquetas* (IEEE Computer Society PUCP, Paper del Mes, equipo 13). Compara embeddings congelados de RETFound y DINOv2 con el 1 %, 10 % y 100 % de las etiquetas, y un SVM con kernel cuántico simulado frente a un SVM-RBF ajustado, con PAPILA como test externo. Incluye una app web educativa, no diagnóstica.

- **Paper final (PDF, plantilla IEEE):** [`paper/latex/preprint.pdf`](paper/latex/preprint.pdf). Fuente LaTeX en [`paper/latex/preprint.tex`](paper/latex/preprint.tex), versión Markdown en [`paper/preprint.md`](paper/preprint.md) y Word en [`paper/export/preprint.docx`](paper/export/preprint.docx).
- **Figuras del paper:** [`paper/latex/figures/`](paper/latex/figures/) (Fig. 1 protocolo, Fig. 2 particiones de AIROGS-light v2, Fig. 3 presupuesto de etiquetas y composición de PAPILA, Fig. 4 AUC en PAPILA, copiada de `results/model_figures/`).
- **Versión en inglés:** [`paper/latex/preprint_en.pdf`](paper/latex/preprint_en.pdf) (fuente `preprint_en.tex`, figuras en `paper/latex/figures/en/` generadas por `src/make_paper_figures_en.py` y `src/plot_model_comparisons.py --lang en`).
- **Póster A0 (Paper Symposium '26):** [`poster/POSTER_GRUPO_13.pdf`](poster/POSTER_GRUPO_13.pdf). Fuente `poster/poster.html`; figura de `src/make_poster_figures.py`; exportar con `pwsh poster/build_poster.ps1`.
- **Demo en línea de la app (educativa, no diagnóstica):** <https://tamizaje-glaucoma-demo.pages.dev>. La revisión de calidad funciona con cualquier foto, en el navegador; el semáforo de riesgo se muestra para las 4 fotos de ejemplo con el resultado del modelo real (`app/static/ejemplos/resultados.json`, generado por `app/build_demo.py`). La app completa, con el modelo en vivo para cualquier foto, corre con `uvicorn app.server:app --port 8000` (ver `docs/EJECUCION.md`).
- **Estado:** experimentos ejecutados (15 dic 2026) con `src/pipeline.py` en una GTX 1060. Todas las cifras del paper salen de los CSV de `results/` a través de las tablas de [`paper/tables/`](paper/tables/).

## Bases de datos

Las imágenes no se redistribuyen en este repositorio: cada conjunto se descarga de su fuente original y se usa bajo sus condiciones. El notebook de Kaggle (o `src/pipeline.py` en local) descarga o lee AIROGS-light v2 y PAPILA.

| Conjunto | Fuente | Licencia / condiciones | Descripción | Uso en el paper | Archivos en el repo |
|---|---|---|---|---|---|
| EyePACS-AIROGS-light v2 | [Kaggle](https://www.kaggle.com/datasets/deathtrooper/glaucoma-dataset-eyepacs-airogs-light-v2) (R. Kiefer, doi 10.34740/KAGGLE/DSV/7802508), derivado del reto [AIROGS](https://airogs.grand-challenge.org/data-and-challenge/) | En Kaggle figura como licencia *Other*; las imágenes vienen de Rotterdam EyePACS AIROGS y se usan bajo las condiciones de ese reto, sin fines comerciales | 9540 fotos de fondo de ojo de 512 × 512, glaucoma referible (RG) y no referible (NRG); 8000 / 770 / 770, balanceadas; sin ID de paciente | Entrenamiento, validación (umbral) y test interno secundario | `results/splits/splits.csv`, `results/exploration/class_counts.csv` |
| PAPILA | [figshare](https://doi.org/10.6084/m9.figshare.14798004) (Kovalyk et al., *Sci. Data*, 2022) | CC BY 4.0 | 488 imágenes de 244 pacientes, ambos ojos, diagnóstico clínico (333 sanas, 87 glaucoma, 68 sospechosas) | Test externo principal, sin sospechosos (420 imágenes, 210 pacientes) | `results/splits/splits.csv` (con `patient_id` y ojo) |
| RFMiD | [IEEE DataPort](https://doi.org/10.21227/s3g7-st65) (Pachade et al.) | CC BY 4.0 | 3200 imágenes multienfermedad (1920 / 640 / 640), clase ARMD | Fuera de alcance: justifica dejar la DMAE como trabajo futuro | `results/exploration/class_counts.csv` |
| EyeQ | [GitHub HzFu/EyeQ](https://github.com/HzFu/EyeQ) (Fu et al., MICCAI 2019) | Etiquetas del repositorio del autor; las imágenes siguen las reglas del reto de Kaggle *Diabetic Retinopathy Detection* | 28 792 etiquetas de calidad (buena, usable, rechazada) de imágenes de EyePACS | Reservado para un modelo de calidad (trabajo futuro) | `results/exploration/dataset_inventory.csv` |

Modelos base: RETFound (`YukunZhou/RETFound_mae_natureCFP` en Hugging Face, CC BY-NC 4.0, acceso con token) y DINOv2 ViT-L/14 (por `timm`).

## Archivos de particiones y resultados

Todos se generan con código; no se editan a mano. Ninguno contiene imágenes.

| Archivo | Qué contiene | Lo genera |
|---|---|---|
| `results/splits/splits.csv` | Una fila por imagen usada (9960): ruta dentro de su conjunto, conjunto, partición (`train`/`validation`/`test`), rol, etiqueta (1 = glaucoma/RG), `patient_id` y ojo (solo PAPILA), MD5 del archivo y si se excluyó como casi-duplicado | `src/export_splits.py` |
| `results/splits/partition_audit.json` | Conteos por partición y clase, SHA-256 de `splits.csv`, duplicados exactos (MD5), casi-duplicados excluidos por test y por clase, y el diagnóstico de la regla (misma regla con DINOv2) | `src/export_splits.py` |
| `results/splits/exact_duplicate_groups.csv` | Grupos de archivos con MD5 idéntico (vacío: no hubo) | `src/export_splits.py` |
| `results/near_duplicates.csv` | Para cada imagen de prueba: similitud coseno máxima con el entrenamiento (embeddings de RETFound centrados), imagen de entrenamiento más cercana y si se excluyó (coseno ≥ 0,95) | `src/pipeline.py` (rutas portables con `src/export_splits.py`) |
| `results/model_performance.csv` | Resultado principal: una fila por embedding, clasificador, fracción, semilla y `q` en PAPILA (AUC, IC 95 % por bootstrap, sensibilidad a 95 % de especificidad, especificidad obtenida, umbral elegido en validación, hiperparámetros, hash del subconjunto) | `src/pipeline.py` |
| `results/internal_performance.csv` | Lo mismo en el test interno de AIROGS-light v2 (secundario) | `src/pipeline.py` |
| `results/model_performance_no_exclusion.csv`, `results/internal_performance_no_exclusion.csv` | Análisis de sensibilidad: el mismo protocolo sin excluir casi-duplicados | `src/sensitivity_no_exclusion.py` |
| `results/run_info.json` | Conteos, fracciones, semillas, `q`, umbral de casi-duplicados y número de remuestreos | `src/pipeline.py` |
| `results/model_figures/` (y `_no_exclusion/`) | Curvas de AUC y sensibilidad, resumen por método y diferencias pareadas (`paired_model_effects.csv`) | `src/plot_model_comparisons.py` |
| `paper/tables/*.md` | Tablas del paper (AUC, sensibilidad, especificidad obtenida, diferencias pareadas, LR con el 100 %) | `src/make_tables.py` |
| `app/model/` | Modelo de la app (regresión logística sobre RETFound con el 100 % de las etiquetas) y umbrales provisionales | `src/pipeline.py` |

## Reproducir

```powershell
pip install -r requirements.txt
python -m pytest -q tests
```

Experimentos en Kaggle: `notebooks/kaggle_pipeline.ipynb` (ver [`docs/EJECUCION.md`](docs/EJECUCION.md)). En una PC con GPU NVIDIA, como en esta versión (datos en `data/`, fuera de Git; Hugging Face con sesión iniciada y acceso a RETFound):

```powershell
pip install torch --index-url https://download.pytorch.org/whl/cu126
pip install -r requirements-exp.txt timm huggingface_hub
kaggle datasets download deathtrooper/glaucoma-dataset-eyepacs-airogs-light-v2 -p data\airogs --unzip
# PAPILA: https://doi.org/10.6084/m9.figshare.14798004, descomprimido en data\papila
python src\pipeline.py --airogs data\airogs --papila data\papila --work data\work
python src\sensitivity_no_exclusion.py --work data\work
python src\export_splits.py --work data\work --output results
python src\plot_model_comparisons.py --input results\model_performance.csv --output-dir results\model_figures
python src\make_tables.py --results results --output paper\tables
python src\make_tables.py --results results --output paper\tables --suffix _no_exclusion
```

(Antes de los tres últimos, copiar `data\work\results\*.csv` y `run_info.json` a `results\`.)

Demo en línea (Cloudflare Pages, proyecto `tamizaje-glaucoma-demo`): después de cambiar el modelo de la app, regenerar los ejemplos y volver a subir la carpeta estática.

```powershell
python app\build_demo.py
cd app\static; npx wrangler pages deploy . --project-name tamizaje-glaucoma-demo --branch main
```

---

## Detalle: módulo de exploración de datos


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

## Particiones y auditoría de duplicados (exploración inicial)

`src/build_splits.py` exporta las particiones de AIROGS-light v2 y RFMiD que se usaron en la exploración inicial. Las particiones de los experimentos, con PAPILA y la marca de casi-duplicados, son las de `results/splits/` que genera `src/export_splits.py` (tabla de arriba). AIROGS-light v2 no trae un `patient_id` verificable, así que su partición no se certifica como separada por paciente.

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

## Comparación de modelos

`src/plot_model_comparisons.py` valida `results/model_performance.csv` antes de graficar: rechaza el CSV si el test es EyePACS/AIROGS, si un umbral se eligió con el test, si faltan semillas o si los pares QSVM/SVM-RBF no usan el mismo subconjunto (`train_subset_hash`) y dimensión PCA. Produce las curvas de AUC y sensibilidad por fracción de etiquetas, medias y desviaciones entre cinco semillas y `paired_model_effects.csv` con RETFound−DINOv2 y QSVM−SVM-RBF emparejados.
