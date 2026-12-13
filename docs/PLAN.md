# Plan: qué falta para el preprint y la app

Estado al 12 dic 2026, revisando `main` (commit `99b429a`). El plazo original (26-28 nov) ya pasó: **la fecha nueva define cuánto de este plan entra**. Por eso el plan va por fases y dependencias, sin fechas.

## 1. Qué ya existe

| Pieza | Archivo | Estado |
|---|---|---|
| Inventario de datasets y conteos | `src/explore_datasets.py` → `results/exploration/*.csv` | Hecho. AIROGS-light v2 (9540 img), RFMiD (3200), EyeQ (solo CSV, sin imágenes) |
| Particiones + duplicados exactos (MD5) | `src/build_splits.py` → `results/splits/` | Hecho, pero **la salida está en `.gitignore`** (ver H3) |
| 8 figuras descriptivas para el paper | `src/create_paper_figures.py` → `results/paper_figures/` | Hecho. Son de datos, no de rendimiento |
| Validador y gráficos de resultados | `src/plot_model_comparisons.py` | Hecho y con tests, pero **rechazaría el diseño real** (ver H1) |
| Tests | `tests/` | 7 pasan |

Lo demás no existe: test externo, embeddings, experimentos, QSVM, modelo de calidad, backend, frontend y texto del paper.

## 2. Huecos y conflictos que hay que resolver primero

**H1. El validador exige QSVM en el 100% de etiquetas, pero QSVM está limitado a N ≤ 1000.** El 100% del train de AIROGS-light son 8000 imágenes. `validate_metrics` exige pares QSVM–SVM-RBF en las tres fracciones, así que con datos reales fallaría. *Propuesta:* QSVM y su SVM-RBF emparejado solo en 1% y 10%. LR y SVM-RBF corren en las tres fracciones. Hay que ajustar el validador y su test.

**H2. DMAE con el 1% no es viable en RFMiD.** El train tiene 1920 imágenes y 100 ARMD positivas, así que el 1% son unas 19 imágenes con 1 positivo esperado. *Propuesta:* para DMAE, muestreo estratificado con un mínimo de positivos por clase, o reportar solo 10% y 100%. Además, el test de RFMiD es de la misma fuente: falta un **test externo de DMAE** (ADAM u ODIR).

**H3. Las particiones congeladas no están en el repo.** `results/splits/` (incluido `partition_audit.json`) está en `.gitignore`, aunque el plan dice "subir el CSV y no volver a tocarlo". *Propuesta:* versionar `splits.csv` con rutas relativas, etiqueta y split. Si la licencia de algún dataset no permite redistribuir etiquetas por imagen, versionar al menos `partition_audit.json` con los SHA-256.

**H4. No hay test externo de glaucoma descargado ni congelado.** Es el resultado principal del preprint (regla 2). *Propuesta:* PAPILA (trae ID de paciente y ambos ojos). Su `splits.csv` y su hash se suben **antes** de entrenar nada.

**H5. Falta un campo en el CSV de métricas.** El umbral se elige en la validación de AIROGS y se aplica al test externo, así que en PAPILA la especificidad real no será la objetivo. Hay que agregar `test_specificity_realized` y reportarla junto a la sensibilidad.

**H6. El nivel de especificidad fija no está decidido.** Los tests usan 0,95. Hay que fijarlo (0,90 o 0,95) antes de correr y no cambiarlo después.

**H7. Falta `DATA_BRIEF.md`.** El README lo nombra como fuente de verdad. Debe recoger datasets, licencias verificadas, preprocesamiento acordado y el test congelado.

**H8. Licencias pendientes:** AIROGS-light v2 (Kaggle), imágenes de EyeQ (competencia DR de Kaggle 2015), PAPILA, el dataset de DMAE externo y si los términos de RETFound permiten servirlo en un Space público.

