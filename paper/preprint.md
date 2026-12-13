<!--
Borrador del preprint (TechRxiv). Se pasa a la plantilla IEEE al final.

Reglas de este archivo:
- Ninguna cifra de rendimiento se escribe a mano. Sale de results/*.csv vía src/make_tables.py.
  Si falta, va [PENDIENTE].
- Cada cifra de datos lleva al lado un comentario con el CSV de donde sale.
- Las referencias marcadas [verificar] se revisan contra la fuente antes de enviar.
-->

# [PENDIENTE: título] Embeddings de un modelo fundacional de retina con pocas etiquetas para tamizaje de glaucoma: comparación con embeddings generales y con un kernel cuántico simulado

[PENDIENTE: autores y afiliación — IEEE Computer Society, PUCP]

## Resumen

Los modelos fundacionales de retina prometen buen rendimiento con pocas etiquetas, y los kernels cuánticos se proponen a menudo para conjuntos pequeños. Presentamos un protocolo abierto y reproducible para medir ambas promesas en el tamizaje de glaucoma referible. Sobre embeddings congelados de RETFound y de DINOv2 (ViT-L), entrenamos regresión logística, SVM-RBF ajustado y un SVM con kernel cuántico simulado (mapa ZZ, 4-8 qubits) con el 1%, 10% y 100% de las etiquetas de EyePACS-AIROGS-light v2, cinco semillas y el mismo presupuesto de ajuste para los rivales clásico y cuántico. El resultado principal se mide en PAPILA, un test externo congelado que no proviene de EyePACS, con AUC y sensibilidad a 95% de especificidad. Antes de evaluar se descartan los casi-duplicados entre entrenamiento y prueba. [PENDIENTE: resultado principal, desde `paper/tables/`.] Acompaña al estudio una app web educativa, no diagnóstica, que revisa la calidad de la foto en el navegador y no guarda imágenes.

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

[PENDIENTE: 1-2 párrafos. Puntos a cubrir, cada uno con su cita verificada:]

- Modelos fundacionales de retina y su uso con sondeo lineal (RETFound [1]).
- Detección de glaucoma referible a gran escala: el reto AIROGS [6].
- Evaluación de calidad de imagen retinal: EyeQ [7].
- Kernels cuánticos [3], [4] y la evidencia de que los baselines clásicos suelen igualarlos [5].

## 3. Datos

<!-- Cifras de esta sección: results/exploration/dataset_inventory.csv y class_counts.csv -->

**Glaucoma, entrenamiento.** EyePACS-AIROGS-light v2: 9540 imágenes de 512×512 derivadas del train del reto AIROGS [6], con dos clases (glaucoma referible, RG; no referible, NRG). Se respeta su partición publicada: 8000 de train, 770 de validación y 770 de test, balanceadas por clase. El dataset no trae identificador de paciente, por lo que no se puede garantizar que los dos ojos de una persona queden en la misma partición (Sección 7).

**Glaucoma, test externo.** PAPILA [8], que trae ambos ojos de cada paciente con diagnóstico clínico (sano, glaucoma o sospechoso). Se usa en binario, glaucoma frente a sano, y se excluyen los sospechosos. <!-- Fuente: salida de index_papila en src/pipeline.py sobre PAPILA de figshare -->PAPILA tiene 488 imágenes de 244 pacientes (333 sanas, 87 con glaucoma, 68 sospechosas). Sin los sospechosos quedan 420 imágenes de 210 pacientes. No proviene de EyePACS y no se usa para ninguna decisión de entrenamiento.

**Alcance.** La DMAE queda fuera del modelo: RFMiD [9] solo tiene 100 casos ARMD en train, así que con el 1% de etiquetas habría un caso positivo, y no se contó con un test externo de DMAE. Se deja como trabajo futuro.

**Particiones.** Las particiones se exportan a `splits.csv` con SHA-256 versionado. Los duplicados exactos se buscan por MD5. Los casi-duplicados se buscan por similitud coseno entre embeddings y se descartan del test (Sección 4.3).

## 4. Métodos

### 4.1 Preprocesamiento y embeddings

Cada imagen se recorta al círculo de la retina (se elimina el borde negro), se redimensiona a 224×224 y se normaliza como indica el repositorio de RETFound. Los embeddings se extraen una sola vez con cada modelo congelado y se guardan en disco. Todos los experimentos parten de esos archivos.

- **RETFound** [1]: ViT-Large preentrenado con MAE sobre fotografías de fondo de ojo (`RETFound_mae_natureCFP`).
- **DINOv2** [2]: ViT-L/14, preentrenado sobre imágenes naturales. Se elige el mismo tamaño de modelo para que la comparación aísle el dominio de preentrenamiento.

### 4.2 Presupuesto de etiquetas

Para cada fracción f ∈ {1%, 10%, 100%} y semilla s ∈ {0,…,4} se toma un subconjunto estratificado del train. Cada subconjunto se identifica por el SHA-256 de sus rutas ordenadas. Los dos embeddings y todos los clasificadores usan exactamente el mismo subconjunto para cada (f, s). Con 8000 imágenes de train, las fracciones equivalen a 80, 800 y 8000 imágenes.

### 4.3 Casi-duplicados

Se calcula la similitud coseno entre cada imagen de test y todas las de train, con ambos embeddings. Los pares por encima de un umbral fijado tras revisión visual se excluyen del test. [PENDIENTE: umbral y número de imágenes excluidas, desde `results/near_duplicates_removed.csv`.]

### 4.4 Clasificadores

- **Regresión logística** sobre el embedding completo, con C elegido en validación.
- **SVM-RBF** sobre PCA a q ∈ {4, 6, 8} componentes. El PCA se ajusta solo con el subconjunto de train. C y γ se eligen en validación.
- **QSVM**: SVM con kernel de fidelidad k(x, x′) = |⟨ψ(x)|ψ(x′)⟩|², donde ψ es el mapa de características ZZ de [3] con dos repeticiones sobre q qubits, aplicado a las mismas componentes principales escaladas a [0, π] y multiplicadas por un ancho de banda b. Como las compuertas de fase son diagonales, cada muestra se simula una sola vez como vector de estado exacto (NumPy) y el kernel es un producto de matrices; la implementación se verifica contra una construcción con matrices explícitas de cada compuerta. b ∈ {0,1; 0,2; 0,5; 1} y C se eligen en validación: 16 combinaciones, igual que el SVM-RBF (4 valores de C × 4 de γ). Por costo, el QSVM se evalúa solo con el 1% y el 10% de las etiquetas.

### 4.5 Métricas y umbral

Se reportan el AUC y la sensibilidad a 95% de especificidad, la métrica del reto AIROGS [6]. El umbral se elige en la validación de AIROGS y se aplica sin cambios al test. Como el test externo tiene otra distribución, también se reporta la especificidad realmente obtenida. Cada configuración se repite con 5 semillas; se informan media y desviación estándar, más intervalos por bootstrap del test. El resultado principal es el del test externo. El test interno de AIROGS se reporta como secundario.

### 4.6 Casi-duplicados: umbral

Se usa similitud coseno ≥ 0,95 sobre embeddings de RETFound centrados con la media del train.

## 5. Resultados

Esta versión del preprint describe el protocolo y la implementación. Los resultados se generan con un solo notebook (`notebooks/kaggle_pipeline.ipynb`) y las tablas se insertan aquí sin edición manual desde `paper/tables/`. [PENDIENTE: ejecutar el notebook.]

**Tabla 1.** AUC en el test externo de glaucoma por embedding, clasificador y fracción (media ± DE, 5 semillas). [PENDIENTE: `paper/tables/table_auc_external.md`]

**Tabla 2.** Sensibilidad a especificidad fija y especificidad realizada en el test externo. [PENDIENTE]

**Tabla 3.** Diferencias pareadas RETFound − DINOv2 y QSVM − SVM-RBF. [PENDIENTE: `results/model_comparisons/paired_model_effects.csv`]

**Figura.** AUC frente a fracción de etiquetas. [PENDIENTE: `plot_model_comparisons.py`]

**Test interno (secundario).** [PENDIENTE: `results/internal_performance.csv`]

## 6. Discusión

[PENDIENTE: se escribe solo con los resultados en mano. Preguntas a responder:]

- ¿La ventaja de RETFound sobre DINOv2 se mantiene, crece o desaparece al pasar de 100% a 1%?
- ¿La diferencia en el test externo es menor que en el interno? Eso sería coherente con la fuga de EyePACS de la Sección 7.
- ¿El QSVM queda por encima, empatado o por debajo del SVM-RBF ajustado, y en qué q? Un empate o una desventaja se reporta igual.

## 7. Limitaciones

- **Sin identificador de paciente en AIROGS-light v2.** Se respetó la partición publicada, pero los dos ojos de una persona pueden estar en train y en test. Esto puede inflar el test interno; el test externo no se ve afectado.
- **Posible solapamiento con el preentrenamiento de RETFound.** RETFound se preentrenó en parte con imágenes de EyePACS de Kaggle [1], la misma fuente de AIROGS y EyeQ. Si hay imágenes compartidas, RETFound sale favorecido en el test interno. Por eso la conclusión principal se basa en un test externo que no viene de EyePACS.
- **El QSVM es simulado.** No se ejecutó en hardware cuántico; los resultados no dicen nada sobre ruido ni costo real.
- **Pocas semillas y test pequeño.** Cinco semillas dan una idea de la dispersión, no una prueba estadística fuerte. PAPILA es pequeña, así que los intervalos del test externo son anchos.
- **Etiquetas de origen.** Las etiquetas RG/NRG y ARMD son las publicadas por cada dataset; no se readjudicaron.

## 8. App educativa y consideraciones éticas

La app guía a la persona en pocos pasos: subir una foto, revisar su calidad en el navegador con reglas simples (que se vea la retina, brillo, contraste y nitidez), ver un resultado en forma de semáforo (Bajo / Revisar / Derivar) y leer una ficha educativa sobre glaucoma y DMAE. El modelo de la app es la regresión logística sobre RETFound con el 100% de las etiquetas. Derivar corresponde al umbral de 95% de especificidad en validación y Revisar al de 90% de sensibilidad. Indica en pantalla que es educativa y no diagnóstica, y no guarda imágenes. Los umbrales son provisionales hasta que los revisen profesores de ingeniería biomédica [PENDIENTE], y la app lo indica. RETFound se usa bajo su licencia CC BY-NC 4.0, sin fines comerciales.

## Disponibilidad de código y datos

Código, particiones (`splits.csv` con SHA-256) y CSV de resultados: [PENDIENTE: URL del repositorio público]. Las imágenes no se redistribuyen; cada dataset se obtiene de su fuente original.

## Referencias

Todas marcadas [verificar] hasta confirmar volumen, páginas y DOI.

[1] Y. Zhou et al., "A foundation model for generalizable disease detection from retinal images," *Nature*, vol. 622, pp. 156–163, 2023. [verificar]

[2] M. Oquab et al., "DINOv2: Learning robust visual features without supervision," *Transactions on Machine Learning Research*, 2024. arXiv:2304.07193. [verificar]

[3] V. Havlíček et al., "Supervised learning with quantum-enhanced feature spaces," *Nature*, vol. 567, pp. 209–212, 2019. [verificar]

[4] M. Schuld and N. Killoran, "Quantum machine learning in feature Hilbert spaces," *Physical Review Letters*, vol. 122, 040504, 2019. [verificar]

[5] J. Bowles, S. Ahmed, and M. Schuld, "Better than classical? The subtle art of benchmarking quantum machine learning models," arXiv:2403.07059, 2024. [verificar]

[6] C. de Vente et al., "AIROGS: Artificial intelligence for robust glaucoma screening challenge," arXiv:2302.01738, 2023. [verificar]

[7] H. Fu et al., "Evaluation of retinal image quality assessment networks in different color-spaces," in *MICCAI*, 2019. [verificar]

[8] O. Kovalyk et al., "PAPILA: Dataset with fundus images and clinical data of both eyes of the same patient for glaucoma assessment," *Scientific Data*, vol. 9, 291, 2022. [verificar]

[9] S. Pachade et al., "Retinal fundus multi-disease image dataset (RFMiD): A dataset for multi-disease detection research," *Data*, vol. 6, no. 2, 14, 2021. [verificar]

[10] H. Fang et al., "ADAM challenge: Detecting age-related macular degeneration from fundus images," arXiv:2202.07983, 2022. [verificar]
