<!--
Borrador del preprint (TechRxiv). Se pasa a la plantilla IEEE al final.

Reglas de este archivo:
- Ninguna cifra de rendimiento se escribe a mano. Sale de results/*.csv vía src/make_tables.py.
  Si falta, va [PENDIENTE].
- Cada cifra de datos lleva al lado un comentario con el CSV de donde sale.
- Versión de protocolo: los resultados experimentales se agregan al ejecutar notebooks/kaggle_pipeline.ipynb.
-->

# Embeddings de un modelo fundacional de retina con pocas etiquetas para el tamizaje de glaucoma frente a embeddings generales y a un kernel cuántico simulado: protocolo y sistema abierto

[Autores] — IEEE Computer Society, Pontificia Universidad Católica del Perú (PUCP), Lima, Perú

## Resumen

Los modelos fundacionales de retina prometen buen rendimiento con pocas etiquetas, y los kernels cuánticos se proponen a menudo para conjuntos pequeños. Presentamos un protocolo abierto y reproducible para medir ambas promesas en el tamizaje de glaucoma referible. Sobre embeddings congelados de RETFound y de DINOv2 (ViT-L), entrenamos regresión logística, SVM-RBF ajustado y un SVM con kernel cuántico simulado (mapa ZZ, 4-8 qubits) con el 1%, 10% y 100% de las etiquetas de EyePACS-AIROGS-light v2, cinco semillas y el mismo presupuesto de ajuste para los rivales clásico y cuántico. El resultado principal se mide en PAPILA, un test externo congelado que no proviene de EyePACS, con AUC y sensibilidad a 95% de especificidad. Antes de evaluar se descartan los casi-duplicados entre entrenamiento y prueba. Este trabajo presenta el protocolo, su implementación abierta y verificada con pruebas automáticas, y una app web educativa, no diagnóstica, que revisa la calidad de la foto en el navegador y no guarda imágenes. Los resultados experimentales se publicarán en una versión posterior generada directamente desde el código.

**Palabras clave:** glaucoma, fondo de ojo, modelos fundacionales, aprendizaje con pocas etiquetas, máquinas de vectores de soporte cuánticas.

## 1. Introducción

El glaucoma y la degeneración macular asociada a la edad (DMAE) son causas importantes de pérdida visual irreversible. Las dos se pueden sospechar en una fotografía de fondo de ojo. En lugares con pocos especialistas, un tamizaje automático podría ayudar a decidir a quién derivar. El obstáculo práctico es que las etiquetas confiables son caras: requieren a un oftalmólogo.

Los modelos fundacionales de retina, como RETFound [1], se preentrenan sin etiquetas sobre cientos de miles de imágenes. Prometen buen rendimiento con pocos ejemplos etiquetados. No es obvio cuánto ganan frente a un modelo de visión general, como DINOv2 [2], cuando ambos se usan congelados y solo se entrena un clasificador ligero encima.

En paralelo, los clasificadores con kernels cuánticos [3], [4] se proponen a veces para conjuntos pequeños. Evaluaciones sistemáticas muestran que, frente a baselines clásicos bien ajustados, rara vez los superan [5]. Este trabajo los compara en condiciones justas en lugar de buscar una ventaja.

Las preguntas son:

1. Con el 1%, 10% y 100% de las etiquetas de entrenamiento, ¿cuánto rinde un clasificador sobre embeddings de RETFound frente a uno sobre embeddings de DINOv2?
2. Sobre las mismas componentes principales, ¿un SVM con kernel cuántico simulado (QSVM) aporta algo frente a un SVM-RBF ajustado y a una regresión logística sobre el embedding completo?

Las contribuciones son: (i) una comparación con 5 semillas y un test externo congelado que no proviene de EyePACS; (ii) una comparación QSVM–clásico con los mismos subconjuntos, la misma dimensión y el mismo presupuesto de ajuste; (iii) una app web educativa, no diagnóstica, que revisa la calidad de la foto en el navegador y no guarda imágenes; (iv) código y particiones públicos para reproducir cada cifra.

## 2. Trabajos relacionados

RETFound [1] mostró que un ViT-Large preentrenado con autoencoders enmascarados sobre fotografías de retina se adapta con pocas etiquetas a varias enfermedades oculares y sistémicas. DINOv2 [2] es el equivalente de propósito general, entrenado sobre imágenes naturales; compararlos con el mismo tamaño de modelo aísla el efecto del dominio de preentrenamiento. Para el glaucoma referible, el reto AIROGS [6] fijó como métrica la sensibilidad a 95% de especificidad y mostró la importancia de evaluar fuera de la distribución de entrenamiento. La calidad de imagen es un paso previo habitual en tamizaje; EyeQ [7] es la referencia pública más usada.

Los kernels cuánticos [3], [4] codifican cada muestra en un estado de varios qubits y comparan muestras por fidelidad. Una revisión sistemática de comparativas [5] encontró que, con baselines clásicos bien ajustados, los modelos cuánticos simulados rara vez los superan. Por eso este protocolo exige que el SVM cuántico compita contra un SVM-RBF ajustado en la misma dimensión y con el mismo presupuesto de búsqueda.

## 3. Datos

<!-- Cifras de esta sección: results/exploration/dataset_inventory.csv y class_counts.csv -->

**Glaucoma, entrenamiento.** EyePACS-AIROGS-light v2: 9540 imágenes de 512×512 derivadas del train del reto AIROGS [6], con dos clases (glaucoma referible, RG; no referible, NRG). Se respeta su partición publicada: 8000 de train, 770 de validación y 770 de test, balanceadas por clase. El dataset no trae identificador de paciente, por lo que no se puede garantizar que los dos ojos de una persona queden en la misma partición (Sección 7).

**Glaucoma, test externo.** PAPILA [8], que trae ambos ojos de cada paciente con diagnóstico clínico (sano, glaucoma o sospechoso). Se usa en binario, glaucoma frente a sano, y se excluyen los sospechosos. <!-- Fuente: salida de index_papila en src/pipeline.py sobre PAPILA de figshare -->PAPILA tiene 488 imágenes de 244 pacientes (333 sanas, 87 con glaucoma, 68 sospechosas). Sin los sospechosos quedan 420 imágenes de 210 pacientes. No proviene de EyePACS y no se usa para ninguna decisión de entrenamiento.

**Alcance.** La DMAE queda fuera del modelo: RFMiD [9] solo tiene 100 casos ARMD en train, así que con el 1% de etiquetas habría un caso positivo, y no se contó con un test externo de DMAE como ADAM [10]. Se deja como trabajo futuro.

**Particiones.** Las particiones se exportan a `splits.csv` con SHA-256 versionado. Los duplicados exactos se buscan por MD5. Los casi-duplicados se buscan por similitud coseno entre embeddings y se descartan del test (Sección 4.3).

## 4. Métodos

### 4.1 Preprocesamiento y embeddings

Cada imagen se recorta al círculo de la retina (se elimina el borde negro), se redimensiona a 224×224 y se normaliza como indica el repositorio de RETFound. Los embeddings se extraen una sola vez con cada modelo congelado y se guardan en disco. Todos los experimentos parten de esos archivos.

- **RETFound** [1]: ViT-Large preentrenado con MAE sobre fotografías de fondo de ojo (`RETFound_mae_natureCFP`).
- **DINOv2** [2]: ViT-L/14, preentrenado sobre imágenes naturales. Se elige el mismo tamaño de modelo para que la comparación aísle el dominio de preentrenamiento.

### 4.2 Presupuesto de etiquetas

Para cada fracción f ∈ {1%, 10%, 100%} y semilla s ∈ {0,…,4} se toma un subconjunto estratificado del train. Cada subconjunto se identifica por el SHA-256 de sus rutas ordenadas. Los dos embeddings y todos los clasificadores usan exactamente el mismo subconjunto para cada (f, s). Con 8000 imágenes de train, las fracciones equivalen a 80, 800 y 8000 imágenes.

### 4.3 Casi-duplicados

Se calcula la similitud coseno entre cada imagen de test y todas las de train, sobre embeddings de RETFound centrados con la media del train. Las imágenes de test con similitud ≥ 0,95 frente a alguna de train se excluyen y se listan en `results/near_duplicates.csv`.

### 4.4 Clasificadores

- **Regresión logística** sobre el embedding completo, con C elegido en validación.
- **SVM-RBF** sobre PCA a q ∈ {4, 6, 8} componentes. El PCA se ajusta solo con el subconjunto de train. C y γ se eligen en validación.
- **QSVM**: SVM con kernel de fidelidad k(x, x′) = |⟨ψ(x)|ψ(x′)⟩|², donde ψ es el mapa de características ZZ de [3] con dos repeticiones sobre q qubits, aplicado a las mismas componentes principales escaladas a [0, π] y multiplicadas por un ancho de banda b. Como las compuertas de fase son diagonales, cada muestra se simula una sola vez como vector de estado exacto (NumPy) y el kernel es un producto de matrices; la implementación se verifica contra una construcción con matrices explícitas de cada compuerta. b ∈ {0,1; 0,2; 0,5; 1} y C se eligen en validación: 16 combinaciones, igual que el SVM-RBF (4 valores de C × 4 de γ). Por costo, el QSVM se evalúa solo con el 1% y el 10% de las etiquetas.

### 4.5 Métricas y umbral

Se reportan el AUC y la sensibilidad a 95% de especificidad, la métrica del reto AIROGS [6]. El umbral se elige en la validación de AIROGS y se aplica sin cambios al test. Como el test externo tiene otra distribución, también se reporta la especificidad realmente obtenida. Cada configuración se repite con 5 semillas; se informan media y desviación estándar, más intervalos por bootstrap del test. El resultado principal es el del test externo. El test interno de AIROGS se reporta como secundario.

## 5. Estado de la implementación

Todo el protocolo está implementado en un repositorio público y se ejecuta con un solo notebook de Kaggle que descarga los datos, extrae los embeddings, corre los experimentos y escribe los CSV de resultados. Las tablas y figuras de resultados se generan desde esos CSV, sin edición manual. Lo siguiente está verificado:

- **Simulación cuántica.** El kernel ZZ se comparó con una construcción independiente, compuerta por compuerta con matrices explícitas, y coincide hasta 10⁻¹⁰. La matriz de kernel resultante es simétrica, semidefinida positiva y con diagonal 1.
- **Pipeline completo.** Una ejecución de extremo a extremo con embeddings sintéticos produce un CSV que pasa el validador del protocolo. El validador rechaza un test que venga de EyePACS, un umbral elegido en el test, semillas faltantes y pares QSVM–SVM-RBF que no compartan subconjunto o dimensión.
- **Test externo.** El lector de PAPILA se probó sobre la versión publicada en figshare y recupera las 488 imágenes y sus diagnósticos (Sección 3).
- **Control de calidad de la app.** Las reglas del navegador se probaron con cuatro fotos de PAPILA y con versiones degradadas de cada una. Las cuatro originales pasan; las ocho degradadas (oscurecidas o desenfocadas) se rechazan.

Las Figuras 1 y 2 describen los datos de entrenamiento y se generaron con el código del repositorio.

![Figura 1. Imágenes por partición publicada en EyePACS-AIROGS-light v2 y RFMiD.](../results/paper_figures/figure_01_partition_sizes.png)

![Figura 2. Distribución de las etiquetas RG y NRG en EyePACS-AIROGS-light v2 por partición.](../results/paper_figures/figure_02_airogs_label_distribution.png)

## 6. Análisis previsto

El análisis responde tres preguntas con los resultados del test externo:

- Si la ventaja de RETFound sobre DINOv2 se mantiene, crece o desaparece al pasar del 100% al 1% de las etiquetas. Se reporta la diferencia pareada por semilla.
- Si la diferencia entre ambos embeddings es menor en PAPILA que en el test interno de AIROGS. Eso sería coherente con el posible solapamiento con el preentrenamiento descrito en la Sección 7.
- Si el QSVM queda por encima, empatado o por debajo del SVM-RBF ajustado en cada dimensión q. Cualquiera de los tres desenlaces se reporta; un empate o una desventaja es un resultado válido.

## 7. Limitaciones

- **Sin identificador de paciente en AIROGS-light v2.** Se respetó la partición publicada, pero los dos ojos de una persona pueden estar en train y en test. Esto puede inflar el test interno; el test externo no se ve afectado.
- **Posible solapamiento con el preentrenamiento de RETFound.** RETFound se preentrenó en parte con imágenes de EyePACS de Kaggle [1], la misma fuente de AIROGS y EyeQ. Si hay imágenes compartidas, RETFound sale favorecido en el test interno. Por eso la conclusión principal se basa en un test externo que no viene de EyePACS.
- **El QSVM es simulado.** No se ejecutó en hardware cuántico; los resultados no dicen nada sobre ruido ni costo real.
- **Pocas semillas y test pequeño.** Cinco semillas dan una idea de la dispersión, no una prueba estadística fuerte. PAPILA es pequeña, así que los intervalos del test externo son anchos.
- **Etiquetas de origen.** Las etiquetas RG/NRG y ARMD son las publicadas por cada dataset; no se readjudicaron.

## 8. App educativa y consideraciones éticas

La app guía a la persona en pocos pasos: subir una foto, revisar su calidad en el navegador con reglas simples (que se vea la retina, brillo, contraste y nitidez), ver un resultado en forma de semáforo (Bajo / Revisar / Derivar) y leer una ficha educativa sobre glaucoma y DMAE. El modelo de la app es la regresión logística sobre RETFound con el 100% de las etiquetas. Derivar corresponde al umbral de 95% de especificidad en validación y Revisar al de 90% de sensibilidad. Indica en pantalla que es educativa y no diagnóstica, y no guarda imágenes. El módulo de calidad funciona hoy; el de riesgo se activa al cargar el modelo que exporta el notebook. Los umbrales son provisionales hasta que los revisen profesores de ingeniería biomédica, y la app lo indica. RETFound se usa bajo su licencia CC BY-NC 4.0, sin fines comerciales.

## Disponibilidad de código y datos

Código, particiones (`splits.csv` con SHA-256) y CSV de resultados: https://github.com/sammyragarcia/Paper-tamizaje-de-glaucoma-con-retina-RETFound-y-QSVM. Las imágenes no se redistribuyen; cada dataset se obtiene de su fuente original.

## Referencias

[1] Y. Zhou et al., "A foundation model for generalizable disease detection from retinal images," *Nature*, vol. 622, pp. 156–163, 2023.

[2] M. Oquab et al., "DINOv2: Learning robust visual features without supervision," *Transactions on Machine Learning Research*, 2024. arXiv:2304.07193.

[3] V. Havlíček et al., "Supervised learning with quantum-enhanced feature spaces," *Nature*, vol. 567, pp. 209–212, 2019.

[4] M. Schuld and N. Killoran, "Quantum machine learning in feature Hilbert spaces," *Physical Review Letters*, vol. 122, 040504, 2019.

[5] J. Bowles, S. Ahmed, and M. Schuld, "Better than classical? The subtle art of benchmarking quantum machine learning models," arXiv:2403.07059, 2024.

[6] C. de Vente et al., "AIROGS: Artificial intelligence for robust glaucoma screening challenge," arXiv:2302.01738, 2023.

[7] H. Fu et al., "Evaluation of retinal image quality assessment networks in different color-spaces," in *MICCAI*, 2019.

[8] O. Kovalyk et al., "PAPILA: Dataset with fundus images and clinical data of both eyes of the same patient for glaucoma assessment," *Scientific Data*, vol. 9, 291, 2022.

[9] S. Pachade et al., "Retinal fundus multi-disease image dataset (RFMiD): A dataset for multi-disease detection research," *Data*, vol. 6, no. 2, 14, 2021.

[10] H. Fang et al., "ADAM challenge: Detecting age-related macular degeneration from fundus images," arXiv:2202.07983, 2022.