**H9. `requirements.txt` solo cubre la exploración.** Faltan torch, timm, scikit-learn, pennylane (o qiskit), onnx y fastapi. *Propuesta:* un archivo por entorno: `requirements-extract.txt` (Kaggle), `requirements-exp.txt` y `requirements-app.txt`.

## 3. Fases

Ruta crítica: **F1 → F2 → F3 → F4 → F5 → F8**. F6 (calidad) y F7 (app) corren en paralelo desde ya.

`Claude` = escribe el código o texto. `Equipo` = lo ejecuta en Kaggle o en la GTX 1060 y sube las salidas. Ninguna cifra entra al paper sin salir de un CSV.

### F0. Decisiones (antes de escribir más código)
- Fecha nueva y qué exige la entrega (¿preprint publicado en TechRxiv o solo PDF?). TechRxiv modera en unos 4 días hábiles.
- H1, H2 y H6: fracciones de QSVM, estrategia de DMAE y especificidad objetivo.
- Test externo de glaucoma (PAPILA recomendado) y de DMAE (ADAM u ODIR). Si no hay test externo de DMAE a tiempo, se recorta DMAE del preprint y queda solo en la app como "experimental".

### F1. Datos congelados — dueño: persona B
- [ ] Equipo: descargar PAPILA y el set de DMAE externo; verificar licencias (H8).
- [ ] Claude: extender `build_splits.py` para PAPILA (con `patient_id` y `eye`) y el set de DMAE; marcar `role = train | val | internal_test | external_test`.
- [ ] Claude: sacar `results/splits/` del `.gitignore` (H3) y agregar un test que falle si cambia el SHA-256 de un split congelado.
- [ ] Equipo: correr, revisar y hacer commit de `splits.csv` + `partition_audit.json`. **Desde aquí el test externo no se toca.**
- [ ] Claude: borrador de `DATA_BRIEF.md`; el equipo completa licencias.

### F2. Embeddings — dueño: persona A
- [ ] Claude: `src/preprocess.py` (recorte del borde negro, 224×224, normalización del repo de RETFound), con test sobre imágenes sintéticas.
- [ ] Claude: `notebooks/extract_embeddings.ipynb` para Kaggle. Carga RETFound (`YukunZhou/RETFound_mae_natureCFP`, token en Secrets) y DINOv2 ViT-L/14 (mismo tamaño de modelo, comparación más justa). Escribe `embeddings/{modelo}/{dataset}.npy` + `index.csv` con el orden de rutas y el hash de los pesos.
- [ ] Equipo: correrlo una vez por dataset y modelo. Subir los `.npy` a un Kaggle Dataset privado (no a Git).
- [ ] Claude: chequeos automáticos (forma, NaN, orden de rutas igual a `splits.csv`).

### F3. Casi-duplicados (regla 3)
- [ ] Claude: `src/near_duplicates.py`. Similitud coseno entre train y cada test (interno y externo) con ambos embeddings. Exporta los pares sobre el umbral y una hoja de contacto con las miniaturas de los 50 pares más parecidos.
- [ ] Equipo: revisar a ojo la hoja y fijar el umbral. El script escribe `results/near_duplicates_removed.csv`; los experimentos excluyen esas imágenes.

### F4. Experimentos clásicos
- [ ] Claude: `src/subsets.py`. Muestreo estratificado por fracción y semilla (5 semillas) y `train_subset_hash` = SHA-256 de rutas ordenadas. Un mismo subconjunto para RETFound, DINOv2 y los tres clasificadores.
- [ ] Claude: `src/run_classical.py`. LR (C ajustado en validación) sobre el embedding completo; PCA ajustado **solo con el subconjunto de train** y SVM-RBF con C y gamma en grilla sobre validación, q = 4…8. Umbral a especificidad fija elegido en validación. Escribe `results/model_performance.csv` (test externo) y `results/internal_performance.csv` (test de AIROGS, secundario, porque el validador rechaza EyePACS como test principal).
- [ ] Claude: ajustar el validador por H1 y H5 y agregar IC por bootstrap del AUC sobre el test por semilla.
- [ ] Equipo: correr en CPU (no necesita GPU).

