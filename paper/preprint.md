<!--
Fuente en Markdown del preprint, generada desde paper/latex/preprint.tex (ambas dicen lo mismo).
Ninguna cifra de rendimiento se escribe a mano: sale de results/*.csv vía src/make_tables.py (paper/tables/).
-->

# Embeddings de RETFound y kernels cuánticos simulados para el tamizaje de glaucoma con pocas etiquetas

Giano Sebastian Montaño Cruz (Ingeniería Informática; a20212662@pucp.edu.pe, ORCID 0009-0003-5670-2706), Francesca Sammyra García Lavado (Ingeniería Industrial; a20216533@pucp.edu.pe, ORCID 0009-0006-4656-2334) y Fernando Jaime Ramírez La Torre (Ingeniería Informática; a20201858@pucp.edu.pe, ORCID 0009-0009-6534-6663). Pontificia Universidad Católica del Perú, Lima, Perú.

**Resumen.** Los modelos fundacionales de retina prometen buen rendimiento con pocas etiquetas, y los kernels cuánticos se proponen con frecuencia para conjuntos pequeños. Este trabajo evalúa ambas promesas en el tamizaje de glaucoma referible. Sobre embeddings congelados de RETFound y de DINOv2 (ViT-L) se entrenan una regresión logística, un SVM-RBF ajustado y un SVM con kernel cuántico simulado (mapa ZZ, 4 a 8 qubits), con el 1 %, 10 % y 100 % de las etiquetas de EyePACS-AIROGS-light v2, cinco semillas y el mismo presupuesto de ajuste para los rivales clásico y cuántico. El resultado principal se mide en PAPILA, un test externo que no proviene de EyePACS. Con regresión logística, RETFound superó a DINOv2 con el 10 % de las etiquetas (AUC 0,903 frente a 0,856), la diferencia fue menor que la dispersión entre semillas con el 1 % (0,829 frente a 0,814) y se invirtió con el 100 % (0,850 frente a 0,876). El QSVM quedó por debajo del SVM-RBF en 11 de 12 comparaciones pareadas, y ambos, limitados a 4--8 componentes principales, rindieron por debajo de la regresión logística. El umbral de 95 % de especificidad fijado en AIROGS no se trasladó a PAPILA: la sensibilidad no pasó de 0,302. La regla de casi-duplicados excluyó 220 de las 420 imágenes de PAPILA; sin esa exclusión, la ventaja de RETFound con el 10 % se mantiene. El código, las particiones, los resultados y una app web educativa, no diagnóstica, son públicos.

**Palabras clave:** glaucoma, fondo de ojo, modelos fundacionales, aprendizaje con pocas etiquetas, kernels cuánticos, validación externa.

# Introducción

El glaucoma y la degeneración macular asociada a la edad (DMAE) son causas importantes de pérdida visual irreversible, y ambas pueden sospecharse en una fotografía de fondo de ojo. El aprendizaje profundo detecta el glaucoma en estas fotografías con buen rendimiento: un metaanálisis de 48 estudios reporta un área bajo la curva ROC (AUC) agrupada de 0,90 para el diagnóstico con fotografía de fondo de ojo \[1\]. Sin embargo, los sistemas se comportan distinto al probarse fuera de su centro de origen \[2\], y las etiquetas confiables siguen siendo caras porque requieren a un oftalmólogo. En lugares con pocos especialistas, un tamizaje que funcione con pocas etiquetas y se valide en datos externos sería de gran ayuda para decidir a quién derivar.

Los modelos fundacionales de retina, como RETFound \[3\], se preentrenan sin etiquetas con alrededor de 1,6 millones de imágenes de retina y prometen buen rendimiento con pocos ejemplos etiquetados. No es obvio cuánto ganan frente a un modelo de visión general, como DINOv2 \[4\], cuando ambos se usan congelados y solo se entrena un clasificador ligero encima: las comparaciones publicadas ajustan el modelo completo \[5\]. En paralelo, los clasificadores con kernels cuánticos \[6\], \[7\] se proponen a veces para conjuntos pequeños, pero los estudios comparativos recientes encuentran que, frente a líneas base clásicas bien ajustadas, los modelos cuánticos simulados no suelen superarlas \[8\], \[9\]. La brecha es entonces una comparación en condiciones justas, con pocas etiquetas y un test externo congelado, de embeddings congelados de un modelo fundacional frente a uno general y de un clasificador cuántico simulado frente a uno clásico ajustado.

El objetivo general es comparar, con el 1 %, 10 % y 100 % de las etiquetas y un test externo congelado (PAPILA), el rendimiento de embeddings congelados de RETFound y de DINOv2 y de clasificadores clásicos y cuánticos simulados en el tamizaje de glaucoma referible. Los objetivos específicos son:

1.  Medir el AUC y la sensibilidad a 95 % de especificidad de RETFound y de DINOv2 con regresión logística, con 5 semillas y en tres fracciones de etiquetas, sobre PAPILA.

2.  Contrastar una máquina de vectores de soporte (SVM) con kernel cuántico simulado (QSVM, de 4, 6 y 8 qubits) con una SVM de kernel de base radial (SVM-RBF) ajustada con el mismo presupuesto de 16 combinaciones de hiperparámetros, con el 1 % y el 10 % de las etiquetas.

3.  Controlar la fuga entre entrenamiento y prueba con duplicados exactos y casi-duplicados, y publicar el protocolo, el código y una app educativa de revisión de calidad de imagen.

Las contribuciones son: (i) una comparación con 5 semillas y un test externo congelado que no proviene de EyePACS; (ii) una comparación QSVM--clásico con los mismos subconjuntos, la misma dimensión del análisis de componentes principales (PCA) y el mismo presupuesto de ajuste; (iii) una app web educativa, no diagnóstica, que revisa la calidad de la foto en el navegador y no guarda imágenes; (iv) código y particiones públicos para reproducir cada cifra.

# Trabajos relacionados

**Glaucoma: validación externa y robustez.** Una revisión sistemática reciente \[1\] recoge la variedad de métodos de aprendizaje profundo aplicados al glaucoma en fotografías de fondo de ojo. Probar un sistema fuera de su centro de origen es el paso que más importa: la validación externa de un sistema ya publicado, en cohortes reales de varios hospitales, mostró un AUC menor en la subpoblación con miopía alta que en las cohortes generales \[2\]. REFUGE \[10\] propuso un marco unificado de evaluación para glaucoma, y AIROGS \[11\] planteó el tamizaje de glaucoma referible con énfasis en la robustez y usó, entre sus métricas, la sensibilidad a 95 % de especificidad.

**Modelos fundacionales frente a modelos generales.** RETFound \[3\] es un ViT-Large preentrenado con autoencoders enmascarados sobre imágenes de retina sin etiquetas, que se adapta a distintas tareas con menos ejemplos etiquetados. DINOv2 \[4\] es el equivalente de propósito general, entrenado sobre imágenes naturales; compararlos con el mismo tamaño de modelo aísla el efecto del dominio de preentrenamiento. Al ajustar ambos modelos, DINOv2 superó en general a RETFound en enfermedades oculares, incluido el glaucoma, y RETFound fue mejor en enfermedades sistémicas; las tendencias se mantuvieron con el 10 % de los datos de ajuste \[5\]. En glaucoma, el rendimiento de RETFound mejoró al aumentar el número de fotografías de entrenamiento y de ciclos \[12\]. Todos estos trabajos ajustan el modelo completo; aquí se congelan los embeddings y solo se entrena un clasificador ligero, que es el escenario más barato en etiquetas y en cómputo.

**Calidad de imagen.** La calidad de la fotografía es un paso previo habitual en el tamizaje. EyeQ \[13\] aporta etiquetas de calidad (buena, usable, rechazada) para 28 792 imágenes de EyePACS. Este trabajo usa reglas simples en el navegador y deja como trabajo futuro un modelo ligero, como MobileNetV3 \[14\], entrenado con EyeQ.

**Kernels cuánticos.** Un kernel cuántico codifica cada muestra en un estado de varios qubits y compara las muestras por fidelidad \[6\], \[7\]. Al aumentar los qubits los valores del kernel pueden concentrarse exponencialmente \[15\], lo que favorece usar pocos. Las comparativas empíricas encuentran que los modelos clásicos rinden igual o mejor \[8\]; con características congeladas de ResNet18 en imagen médica, el mejor kernel cuántico simulado no superó al mejor clásico en ninguna de las 24 comparaciones por semilla \[9\]. Por eso este protocolo exige que el QSVM compita contra un SVM-RBF ajustado, en la misma dimensión y con el mismo presupuesto de búsqueda.

**Fuga de datos y reporte.** Medir la fuga entre entrenamiento y prueba cuando no hay identificadores de paciente ha motivado propuestas recientes \[16\]. Además, una similitud alta entre imágenes puede deberse a fuentes compartidas y no a copias del mismo ojo, por lo que los detectores deben interpretarse con cautela. Como guía para reportar datos, particiones y métricas se usa CLAIM \[17\].

**Brecha.** Los estudios previos ajustan el modelo completo, comparan sobre un solo conjunto o no controlan que el rival clásico tenga el mismo presupuesto de ajuste que el cuántico. Falta una comparación con embeddings congelados, pocas etiquetas, un test externo con identificador de paciente y reporte explícito de la fuga entre particiones. Este trabajo la propone.

# Metodología

## Datos

El estudio usa cuatro conjuntos (Tabla I).

  *Conjunto*                *Papel en el estudio*                                   *Imágenes*                            *ID de paciente*
  ------------------------- ------------------------------------------------------- ------------------------------------- -----------------------------
  EyePACS-AIROGS-light v2   Entrenamiento, validación y test interno (secundario)   9540: 8000 / 770 / 770, balanceadas   No trae
  PAPILA                    Test externo (resultado principal)                      488 (420 sin sospechosos)             Sí, ambos ojos por paciente
  RFMiD                     Fuera de alcance (DMAE)                                 3200: 1920 / 640 / 640                No establecido
  EyeQ                      Reservado para un modelo de calidad (trabajo futuro)    28 792 etiquetas de calidad           Agrupación sin verificar

  : Tabla I. Conjuntos de datos del estudio

**Glaucoma, entrenamiento.** EyePACS-AIROGS-light v2 \[18\]: 9540 imágenes de $512\times512$ derivadas del conjunto de entrenamiento del reto AIROGS \[11\], con dos clases (glaucoma referible, RG; no referible, NRG). Se respeta su partición publicada: 8000 imágenes de entrenamiento, 770 de validación y 770 de prueba, balanceadas por clase (Fig. 2). El conjunto no trae identificador de paciente, por lo que no se puede garantizar que los dos ojos de una persona queden en la misma partición (Sección VI-C).

**Glaucoma, test externo.** PAPILA \[19\] trae ambos ojos de cada paciente con diagnóstico clínico (sano, glaucoma o sospechoso). De los conjuntos públicos de glaucoma que compara su artículo, solo PAPILA incluye ambos ojos del mismo paciente, lo que permite agrupar por paciente; ACRIMA \[20\] y REFUGE \[10\] no traen esa información. Se usa en binario, glaucoma frente a sano, y se excluyen los sospechosos. PAPILA tiene 488 imágenes de 244 pacientes (333 sanas, 87 con glaucoma, 68 sospechosas); sin los sospechosos quedan 420 imágenes de 210 pacientes (Fig. 3b). No proviene de EyePACS y no se usa para ninguna decisión de entrenamiento.

**Alcance.** La DMAE queda fuera del modelo: RFMiD \[21\] solo tiene 100 casos de DMAE en entrenamiento, así que con el 1 % de las etiquetas habría un caso positivo, y no se contó con un test externo de DMAE como ADAM \[22\]. Se deja como trabajo futuro.

**Particiones.** Las particiones usadas se exportan a `results/splits/splits.csv` (ruta dentro de cada conjunto, partición, etiqueta, paciente y ojo cuando existen, y MD5 del archivo), con su SHA-256 en `partition_audit.json`. Los duplicados exactos se buscan por MD5 entre todas las imágenes usadas. Los casi-duplicados se buscan por similitud coseno entre embeddings y se descartan de los conjuntos de prueba (Sección III-D).

## Preprocesamiento y embeddings

Cada imagen se recorta al círculo de la retina (se elimina el borde negro), se redimensiona a $224\times224$ y se normaliza como indica el repositorio de RETFound. Los embeddings se extraen una sola vez con cada modelo congelado y se guardan en disco. Todos los experimentos parten de esos archivos.

- **RETFound** \[3\]: ViT-Large preentrenado con MAE sobre fotografías de fondo de ojo (`RETFound_mae_natureCFP`).

- **DINOv2** \[4\]: ViT-L/14, preentrenado sobre imágenes naturales. Se elige el mismo tamaño de modelo para que la comparación aísle el dominio de preentrenamiento.

## Presupuesto de etiquetas

Para cada fracción $f \in \{1\%, 10\%, 100\%\}$ y semilla $s \in \{0,\dots,4\}$ se toma un subconjunto estratificado del conjunto de entrenamiento. Cada subconjunto se identifica por el SHA-256 de sus rutas ordenadas. Los dos embeddings y todos los clasificadores usan exactamente el mismo subconjunto para cada $(f, s)$. Con 8000 imágenes de entrenamiento, las fracciones equivalen a 80, 800 y 8000 imágenes (Fig. 3a).

## Casi-duplicados

Se calcula la similitud coseno entre cada imagen de prueba y todas las de entrenamiento, sobre embeddings de RETFound centrados con la media del entrenamiento. Las imágenes de prueba con similitud $\geq 0,95$ frente a alguna de entrenamiento se excluyen y se listan en `results/near_duplicates.csv`. Como detectar la fuga sin identificadores de paciente es un problema abierto \[16\], y una similitud alta puede reflejar fuentes compartidas y no copias del mismo ojo, se reporta cuántas imágenes se excluyen en cada test. Como análisis de sensibilidad, añadido después de ver la proporción excluida (Sección V-B), todo el protocolo se repite sin esta exclusión.

## Métricas y umbral

Se reportan el AUC y la sensibilidad a 95 % de especificidad, una de las métricas del reto AIROGS \[11\]. El umbral se elige en la validación de AIROGS y se aplica sin cambios a la prueba. Como el test externo tiene otra distribución, también se reporta la especificidad realmente obtenida. Cada configuración se repite con 5 semillas; se informan media y desviación estándar, más intervalos por bootstrap de la prueba (1000 remuestreos). El resultado principal es el del test externo. El test interno de AIROGS se reporta como secundario.

## Diseño experimental

La Fig. 1 resume el protocolo y la Tabla II su diseño: dos embeddings, tres fracciones de etiquetas, cinco semillas y tres clasificadores dan 180 configuraciones, cada una evaluada en PAPILA y en la prueba de AIROGS.

![Fig. 1. Protocolo experimental: de los datos a la evaluación. Las cajas azules son pasos de preparación y entrenamiento; la naranja, la evaluación. PCA se ajusta solo con el subconjunto de entrenamiento y $q$ es el número de componentes (y de qubits en el QSVM).](latex/figures/fig1_protocolo.png)

  *Factor*                *Niveles*
  ----------------------- ----------------------------------------------------------------------------------------------
  Embeddings congelados   RETFound, DINOv2 (ViT-L/14)
  Fracción de etiquetas   1 %, 10 % y 100 % (80, 800 y 8000 imágenes)
  Semillas                0, 1, 2, 3 y 4
  Clasificadores          Regresión logística; SVM-RBF y QSVM con PCA a $q \in \{4, 6, 8\}$ (QSVM solo con 1 % y 10 %)
  Configuraciones         180, cada una evaluada en PAPILA y en la prueba de AIROGS
  Métricas                AUC, sensibilidad a 95 % de especificidad y especificidad obtenida

  : Tabla II. Diseño experimental

# Implementación

## Clasificadores

- **Regresión logística** sobre el embedding completo, con $C$ elegido en validación.

- **SVM-RBF** sobre PCA a $q \in \{4, 6, 8\}$ componentes. El PCA se ajusta solo con el subconjunto de entrenamiento. $C$ y $\gamma$ se eligen en validación.

- **QSVM**: SVM con kernel de fidelidad $$\begin{equation}
  k(x, x') = \left|\langle \psi(x) | \psi(x') \rangle\right|^{2},
  \end{equation}$$ donde $\psi$ es el mapa de características ZZ de \[6\] con dos repeticiones sobre $q$ qubits, aplicado a las mismas componentes principales escaladas a $[0, \pi]$ y multiplicadas por un ancho de banda $b$, que se ajusta en validación. Se usan a lo sumo 8 qubits, lejos del régimen donde el kernel se concentra \[15\]. Como las compuertas de fase son diagonales, cada muestra se simula una sola vez como vector de estado exacto (NumPy) y el kernel es un producto de matrices; la implementación se verifica contra una construcción con matrices explícitas de cada compuerta. $b \in \{0,1;\ 0,2;\ 0,5;\ 1\}$ y $C$ se eligen en validación: 16 combinaciones, igual que el SVM-RBF (4 valores de $C$ $\times$ 4 de $\gamma$). Por costo, el QSVM se evalúa solo con el 1 % y el 10 % de las etiquetas.

El kernel (1) se evalúa sobre las mismas componentes principales que usa el SVM-RBF, de modo que la comparación solo cambia el kernel.

## Entorno y verificación

Todo el protocolo está implementado en un repositorio público de Python (NumPy, scikit-learn y PyTorch). Un notebook de Kaggle con GPU descarga los datos, extrae los embeddings, corre los experimentos y escribe los CSV de resultados; los resultados de esta versión se obtuvieron con el mismo código (`src/pipeline.py`) en una PC con una GPU NVIDIA GTX 1060 de 6 GB, con los embeddings en precisión simple. Las tablas y figuras de resultados se generan desde esos CSV, sin edición manual. Lo siguiente está verificado con pruebas automáticas:

- **Simulación cuántica.** El kernel ZZ se comparó con una construcción independiente, compuerta por compuerta con matrices explícitas, y coincide hasta $10^{-10}$. La matriz de kernel resultante es simétrica, semidefinida positiva y con diagonal 1.

- **Flujo completo.** Una ejecución de extremo a extremo con embeddings sintéticos produce un CSV que pasa el validador del protocolo. El validador rechaza un test que venga de EyePACS, un umbral elegido en el test, semillas faltantes y pares QSVM--SVM-RBF que no compartan subconjunto o dimensión.

- **Resultados reales.** El CSV de resultados de esta versión pasa el mismo validador del protocolo.

- **Test externo.** El lector de PAPILA se probó sobre la versión publicada en figshare y recupera las 488 imágenes y sus diagnósticos (Sección III-A).

- **Control de calidad de la app.** Las reglas del navegador se probaron con cuatro fotos de PAPILA y con versiones degradadas de cada una. Las cuatro originales pasan; las ocho degradadas (oscurecidas o desenfocadas) se rechazan.

## App educativa y consideraciones éticas

La app guía a la persona en pocos pasos: subir una foto, revisar su calidad en el navegador con reglas simples (que se vea la retina, brillo, contraste y nitidez), ver un resultado en forma de semáforo (Bajo / Revisar / Derivar) y leer una ficha educativa sobre glaucoma y DMAE. El modelo de la app es la regresión logística sobre RETFound con el 100 % de las etiquetas. Derivar corresponde al umbral de 95 % de especificidad en validación y Revisar al de 90 % de sensibilidad. Indica en pantalla que es educativa y no diagnóstica, y no guarda imágenes. El módulo de calidad funciona en el navegador; el modelo de riesgo y sus umbrales, exportados por la ejecución de esta versión, están en `app/model/`. Los umbrales son provisionales hasta que los revisen profesores de ingeniería biomédica, y la app lo indica. RETFound se usa bajo su licencia CC BY-NC 4.0, sin fines comerciales.

## Disponibilidad de código y datos

El código, las particiones (`results/splits/`), los CSV de resultados (`results/model_performance.csv`, `internal_performance.csv`, `near_duplicates.csv` y los del análisis sin exclusión) y los scripts que generan las tablas y figuras están en el repositorio del proyecto \[23\]. Las imágenes no se redistribuyen; cada conjunto se obtiene de su fuente original.

# Resultados

## Descripción de los datos

La Fig. 2 muestra las imágenes por partición y clase de EyePACS-AIROGS-light v2: 4000 por clase en entrenamiento y 385 por clase en validación y en prueba. La Fig. 3 muestra el presupuesto de etiquetas (40, 400 y 4000 imágenes por clase para el 1, 10 y 100 %) y la composición de PAPILA (333 sanas, 87 con glaucoma y 68 sospechosas excluidas).

![Fig. 2. Imágenes por partición y clase en EyePACS-AIROGS-light v2 (RG: glaucoma referible; NRG: no referible).](latex/figures/fig2_particiones.png)

![Fig. 3. (a) Presupuesto de etiquetas: imágenes por clase en cada fracción del entrenamiento (cálculo de diseño, no muestras ni resultados). (b) Composición de PAPILA; los sospechosos se excluyen del test.](latex/figures/fig3_etiquetas_papila.png)

## Duplicados y casi-duplicados

No se encontraron duplicados exactos por MD5 entre las 9960 imágenes usadas (AIROGS-light v2 y PAPILA sin sospechosos). La regla de casi-duplicados excluyó 590 de las 770 imágenes del test interno (291 NRG y 299 RG) y 220 de las 420 de PAPILA (180 sanas y 40 con glaucoma). El análisis principal usa entonces 200 imágenes de PAPILA (47 con glaucoma) y 180 del test interno (86 RG). La Sección VI-B discute esta regla y la Sección V-D repite el análisis sin ella.

## Rendimiento en PAPILA (resultado principal)

La Tabla III resume el AUC y la sensibilidad a 95 % de especificidad en PAPILA, y la Fig. 4 muestra el AUC por fracción de etiquetas. La regresión logística sobre el embedding completo fue el mejor clasificador en las seis combinaciones de embedding y fracción: con RETFound alcanzó 0,829, 0,903 y 0,850 de AUC con el 1, 10 y 100 % de las etiquetas, y con DINOv2, 0,814, 0,856 y 0,876. Los clasificadores sobre 4 a 8 componentes principales quedaron por debajo; el mejor fue el SVM-RBF sobre DINOv2 (0,800 con $q=8$ y el 10 %), y con RETFound y el 100 % el SVM-RBF quedó entre 0,343 y 0,397. La sensibilidad a 95 % de especificidad fue baja con todos los clasificadores: con regresión logística, entre 0,260 y 0,302, con una especificidad obtenida entre 0,933 y 1,000.

**Tabla III. Resultados en PAPILA (test externo, 200 imágenes): media $\pm$ DE sobre 5 semillas**

| Clasificador | RETFound 1 % | RETFound 10 % | RETFound 100 % | DINOv2 1 % | DINOv2 10 % | DINOv2 100 % |
|---|---|---|---|---|---|---|
| *AUC* |  |  |  |  |  |  |
| LR (embedding completo) | 0,829 ± 0,050 | 0,903 ± 0,016 | 0,850 ± 0,000 | 0,814 ± 0,040 | 0,856 ± 0,028 | 0,876 ± 0,000 |
| SVM-RBF (q=4) | 0,684 ± 0,066 | 0,435 ± 0,044 | 0,397 ± 0,000 | 0,727 ± 0,065 | 0,682 ± 0,046 | 0,664 ± 0,000 |
| SVM-RBF (q=6) | 0,602 ± 0,105 | 0,549 ± 0,132 | 0,343 ± 0,000 | 0,769 ± 0,092 | 0,778 ± 0,009 | 0,756 ± 0,000 |
| SVM-RBF (q=8) | 0,640 ± 0,099 | 0,589 ± 0,134 | 0,361 ± 0,000 | 0,784 ± 0,053 | 0,800 ± 0,016 | 0,708 ± 0,000 |
| QSVM (q=4) | 0,606 ± 0,105 | 0,500 ± 0,090 | — | 0,682 ± 0,081 | 0,634 ± 0,084 | — |
| QSVM (q=6) | 0,556 ± 0,058 | 0,466 ± 0,120 | — | 0,655 ± 0,163 | 0,720 ± 0,046 | — |
| QSVM (q=8) | 0,505 ± 0,086 | 0,447 ± 0,116 | — | 0,669 ± 0,120 | 0,706 ± 0,061 | — |
| *Sensibilidad a 95 % de especificidad (umbral elegido en la validación de AIROGS)* |  |  |  |  |  |  |
| LR (embedding completo) | 0,277 ± 0,394 | 0,302 ± 0,129 | 0,298 ± 0,000 | 0,260 ± 0,079 | 0,294 ± 0,065 | 0,277 ± 0,000 |
| SVM-RBF (q=4) | 0,000 ± 0,000 | 0,204 ± 0,387 | 0,000 ± 0,000 | 0,102 ± 0,094 | 0,060 ± 0,049 | 0,064 ± 0,000 |
| SVM-RBF (q=6) | 0,064 ± 0,064 | 0,183 ± 0,296 | 0,000 ± 0,000 | 0,234 ± 0,233 | 0,204 ± 0,107 | 0,298 ± 0,000 |
| SVM-RBF (q=8) | 0,060 ± 0,133 | 0,277 ± 0,382 | 0,021 ± 0,000 | 0,277 ± 0,199 | 0,285 ± 0,073 | 0,404 ± 0,000 |
| QSVM (q=4) | 0,051 ± 0,114 | 0,315 ± 0,355 | — | 0,072 ± 0,078 | 0,064 ± 0,040 | — |
| QSVM (q=6) | 0,000 ± 0,000 | 0,004 ± 0,010 | — | 0,153 ± 0,202 | 0,153 ± 0,102 | — |
| QSVM (q=8) | 0,000 ± 0,000 | 0,068 ± 0,152 | — | 0,128 ± 0,107 | 0,170 ± 0,104 | — |

*Con el 100 % de las etiquetas las cinco semillas usan el mismo subconjunto, por eso la DE es 0. El QSVM solo se evalúa con el 1 % y el 10 %. Generado desde `results/model_performance.csv` por `src/make_tables.py`.*

![Fig. 4. AUC en PAPILA por fracción de etiquetas (media $\pm$ DE sobre 5 semillas). PCA-$q$ indica el número de componentes principales (y de qubits en el QSVM).](latex/figures/fig4_auc_papila.png)

La Tabla IV da las diferencias pareadas por semilla, con el mismo subconjunto de entrenamiento. Con regresión logística, RETFound superó a DINOv2 con el 1 % ($+0,015 \pm 0,038$) y el 10 % ($+0,047 \pm 0,032$) y quedó por debajo con el 100 % ($-0,025$). El QSVM quedó por debajo del SVM-RBF en 11 de las 12 combinaciones de embedding, fracción y $q$; la única diferencia positiva ($+0,065 \pm 0,102$) fue con RETFound, $q=4$ y el 10 %. La Tabla V da los intervalos de confianza al 95 % por bootstrap con el 100 % de las etiquetas.

**Tabla IV. Diferencias pareadas de AUC en PAPILA (media $\pm$ DE sobre 5 semillas)**

| Contraste | 1 % | 10 % | 100 % |
|---|---|---|---|
| *RETFound — DINOv2 (regresión logística)* |  |  |  |
| LR | +0,015 ± 0,038 | +0,047 ± 0,032 | −0,025 ± 0,000 |
| *QSVM — SVM-RBF* |  |  |  |
| DINOv2, q=4 | −0,045 ± 0,060 | −0,047 ± 0,079 | — |
| RETFound, q=4 | −0,079 ± 0,065 | +0,065 ± 0,102 | — |
| DINOv2, q=6 | −0,114 ± 0,095 | −0,058 ± 0,039 | — |
| RETFound, q=6 | −0,046 ± 0,098 | −0,083 ± 0,079 | — |
| DINOv2, q=8 | −0,115 ± 0,100 | −0,093 ± 0,055 | — |
| RETFound, q=8 | −0,135 ± 0,065 | −0,143 ± 0,111 | — |

**Tabla V. Regresión logística con el 100 % de las etiquetas**

| Test | Embedding | AUC [IC 95 %] | Sens. | Esp. | n (pos.) |
|---|---|---|---|---|---|
| PAPILA | RETFound | 0,850 [0,785; 0,902] | 0,298 | 0,993 | 200 (47) |
| PAPILA | DINOv2 | 0,876 [0,816; 0,926] | 0,277 | 1,000 | 200 (47) |
| AIROGS | RETFound | 0,917 [0,879; 0,955] | 0,791 | 0,894 | 180 (86) |
| AIROGS | DINOv2 | 0,878 [0,828; 0,924] | 0,605 | 0,851 | 180 (86) |

*Sens.: sensibilidad con el umbral de 95 % de especificidad elegido en validación. Esp.: especificidad obtenida en el test. IC por bootstrap de imágenes (1000 remuestreos).*

## Test interno y análisis sin exclusión

En el test interno de AIROGS (secundario), la regresión logística alcanzó 0,779, 0,880 y 0,917 de AUC con RETFound y 0,771, 0,850 y 0,878 con DINOv2 (1, 10 y 100 %). Sin excluir casi-duplicados, en PAPILA (420 imágenes, 87 con glaucoma) la regresión logística obtuvo 0,784, 0,869 y 0,824 con RETFound y 0,763, 0,806 y 0,814 con DINOv2; las diferencias pareadas RETFound -- DINOv2 fueron $+0,021 \pm 0,034$, $+0,063 \pm 0,027$ y $+0,010$, y el QSVM siguió por debajo del SVM-RBF en 11 de las 12 comparaciones. Las tablas completas de ambos análisis están en `paper/tables/` del repositorio \[23\].

# Discusión

## Respuesta a las preguntas de análisis

**RETFound frente a DINOv2 según las etiquetas.** Con regresión logística, la ventaja de RETFound en PAPILA no crece de forma monótona al reducir las etiquetas: es mayor con el 10 % ($+0,047 \pm 0,032$), menor que la dispersión entre semillas con el 1 % ($+0,015 \pm 0,038$) y negativa con el 100 % ($-0,025$). Sin la exclusión de casi-duplicados el patrón se mantiene con el 1 % y el 10 % ($+0,021$ y $+0,063$), y con el 100 % la diferencia es pequeña y cambia de signo ($+0,010$). El preentrenamiento en retina ayuda con pocas etiquetas, pero con todas ellas un modelo general del mismo tamaño lo iguala, en línea con lo observado al ajustar ambos modelos \[5\].

**Test interno frente a externo.** Con el 100 % de las etiquetas, RETFound supera a DINOv2 en el test interno (0,917 frente a 0,878) pero no en PAPILA (0,850 frente a 0,876). La ventaja de RETFound se pierde fuera de EyePACS, lo que es coherente con el posible solapamiento con su preentrenamiento (Sección VI-C), aunque en PAPILA los intervalos de ambos modelos se solapan (Tabla V).

**QSVM frente a SVM-RBF.** El QSVM quedó por debajo del SVM-RBF ajustado en 11 de 12 combinaciones, y la única diferencia positiva es menor que su dispersión entre semillas: es un empate o una desventaja, como en las comparativas previas \[8\], \[9\]. Además, ambos quedan muy por debajo de la regresión logística sobre el embedding completo, y con RETFound el SVM-RBF con el 100 % queda por debajo del azar (0,343 a 0,397): las primeras componentes principales de RETFound no conservan la señal de glaucoma. En este escenario pesa más reducir el embedding a pocas componentes, que es lo que exige un QSVM simulable, que la elección del kernel.

## Umbral y regla de casi-duplicados

**Umbral.** El umbral de 95 % de especificidad elegido en la validación de AIROGS fue conservador en PAPILA: con regresión logística la especificidad obtenida estuvo entre 0,933 y 1,000 y la sensibilidad no pasó de 0,302. En el test interno, el mismo umbral dio 0,791 de sensibilidad con RETFound y 0,894 de especificidad. El cambio de cámara, población y definición de clase desplaza las puntuaciones, así que un umbral fijo no se traslada entre centros; para tamizaje habría que recalibrarlo con datos locales.

**Regla de casi-duplicados.** La regla de coseno $\geq 0,95$ sobre embeddings de RETFound excluyó 220 de las 420 imágenes de PAPILA, aunque PAPILA no comparte origen con EyePACS. La mediana de la similitud máxima con el entrenamiento fue 0,951 en PAPILA, y la misma regla sobre embeddings de DINOv2 no excluye ninguna imagen de PAPILA (y 167 del test interno, frente a 590). La regla mide entonces sobre todo la concentración del espacio de RETFound y no copias del mismo ojo; en el test interno, que DINOv2 también marque imágenes sugiere que ahí sí hay fotos muy parecidas entre particiones. Como las conclusiones con el 1 % y el 10 % se mantienen sin la exclusión, el hallazgo principal no depende de esta regla, pero el umbral de similitud debería calibrarse para cada modelo.

## Limitaciones

- **Sin identificador de paciente en AIROGS-light v2.** Se respetó la partición publicada, pero los dos ojos de una persona pueden estar en entrenamiento y en prueba. Esto puede inflar el test interno; el test externo no se ve afectado. Detectar esa fuga sin identificadores es un problema abierto, y el control por casi-duplicados no la elimina.

- **Posible solapamiento con el preentrenamiento de RETFound.** RETFound se preentrenó en parte con imágenes de EyePACS de Kaggle \[3\], la misma fuente de AIROGS y EyeQ. Si hay imágenes compartidas, RETFound sale favorecido en el test interno. Por eso la conclusión principal se basa en un test externo que no viene de EyePACS.

- **El QSVM es simulado.** No se ejecutó en hardware cuántico; los resultados no dicen nada sobre ruido ni costo real.

- **Pocas semillas y test pequeño.** Cinco semillas dan una idea de la dispersión, no una prueba estadística fuerte. Con el 100 % de las etiquetas las cinco semillas comparten el subconjunto, así que su dispersión refleja solo al clasificador. PAPILA es pequeña, así que los intervalos del test externo son anchos. Además, el bootstrap remuestrea imágenes y no pacientes; como PAPILA trae dos ojos por paciente, puede subestimar la incertidumbre.

- **Etiquetas de origen.** Las etiquetas RG/NRG y ARMD son las publicadas por cada conjunto; no se readjudicaron. La definición de "sano" varía entre los conjuntos públicos, así que NRG (no referible) y "sano" de PAPILA (diagnóstico clínico) no son equivalentes, y el cambio de etiqueta entre entrenamiento y test externo puede afectar el rendimiento.

- **Regla de casi-duplicados y tamaño efectivo.** La regla fijada en el protocolo dejó 200 imágenes de PAPILA (47 con glaucoma) en el análisis principal, lo que ensancha los intervalos. El análisis sin exclusión se agregó después de ver la proporción excluida, así que se reporta como secundario.

- **Una sola ejecución local.** Los embeddings se extrajeron una vez en una GPU GTX 1060 y en precisión simple; otra GPU o precisión puede cambiar levemente los últimos decimales.

# Conclusiones y trabajo futuro

**Objetivo general.** En PAPILA, la mejor opción fue la regresión logística sobre el embedding completo: RETFound rindió más con pocas etiquetas (AUC 0,903 con el 10 %) y DINOv2 lo igualó o superó con todas (0,876 frente a 0,850). Los clasificadores sobre 4 a 8 componentes principales, clásico o cuántico, quedaron por debajo.

**Objetivo específico 1.** Con regresión logística, el AUC en PAPILA fue 0,829, 0,903 y 0,850 para RETFound y 0,814, 0,856 y 0,876 para DINOv2 con el 1, 10 y 100 % de las etiquetas. La sensibilidad a 95 % de especificidad fue de 0,260 a 0,302, porque el umbral fijado en AIROGS no se trasladó a PAPILA.

**Objetivo específico 2.** El QSVM simulado no superó al SVM-RBF ajustado con el mismo subconjunto, dimensión y presupuesto: quedó por debajo en 11 de 12 comparaciones pareadas, y la única diferencia positiva está dentro de la dispersión entre semillas.

**Objetivo específico 3.** Se cumplió: no hubo duplicados exactos entre las imágenes usadas, la regla de casi-duplicados se aplicó y se reportó (590 imágenes del test interno y 220 de PAPILA) junto con un análisis sin exclusión, y el código, las particiones, los resultados y la app educativa están publicados.

**Trabajo futuro.** Quedan: (i) recalibrar el umbral con datos del centro donde se use y probarlo en otro test externo; (ii) calibrar la regla de casi-duplicados para cada modelo, por ejemplo con pares verificados; (iii) evaluar kernels sobre más componentes o sobre el embedding completo; (iv) la DMAE con un test externo; (v) un modelo ligero de calidad entrenado con EyeQ y ejecutado en el navegador; (vi) calibrar las probabilidades y validar con pruebas de sanidad un eventual mapa de calor; (vii) una partición por paciente en el entrenamiento; (viii) el QSVM en hardware real; y (ix) la validación clínica de los umbrales.

# Referencias

1.  X. C. Ling et al., "Deep learning in glaucoma detection and progression prediction: A systematic review and meta-analysis," *Biomedicines*, vol. 13, no. 2, Art. no. 420, 2025, doi: 10.3390/biomedicines13020420.

2.  X. Qian et al., "External validation of a deep learning detection system for glaucomatous optic neuropathy: A real-world multicentre study," *Eye*, vol. 37, no. 18, pp. 3813--3818, 2023, doi: 10.1038/s41433-023-02622-9.

3.  Y. Zhou et al., "A foundation model for generalizable disease detection from retinal images," *Nature*, vol. 622, no. 7981, pp. 156--163, 2023, doi: 10.1038/s41586-023-06555-x.

4.  M. Oquab et al., "DINOv2: Learning robust visual features without supervision," *Trans. Mach. Learn. Res.*, 2024, arXiv:2304.07193.

5.  Q. Hou et al., "Can a natural image-based foundation model outperform a retina-specific model in detecting ocular and systemic diseases?" *Ophthalmol. Sci.*, vol. 6, no. 1, Art. no. 100923, 2026, doi: 10.1016/j.xops.2025.100923.

6.  V. Havlı́ček et al., "Supervised learning with quantum-enhanced feature spaces," *Nature*, vol. 567, no. 7747, pp. 209--212, 2019, doi: 10.1038/s41586-019-0980-2.

7.  M. Schuld and N. Killoran, "Quantum machine learning in feature Hilbert spaces," *Phys. Rev. Lett.*, vol. 122, no. 4, Art. no. 040504, 2019, doi: 10.1103/PhysRevLett.122.040504.

8.  J. Bowles, S. Ahmed, and M. Schuld, "Better than classical? The subtle art of benchmarking quantum machine learning models," arXiv:2403.07059, 2024.

9.  M. U. Hashmi, M. A. Hashmi, M. Ali, and R. Sarwar, "Do quantum kernels improve medical image classification? A leakage-controlled benchmark against classical RBF-SVM," *J. Imaging Inform. Med.*, 2026, doi: 10.1007/s10278-026-02270-x.

10. J. I. Orlando et al., "REFUGE challenge: A unified framework for evaluating automated methods for glaucoma assessment from fundus photographs," *Med. Image Anal.*, vol. 59, Art. no. 101570, 2020, doi: 10.1016/j.media.2019.101570.

11. C. de Vente et al., "AIROGS: Artificial intelligence for robust glaucoma screening challenge," *IEEE Trans. Med. Imag.*, vol. 43, no. 1, pp. 542--557, 2024, doi: 10.1109/TMI.2023.3313786.

12. B. Chuter et al., "Evaluating a foundation artificial intelligence model for glaucoma detection using color fundus photographs," *Ophthalmol. Sci.*, vol. 5, no. 1, Art. no. 100623, 2025, doi: 10.1016/j.xops.2024.100623.

13. H. Fu et al., "Evaluation of retinal image quality assessment networks in different color-spaces," in *Proc. Med. Image Comput. Comput.-Assist. Intervent. (MICCAI)*, 2019, arXiv:1907.05345.

14. A. Howard et al., "Searching for MobileNetV3," in *Proc. IEEE/CVF Int. Conf. Comput. Vis. (ICCV)*, 2019, pp. 1314--1324, doi: 10.1109/ICCV.2019.00140.

15. S. Thanasilp, S. Wang, M. Cerezo, and Z. Holmes, "Exponential concentration in quantum kernel methods," *Nat. Commun.*, vol. 15, Art. no. 5200, 2024, doi: 10.1038/s41467-024-49287-w.

16. G. Uçar, "Measuring data leakage in the absence of patient identifiers: A public kidney CT benchmark and a transferable screen," *J. Imaging Inform. Med.*, 2026, doi: 10.1007/s10278-026-02430-z.

17. A. S. Tejani et al., "Checklist for artificial intelligence in medical imaging (CLAIM): 2024 update," *Radiol. Artif. Intell.*, vol. 6, no. 4, Art. no. e240300, 2024, doi: 10.1148/ryai.240300.

18. R. Kiefer, "Glaucoma dataset: EyePACS-AIROGS-light-V2," Kaggle, 2023. \[Online\]. Available: <https://www.kaggle.com/datasets/deathtrooper/glaucoma-dataset-eyepacs-airogs-light-v2>

19. O. Kovalyk, J. Morales-Sánchez, R. Verdú-Monedero, I. Sellés-Navarro, A. Palazón-Cabanes, and J.-L. Sancho-Gómez, "PAPILA: Dataset with fundus images and clinical data of both eyes of the same patient for glaucoma assessment," *Sci. Data*, vol. 9, Art. no. 291, 2022, doi: 10.1038/s41597-022-01388-1.

20. A. Diaz-Pinto, S. Morales, V. Naranjo, T. Köhler, J. M. Mossi, and A. Navea, "CNNs for automatic glaucoma assessment using fundus images: An extensive validation," *Biomed. Eng. Online*, vol. 18, Art. no. 29, 2019, doi: 10.1186/s12938-019-0649-y.

21. S. Pachade et al., "Retinal fundus multi-disease image dataset (RFMiD)," IEEE DataPort, 2020. \[Online\]. Available: <https://doi.org/10.21227/s3g7-st65>

22. H. Fang et al., "ADAM challenge: Detecting age-related macular degeneration from fundus images," *IEEE Trans. Med. Imag.*, vol. 41, no. 10, pp. 2828--2847, 2022, doi: 10.1109/TMI.2022.3172773.

23. G. S. Montaño Cruz, F. S. García Lavado, and F. J. Ramírez La Torre, "Paper-tamizaje-de-glaucoma-con-retina-RETFound-y-QSVM," GitHub repository, 2026. \[Online\]. Available: <https://github.com/sammyragarcia/Paper-tamizaje-de-glaucoma-con-retina-RETFound-y-QSVM>
