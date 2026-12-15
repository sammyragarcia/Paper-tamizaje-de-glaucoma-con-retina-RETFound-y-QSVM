<!--
Fuente en Markdown del preprint. La versión IEEE es paper/latex/preprint.tex y ambas dicen lo mismo.
Ninguna cifra de rendimiento se escribe a mano: sale de results/*.csv vía src/make_tables.py.
Esta versión no reporta métricas de rendimiento porque los experimentos sobre datos reales no se ejecutaron.
-->

# Embeddings de RETFound y kernels cuánticos simulados para el tamizaje de glaucoma con pocas etiquetas

Giano Sebastian Montaño Cruz (a20212662@pucp.edu.pe, ORCID 0009-0003-5670-2706), Francesca Sammyra García Lavado (a20216533@pucp.edu.pe, ORCID 0009-0006-4656-2334) y Fernando Jaime Ramírez La Torre (a20201858@pucp.edu.pe, ORCID 0009-0009-6534-6663). IEEE Computer Society, Pontificia Universidad Católica del Perú, Lima, Perú.

**Resumen.** Los modelos fundacionales de retina prometen buen rendimiento con pocas etiquetas, y los kernels cuánticos se proponen con frecuencia para conjuntos pequeños. Este trabajo evalúa ambas promesas en el tamizaje de glaucoma referible bajo condiciones controladas. Presentamos un protocolo abierto y reproducible: sobre embeddings congelados de RETFound y de DINOv2 (ViT-L) se entrenan una regresión logística, un SVM-RBF ajustado y un SVM con kernel cuántico simulado (mapa ZZ, 4 a 8 qubits), con el 1 %, 10 % y 100 % de las etiquetas de EyePACS-AIROGS-light v2, cinco semillas y el mismo presupuesto de ajuste para los rivales clásico y cuántico. El resultado principal se mide en PAPILA, un test externo congelado que no proviene de EyePACS, con el AUC y la sensibilidad a 95 % de especificidad; antes de evaluar se descartan los casi-duplicados entre entrenamiento y prueba. Se describen el protocolo, su implementación abierta verificada con pruebas automáticas y una app web educativa, no diagnóstica, que revisa la calidad de la foto en el navegador y no guarda imágenes. Los experimentos de rendimiento sobre los datos reales no se ejecutaron en esta versión, por lo que no se reportan métricas de los clasificadores.

**Palabras clave:** glaucoma, fondo de ojo, modelos fundacionales, aprendizaje con pocas etiquetas, kernels cuánticos, validación externa.

# Introducción

El glaucoma y la degeneración macular asociada a la edad (DMAE) son causas importantes de pérdida visual irreversible, y ambas pueden sospecharse en una fotografía de fondo de ojo. El aprendizaje profundo detecta el glaucoma en estas fotografías con buen rendimiento: un metaanálisis de 48 estudios reporta un área bajo la curva ROC (AUC) agrupada de 0,90 para el diagnóstico con fotografía de fondo de ojo \[1\]. Sin embargo, los sistemas se comportan distinto al probarse fuera de su centro de origen \[2\], y las etiquetas confiables siguen siendo caras porque requieren a un oftalmólogo. En lugares con pocos especialistas, un tamizaje que funcione con pocas etiquetas y se valide en datos externos sería de gran ayuda para decidir a quién derivar.

Los modelos fundacionales de retina, como RETFound \[3\], se preentrenan sin etiquetas con alrededor de 1,6 millones de imágenes de retina y prometen buen rendimiento con pocos ejemplos etiquetados. No es obvio cuánto ganan frente a un modelo de visión general, como DINOv2 \[4\], cuando ambos se usan congelados y solo se entrena un clasificador ligero encima: las comparaciones publicadas ajustan el modelo completo \[5\]. En paralelo, los clasificadores con kernels cuánticos \[6\], \[7\] se proponen a veces para conjuntos pequeños, pero los estudios comparativos recientes encuentran que, frente a líneas base clásicas bien ajustadas, los modelos cuánticos simulados no suelen superarlas \[8\], \[9\]. La brecha es entonces una comparación en condiciones justas, con pocas etiquetas y un test externo congelado, de embeddings congelados de un modelo fundacional frente a uno general y de un clasificador cuántico simulado frente a uno clásico ajustado.

El objetivo general es comparar, con el 1 %, 10 % y 100 % de las etiquetas y un test externo congelado (PAPILA), el rendimiento de embeddings congelados de RETFound y de DINOv2 y de clasificadores clásicos y cuánticos simulados en el tamizaje de glaucoma referible. Los objetivos específicos son:

1.  Medir el AUC y la sensibilidad a 95 % de especificidad de RETFound y de DINOv2 con regresión logística, con 5 semillas y en tres fracciones de etiquetas, sobre PAPILA.

2.  Contrastar una máquina de vectores de soporte (SVM) con kernel cuántico simulado (QSVM, de 4, 6 y 8 qubits) con una SVM de kernel de base radial (SVM-RBF) ajustada con el mismo presupuesto de 16 combinaciones de hiperparámetros, con el 1 % y el 10 % de las etiquetas.

3.  Controlar la fuga entre entrenamiento y prueba con duplicados exactos y casi-duplicados, y publicar el protocolo, el código y una app educativa de revisión de calidad de imagen.

Las contribuciones son: (i) una comparación con 5 semillas y un test externo congelado que no proviene de EyePACS; (ii) una comparación QSVM--clásico con los mismos subconjuntos, la misma dimensión del análisis de componentes principales (PCA) y el mismo presupuesto de ajuste; (iii) una app web educativa, no diagnóstica, que revisa la calidad de la foto en el navegador y no guarda imágenes; (iv) código y particiones públicos para reproducir cada cifra.

# Trabajos relacionados

**Glaucoma: validación externa y robustez.** Una revisión sistemática reciente \[1\] recoge la variedad de métodos de aprendizaje profundo aplicados al glaucoma en fotografías de fondo de ojo. Probar un sistema fuera de su centro de origen es el paso que más importa: la validación externa de un sistema ya publicado, en cohortes reales de varios hospitales, mostró un AUC menor en la subpoblación con miopía alta que en las cohortes generales \[2\]. REFUGE \[10\] propuso un marco unificado de evaluación para glaucoma, y AIROGS \[11\] planteó el tamizaje de glaucoma referible con énfasis en la robustez y usó, entre sus métricas, la sensibilidad a 95 % de especificidad.

**Modelos fundacionales frente a modelos generales.** RETFound \[3\] es un ViT-Large preentrenado con autoencoders enmascarados sobre imágenes de retina sin etiquetas, que se adapta a distintas tareas con menos ejemplos etiquetados. DINOv2 \[4\] es el equivalente de propósito general, entrenado sobre imágenes naturales; compararlos con el mismo tamaño de modelo aísla el efecto del dominio de preentrenamiento. Al ajustar ambos modelos, DINOv2 superó en general a RETFound en enfermedades oculares, incluido el glaucoma, y RETFound fue mejor en enfermedades sistémicas; las tendencias se mantuvieron con el 10 % de los datos de ajuste \[5\]. En glaucoma, el rendimiento de RETFound mejoró al aumentar el número de fotografías de entrenamiento y de ciclos \[12\]. Todos estos trabajos ajustan el modelo completo; aquí se congelan los embeddings y solo se entrena un clasificador ligero, que es el escenario más barato en etiquetas y en cómputo.

**Calidad de imagen.** La calidad de la fotografía es un paso previo habitual en el tamizaje. EyeQ \[13\] aporta etiquetas de calidad (buena, usable, rechazada) para 28 792 imágenes de EyePACS. Este trabajo usa reglas simples en el navegador y deja como trabajo futuro un modelo ligero, como MobileNetV3 \[14\], entrenado con EyeQ.

**Kernels cuánticos.** Un kernel cuántico codifica cada muestra en un estado de varios qubits y compara las muestras por fidelidad \[6\], \[7\]. Al aumentar los qubits los valores del kernel pueden concentrarse exponencialmente \[15\], lo que favorece usar pocos. Las comparativas empíricas encuentran que los modelos clásicos rinden igual o mejor \[8\]; con características congeladas de ResNet18 en imagen médica, el mejor kernel cuántico simulado no superó al mejor clásico en ninguna de las 24 comparaciones por semilla \[9\]. Por eso este protocolo exige que el QSVM compita contra un SVM-RBF ajustado, en la misma dimensión y con el mismo presupuesto de búsqueda.

**Fuga de datos y reporte.** Medir la fuga entre entrenamiento y prueba cuando no hay identificadores de paciente ha motivado propuestas recientes \[16\]. Además, una similitud alta entre imágenes puede deberse a fuentes compartidas y no a copias del mismo ojo, por lo que los detectores deben interpretarse con cautela. Como guía para reportar datos, particiones y métricas se usa CLAIM \[17\].

**Brecha.** Los estudios previos ajustan el modelo completo, comparan sobre un solo conjunto o no controlan que el rival clásico tenga el mismo presupuesto de ajuste que el cuántico. Falta una comparación con embeddings congelados, pocas etiquetas, un test externo con identificador de paciente y reporte explícito de la fuga entre particiones. Este trabajo la propone.

# Metodología

## Datos

El estudio usa cuatro conjuntos (Tabla I).

: Tabla I. Conjuntos de datos del estudio

  *Conjunto*                *Papel en el estudio*                                   *Imágenes*                            *ID de paciente*
  ------------------------- ------------------------------------------------------- ------------------------------------- -----------------------------
  EyePACS-AIROGS-light v2   Entrenamiento, validación y test interno (secundario)   9540: 8000 / 770 / 770, balanceadas   No trae
  PAPILA                    Test externo (resultado principal)                      488 (420 sin sospechosos)             Sí, ambos ojos por paciente
  RFMiD                     Fuera de alcance (DMAE)                                 3200: 1920 / 640 / 640                No establecido
  EyeQ                      Reservado para un modelo de calidad (trabajo futuro)    28 792 etiquetas de calidad           Agrupación sin verificar

**Glaucoma, entrenamiento.** EyePACS-AIROGS-light v2 \[18\]: 9540 imágenes de $512\times512$ derivadas del conjunto de entrenamiento del reto AIROGS \[11\], con dos clases (glaucoma referible, RG; no referible, NRG). Se respeta su partición publicada: 8000 imágenes de entrenamiento, 770 de validación y 770 de prueba, balanceadas por clase (Fig. 2). El conjunto no trae identificador de paciente, por lo que no se puede garantizar que los dos ojos de una persona queden en la misma partición (Sección VI-B).

**Glaucoma, test externo.** PAPILA \[19\] trae ambos ojos de cada paciente con diagnóstico clínico (sano, glaucoma o sospechoso). De los conjuntos públicos de glaucoma que compara su artículo, solo PAPILA incluye ambos ojos del mismo paciente, lo que permite agrupar por paciente; ACRIMA \[20\] y REFUGE \[10\] no traen esa información. Se usa en binario, glaucoma frente a sano, y se excluyen los sospechosos. PAPILA tiene 488 imágenes de 244 pacientes (333 sanas, 87 con glaucoma, 68 sospechosas); sin los sospechosos quedan 420 imágenes de 210 pacientes (Fig. 3b). No proviene de EyePACS y no se usa para ninguna decisión de entrenamiento.

**Alcance.** La DMAE queda fuera del modelo: RFMiD \[21\] solo tiene 100 casos de DMAE en entrenamiento, así que con el 1 % de las etiquetas habría un caso positivo, y no se contó con un test externo de DMAE como ADAM \[22\]. Se deja como trabajo futuro.

**Particiones.** Las particiones se exportan a `splits.csv` con SHA-256 versionado. Los duplicados exactos se buscan por MD5. Los casi-duplicados se buscan por similitud coseno entre embeddings y se descartan de los conjuntos de prueba (Sección III-D).

## Preprocesamiento y embeddings

Cada imagen se recorta al círculo de la retina (se elimina el borde negro), se redimensiona a $224\times224$ y se normaliza como indica el repositorio de RETFound. Los embeddings se extraen una sola vez con cada modelo congelado y se guardan en disco. Todos los experimentos parten de esos archivos.

- **RETFound** \[3\]: ViT-Large preentrenado con MAE sobre fotografías de fondo de ojo (`RETFound_mae_natureCFP`).

- **DINOv2** \[4\]: ViT-L/14, preentrenado sobre imágenes naturales. Se elige el mismo tamaño de modelo para que la comparación aísle el dominio de preentrenamiento.

## Presupuesto de etiquetas

Para cada fracción $f \in \{1\%, 10\%, 100\%\}$ y semilla $s \in \{0,\dots,4\}$ se toma un subconjunto estratificado del conjunto de entrenamiento. Cada subconjunto se identifica por el SHA-256 de sus rutas ordenadas. Los dos embeddings y todos los clasificadores usan exactamente el mismo subconjunto para cada $(f, s)$. Con 8000 imágenes de entrenamiento, las fracciones equivalen a 80, 800 y 8000 imágenes (Fig. 3a).

## Casi-duplicados

Se calcula la similitud coseno entre cada imagen de prueba y todas las de entrenamiento, sobre embeddings de RETFound centrados con la media del entrenamiento. Las imágenes de prueba con similitud $\geq 0{,}95$ frente a alguna de entrenamiento se excluyen y se listan en `results/near_duplicates.csv`. Como detectar la fuga sin identificadores de paciente es un problema abierto \[16\], y una similitud alta puede reflejar fuentes compartidas y no copias del mismo ojo, se reporta cuántas imágenes se excluyen en cada test.

## Métricas y umbral

Se reportan el AUC y la sensibilidad a 95 % de especificidad, una de las métricas del reto AIROGS \[11\]. El umbral se elige en la validación de AIROGS y se aplica sin cambios a la prueba. Como el test externo tiene otra distribución, también se reporta la especificidad realmente obtenida. Cada configuración se repite con 5 semillas; se informan media y desviación estándar, más intervalos por bootstrap de la prueba (1000 remuestreos). El resultado principal es el del test externo. El test interno de AIROGS se reporta como secundario.

## Diseño experimental

La Fig. 1 resume el protocolo y la Tabla II su diseño: dos embeddings, tres fracciones de etiquetas, cinco semillas y tres clasificadores dan 180 configuraciones, cada una evaluada en PAPILA y en la prueba de AIROGS.

![Fig. 1. Protocolo experimental: de los datos a la evaluación. Las cajas azules son pasos de preparación y entrenamiento; la naranja, la evaluación. PCA se ajusta solo con el subconjunto de entrenamiento y *q* es el número de componentes (y de qubits en el QSVM).](latex/figures/fig1_protocolo.png)

  *Factor*                *Niveles*
  ----------------------- ----------------------------------------------------------------------------------------------
  Embeddings congelados   RETFound, DINOv2 (ViT-L/14)
  Fracción de etiquetas   1 %, 10 % y 100 % (80, 800 y 8000 imágenes)
  Semillas                0, 1, 2, 3 y 4
  Clasificadores          Regresión logística; SVM-RBF y QSVM con PCA a $q \in \{4, 6, 8\}$ (QSVM solo con 1 % y 10 %)
  Configuraciones         180, cada una evaluada en PAPILA y en la prueba de AIROGS
  Métricas                AUC, sensibilidad a 95 % de especificidad y especificidad obtenida

  : Tabla II. Diseño experimental

# Implementación

## Clasificadores

- **Regresión logística** sobre el embedding completo, con $C$ elegido en validación.

- **SVM-RBF** sobre PCA a $q \in \{4, 6, 8\}$ componentes. El PCA se ajusta solo con el subconjunto de entrenamiento. $C$ y $\gamma$ se eligen en validación.

- **QSVM**: SVM con kernel de fidelidad $$\begin{equation}
  k(x, x') = \left|\langle \psi(x) | \psi(x') \rangle\right|^{2},\label{eq:kernel}
  \end{equation}$$ donde $\psi$ es el mapa de características ZZ de \[6\] con dos repeticiones sobre $q$ qubits, aplicado a las mismas componentes principales escaladas a $[0, \pi]$ y multiplicadas por un ancho de banda $b$, que se ajusta en validación. Se usan a lo sumo 8 qubits, lejos del régimen donde el kernel se concentra \[15\]. Como las compuertas de fase son diagonales, cada muestra se simula una sola vez como vector de estado exacto (NumPy) y el kernel es un producto de matrices; la implementación se verifica contra una construcción con matrices explícitas de cada compuerta. $b \in \{0{,}1;\ 0{,}2;\ 0{,}5;\ 1\}$ y $C$ se eligen en validación: 16 combinaciones, igual que el SVM-RBF (4 valores de $C$ $\times$ 4 de $\gamma$). Por costo, el QSVM se evalúa solo con el 1 % y el 10 % de las etiquetas.

El kernel (1) se evalúa sobre las mismas componentes principales que usa el SVM-RBF, de modo que la comparación solo cambia el kernel.

## Entorno y verificación

Todo el protocolo está implementado en un repositorio público de Python (NumPy, scikit-learn y PyTorch) y se ejecuta con un solo notebook de Kaggle con GPU que descarga los datos, extrae los embeddings, corre los experimentos y escribe los CSV de resultados. Las tablas y figuras de resultados se generan desde esos CSV, sin edición manual. Lo siguiente está verificado con pruebas automáticas:

- **Simulación cuántica.** El kernel ZZ se comparó con una construcción independiente, compuerta por compuerta con matrices explícitas, y coincide hasta $10^{-10}$. La matriz de kernel resultante es simétrica, semidefinida positiva y con diagonal 1.

- **Flujo completo.** Una ejecución de extremo a extremo con embeddings sintéticos produce un CSV que pasa el validador del protocolo. El validador rechaza un test que venga de EyePACS, un umbral elegido en el test, semillas faltantes y pares QSVM--SVM-RBF que no compartan subconjunto o dimensión.

- **Test externo.** El lector de PAPILA se probó sobre la versión publicada en figshare y recupera las 488 imágenes y sus diagnósticos (Sección III-A).

- **Control de calidad de la app.** Las reglas del navegador se probaron con cuatro fotos de PAPILA y con versiones degradadas de cada una. Las cuatro originales pasan; las ocho degradadas (oscurecidas o desenfocadas) se rechazan.

## App educativa y consideraciones éticas

La app guía a la persona en pocos pasos: subir una foto, revisar su calidad en el navegador con reglas simples (que se vea la retina, brillo, contraste y nitidez), ver un resultado en forma de semáforo (Bajo / Revisar / Derivar) y leer una ficha educativa sobre glaucoma y DMAE. El modelo de la app es la regresión logística sobre RETFound con el 100 % de las etiquetas. Derivar corresponde al umbral de 95 % de especificidad en validación y Revisar al de 90 % de sensibilidad. Indica en pantalla que es educativa y no diagnóstica, y no guarda imágenes. El módulo de calidad funciona hoy; el de riesgo se activa al cargar el modelo que exporta el notebook. Los umbrales son provisionales hasta que los revisen profesores de ingeniería biomédica, y la app lo indica. RETFound se usa bajo su licencia CC BY-NC 4.0, sin fines comerciales.

## Disponibilidad de código y datos

El código, las particiones (`splits.csv` con SHA-256) y los scripts que generan las tablas y figuras están en el repositorio del proyecto \[23\]. Las imágenes no se redistribuyen; cada conjunto se obtiene de su fuente original.

# Resultados

## Descripción de los datos

La Fig. 2 muestra las imágenes por partición y clase de EyePACS-AIROGS-light v2: 4000 por clase en entrenamiento y 385 por clase en validación y en prueba. La Fig. 3 muestra el presupuesto de etiquetas (40, 400 y 4000 imágenes por clase para el 1, 10 y 100 %) y la composición de PAPILA (333 sanas, 87 con glaucoma y 68 sospechosas excluidas).

![Fig. 2. Imágenes por partición y clase en EyePACS-AIROGS-light v2 (RG: glaucoma referible; NRG: no referible).](latex/figures/fig2_particiones.png)

![Fig. 3. (a) Presupuesto de etiquetas: imágenes por clase en cada fracción del entrenamiento (cálculo de diseño, no muestras ni resultados). (b) Composición de PAPILA; los sospechosos se excluyen del test.](latex/figures/fig3_etiquetas_papila.png)

## Rendimiento de los modelos

En esta versión no se reportan métricas de rendimiento de los clasificadores: el notebook de experimentos no se ejecutó sobre las imágenes reales antes del cierre, y el protocolo prohíbe reemplazar esas cifras por estimaciones. Al ejecutarlo, los scripts del repositorio \[23\] generan desde el CSV de resultados, sin edición manual, las tablas y figuras de AUC y de sensibilidad a 95 % de especificidad, con desviación estándar entre semillas e intervalos por bootstrap, además del conteo de casi-duplicados excluidos.

# Discusión

## Preguntas de análisis

El análisis responde tres preguntas con los resultados del test externo:

- Si la ventaja de RETFound sobre DINOv2 se mantiene, crece o desaparece al pasar del 100 % al 1 % de las etiquetas. Se reporta la diferencia pareada por semilla. Con ajuste completo, DINOv2 puede igualar o superar a RETFound en glaucoma \[5\], mientras que RETFound mejora al disponer de más fotografías de entrenamiento \[12\]; por eso cualquiera de los resultados es informativo.

- Si la diferencia entre ambos embeddings es menor en PAPILA que en el test interno de AIROGS. Eso sería coherente con el posible solapamiento con el preentrenamiento descrito en la Sección VI-B.

- Si el QSVM queda por encima, empatado o por debajo del SVM-RBF ajustado en cada dimensión $q$. Cualquiera de los tres desenlaces se reporta; un empate o una desventaja es un resultado válido \[8\], \[9\].

## Limitaciones

- **Sin identificador de paciente en AIROGS-light v2.** Se respetó la partición publicada, pero los dos ojos de una persona pueden estar en entrenamiento y en prueba. Esto puede inflar el test interno; el test externo no se ve afectado. Detectar esa fuga sin identificadores es un problema abierto, y el control por casi-duplicados no la elimina.

- **Posible solapamiento con el preentrenamiento de RETFound.** RETFound se preentrenó en parte con imágenes de EyePACS de Kaggle \[3\], la misma fuente de AIROGS y EyeQ. Si hay imágenes compartidas, RETFound sale favorecido en el test interno. Por eso la conclusión principal se basa en un test externo que no viene de EyePACS.

- **El QSVM es simulado.** No se ejecutó en hardware cuántico; los resultados no dicen nada sobre ruido ni costo real.

- **Pocas semillas y test pequeño.** Cinco semillas dan una idea de la dispersión, no una prueba estadística fuerte. Con el 100 % de las etiquetas las cinco semillas comparten el subconjunto, así que su dispersión refleja solo al clasificador. PAPILA es pequeña, así que los intervalos del test externo son anchos. Además, el bootstrap remuestrea imágenes y no pacientes; como PAPILA trae dos ojos por paciente, puede subestimar la incertidumbre.

- **Etiquetas de origen.** Las etiquetas RG/NRG y ARMD son las publicadas por cada conjunto; no se readjudicaron. La definición de "sano" varía entre los conjuntos públicos, así que NRG (no referible) y "sano" de PAPILA (diagnóstico clínico) no son equivalentes, y el cambio de etiqueta entre entrenamiento y test externo puede afectar el rendimiento.

- **Sin métricas en esta versión.** Las tres preguntas anteriores quedan planteadas, pero no respondidas, hasta ejecutar el protocolo sobre los datos reales.

# Conclusiones y trabajo futuro

**Objetivo general.** El trabajo deja definida y verificada la comparación entre RETFound, DINOv2 y los clasificadores clásico y cuántico simulado, con un test externo congelado y un presupuesto de ajuste común. Como los experimentos sobre los datos reales no se ejecutaron, esta versión no permite afirmar cuál de las opciones rinde más.

**Objetivo específico 1.** La medición del AUC y de la sensibilidad a 95 % de especificidad de ambos embeddings sobre PAPILA está implementada y probada de extremo a extremo con datos sintéticos, y el test externo de 420 imágenes queda fijado. Qué embedding rinde más con pocas etiquetas sigue sin respuesta.

**Objetivo específico 2.** El QSVM compite contra un SVM-RBF con el mismo subconjunto, la misma dimensión y el mismo presupuesto de ajuste, y su simulación coincide con una construcción independiente. Si aporta algo frente al clásico sigue sin respuesta.

**Objetivo específico 3.** Se cumplió: el control de duplicados exactos y casi-duplicados está implementado, y el protocolo, el código y la app educativa de revisión de calidad están publicados.

**Trabajo futuro.** Quedan: (i) ejecutar el notebook completo y reportar los resultados reales; (ii) la DMAE con un test externo; (iii) un modelo ligero de calidad entrenado con EyeQ y ejecutado en el navegador; (iv) calibrar las probabilidades y validar con pruebas de sanidad un eventual mapa de calor; (v) una partición por paciente en el entrenamiento; (vi) el QSVM en hardware real; y (vii) la validación clínica de los umbrales.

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