### F5. QSVM
- [ ] Claude: `src/run_qsvm.py` con PennyLane. Kernel de fidelidad sobre PCA-q escalado a [0, π]. Cada muestra se simula **una sola vez** como vector de estado y el kernel sale de |⟨ψᵢ|ψⱼ⟩|², sin un circuito por par: con q ≤ 8 cuesta segundos. El ancho de banda del feature map se ajusta en validación, igual que gamma en el SVM-RBF (regla 4).
- [ ] Claude: un test que confirme que el kernel es simétrico, semidefinido positivo y con diagonal 1.
- [ ] Equipo: correr 1% y 10% × 5 semillas × q = 4…8 × 2 embeddings. Mismos subconjuntos que F4.

### F6. Modelo de calidad (paralelo) — dueño: persona B
- [ ] Equipo: adjuntar la competencia "Diabetic Retinopathy Detection" en Kaggle (aceptar reglas) para tener las imágenes de EyeQ.
- [ ] Claude: `notebooks/train_quality.ipynb`. MobileNetV3-Small con 3 clases (Good/Usable/Reject), partición de EyeQ respetada; exporta a ONNX y verifica que onnxruntime dé la misma salida que PyTorch. Escribe `results/quality_performance.csv`.
- [ ] Claude: test de que el ONNX corre en onnxruntime-web con una imagen de ejemplo.

### F7. App (paralelo, puede empezar ya con un modelo falso) — dueño: persona C
- [ ] Claude: backend FastAPI con `/health` y `/predict`. Imagen → preprocesamiento → embedding RETFound → LR de glaucoma (y DMAE) → probabilidad + franja del semáforo. No guarda imágenes ni logs con imágenes; CORS restringido; límite de tamaño.
- [ ] Claude: frontend según el lienzo de 6 pantallas. Calidad en el navegador con ONNX; si el backend principal (túnel) no responde en N s, usa el Space de respaldo.
- [ ] Claude: `config/semaforo.json` con los umbrales en `null` hasta que los validen los profesores. La app muestra "umbral sin validar" mientras sigan en `null`.
- [ ] Equipo: túnel (Cloudflare) en la GTX 1060 y Space de respaldo, **solo si H8 lo permite**.
- [ ] Mapa de calor: es lo primero que se recorta. Si entra, va marcado "experimental".
- [ ] Galería de ejemplos: solo imágenes con licencia que permita redistribuirlas.

### F8. Tablas, figuras y paper
- [ ] Claude: `src/make_tables.py` lee `results/*.csv` y escribe `paper/tables/*.md`. `plot_model_comparisons.py` ya produce las figuras.
- [ ] Claude: rellenar Resultados y Discusión en `paper/preprint.md` **solo** desde esas tablas.
- [ ] Equipo: revisión cruzada (cada cifra del texto se busca en un CSV) y orden de autoría.
- [ ] Al final: pasar a la plantilla IEEE en LaTeX (lo maneja el equipo).

## 4. Qué se puede adelantar hoy sin datos

- Introducción, Trabajos relacionados, Métodos, Limitaciones y Ética del paper (`paper/preprint.md`, ya iniciado).
- Código de F1-F5 con tests sobre datos sintéticos.
- Frontend con respuestas falsas del backend.

## 5. Recortes si falta tiempo (en este orden)

1. Mapa de calor.
2. Space de respaldo (queda solo el túnel).
3. DMAE en el preprint (queda en la app como experimental).
4. q = 5 y 7 en PCA (quedan 4, 6 y 8).
5. DINOv2 al 1% (la comparación central queda en 10% y 100%).

Nunca se recortan: test externo congelado, 5 semillas, SVM-RBF ajustado como rival del QSVM, aviso "no diagnóstico".
