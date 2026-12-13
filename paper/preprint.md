<!--
Borrador del preprint (TechRxiv). Se pasa a la plantilla IEEE al final.

Reglas de este archivo:
- Ninguna cifra de rendimiento se escribe a mano. Sale de results/*.csv vía src/make_tables.py.
  Si falta, va [PENDIENTE].
- Cada cifra de datos lleva al lado un comentario con el CSV de donde sale.
- Las referencias marcadas [verificar] se revisan contra la fuente antes de enviar.
-->

# [PENDIENTE: título] Embeddings de un modelo fundacional de retina con pocas etiquetas para tamizaje de glaucoma y DMAE: comparación con embeddings generales y con un kernel cuántico simulado

[PENDIENTE: autores y afiliación — IEEE Computer Society, PUCP]

## Resumen

[PENDIENTE: se escribe al final, con los resultados del test externo.]

Estructura prevista: problema (tamizaje con pocas etiquetas) → qué se compara (RETFound vs DINOv2; QSVM vs SVM-RBF ajustado y regresión logística) → datos (train en EyePACS-AIROGS-light v2, test externo [PENDIENTE]) → resultado principal [PENDIENTE] → app educativa.

**Palabras clave:** glaucoma, degeneración macular asociada a la edad, fondo de ojo, modelos fundacionales, aprendizaje con pocas etiquetas, máquinas de vectores de soporte cuánticas.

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

**Glaucoma, test externo.** [PENDIENTE: PAPILA [8] u otro. Número de imágenes y pacientes, prevalencia, licencia.] Se congeló antes de entrenar cualquier modelo y no proviene de EyePACS.

**DMAE.** RFMiD [9]: 3200 imágenes (1920 train, 640 validación, 640 test) con la etiqueta ARMD. Los positivos son 100, 38 y 31, respectivamente. [PENDIENTE: test externo de DMAE (ADAM [10] u ODIR) o decisión de recortar DMAE.]

**Calidad de imagen.** Etiquetas de EyeQ [7] (Good / Usable / Reject) sobre imágenes de EyePACS: 12 543 de train y 16 249 de test.

**Particiones.** Las particiones se exportan a `splits.csv` con SHA-256 versionado. Los duplicados exactos se buscan por MD5. Los casi-duplicados se buscan por similitud coseno entre embeddings y se descartan del test (Sección 4.3).

## 4. Métodos

### 4.1 Preprocesamiento y embeddings

Cada imagen se recorta al círculo de la retina (se elimina el borde negro), se redimensiona a 224×224 y se normaliza como indica el repositorio de RETFound. Los embeddings se extraen una sola vez con cada modelo congelado y se guardan en disco. Todos los experimentos parten de esos archivos.

- **RETFound** [1]: ViT-Large preentrenado con MAE sobre fotografías de fondo de ojo (`RETFound_mae_natureCFP`).
- **DINOv2** [2]: ViT-L/14, preentrenado sobre imágenes naturales. Se elige el mismo tamaño de modelo para que la comparación aísle el dominio de preentrenamiento.

### 4.2 Presupuesto de etiquetas

Para cada fracción f ∈ {1%, 10%, 100%} y semilla s ∈ {0,…,4} se toma un subconjunto estratificado del train. Cada subconjunto se identifica por el SHA-256 de sus rutas ordenadas. Los dos embeddings y todos los clasificadores usan exactamente el mismo subconjunto para cada (f, s). [PENDIENTE: regla para DMAE al 1% (mínimo de positivos).]

### 4.3 Casi-duplicados

Se calcula la similitud coseno entre cada imagen de test y todas las de train, con ambos embeddings. Los pares por encima de un umbral fijado tras revisión visual se excluyen del test. [PENDIENTE: umbral y número de imágenes excluidas, desde `results/near_duplicates_removed.csv`.]

### 4.4 Clasificadores

- **Regresión logística** sobre el embedding completo, con C elegido en validación.
- **SVM-RBF** sobre PCA a q ∈ {4,…,8} componentes. El PCA se ajusta solo con el subconjunto de train. C y γ se eligen en validación.
- **QSVM**: SVM con kernel de fidelidad k(x, x′) = |⟨ψ(x)|ψ(x′)⟩|², donde ψ es un circuito de codificación de q qubits sobre las mismas componentes principales, escaladas a [0, π]. Se simula exactamente con vectores de estado en PennyLane. El ancho de banda de la codificación y C se eligen en validación con la misma grilla que el SVM-RBF. Por costo, el QSVM se evalúa solo en las fracciones con N de train ≤ 1000. [PENDIENTE: circuito exacto.]

### 4.5 Métricas y umbral

Se reportan el AUC y la sensibilidad a especificidad fija de [PENDIENTE: 0,90 o 0,95]. El umbral se elige en la validación de AIROGS y se aplica sin cambios al test. Como el test externo tiene otra distribución, también se reporta la especificidad realmente obtenida. Cada configuración se repite con 5 semillas; se informan media y desviación estándar, más intervalos por bootstrap del test. El resultado principal es el del test externo. El test interno de AIROGS se reporta como secundario.

### 4.6 Modelo de calidad

Una MobileNetV3-Small se entrena con las etiquetas de EyeQ en tres clases y se exporta a ONNX para correr en el navegador. [PENDIENTE: métricas, desde `results/quality_performance.csv`.]

## 5. Resultados

[PENDIENTE: todo lo de esta sección se genera desde `results/*.csv`.]

**Tabla 1.** AUC en el test externo de glaucoma por embedding, clasificador y fracción (media ± DE, 5 semillas). [PENDIENTE: `paper/tables/table_auc_external.md`]

**Tabla 2.** Sensibilidad a especificidad fija y especificidad realizada en el test externo. [PENDIENTE]

**Tabla 3.** Diferencias pareadas RETFound − DINOv2 y QSVM − SVM-RBF. [PENDIENTE: `results/model_comparisons/paired_model_effects.csv`]

**Figura.** AUC frente a fracción de etiquetas. [PENDIENTE: `plot_model_comparisons.py`]

**Test interno (secundario).** [PENDIENTE: `results/internal_performance.csv`]

**DMAE.** [PENDIENTE]

## 6. Discusión

[PENDIENTE: se escribe solo con los resultados en mano. Preguntas a responder:]

- ¿La ventaja de RETFound sobre DINOv2 se mantiene, crece o desaparece al pasar de 100% a 1%?
- ¿La diferencia en el test externo es menor que en el interno? Eso sería coherente con la fuga de EyePACS de la Sección 7.
- ¿El QSVM queda por encima, empatado o por debajo del SVM-RBF ajustado, y en qué q? Un empate o una desventaja se reporta igual.

## 7. Limitaciones

- **Sin identificador de paciente en AIROGS-light v2.** Se respetó la partición publicada, pero los dos ojos de una persona pueden estar en train y en test. Esto puede inflar el test interno; el test externo no se ve afectado.
- **Posible solapamiento con el preentrenamiento de RETFound.** RETFound se preentrenó en parte con imágenes de EyePACS de Kaggle [1], la misma fuente de AIROGS y EyeQ. Si hay imágenes compartidas, RETFound sale favorecido en el test interno. Por eso la conclusión principal se basa en un test externo que no viene de EyePACS.
- **El QSVM es simulado.** No se ejecutó en hardware cuántico; los resultados no dicen nada sobre ruido ni costo real.
- **Pocas semillas y pocos positivos.** Cinco semillas dan una idea de la dispersión, no una prueba estadística fuerte. En DMAE los positivos son escasos y los intervalos son anchos.
- **Etiquetas de origen.** Las etiquetas RG/NRG y ARMD son las publicadas por cada dataset; no se readjudicaron.

## 8. App educativa y consideraciones éticas

La app guía a la persona en cinco pasos: elegir o subir una foto, revisar su calidad en el navegador, ver un resultado en forma de semáforo (Bajo / Revisar / Derivar) y leer una ficha educativa sobre glaucoma y DMAE. Indica en pantalla que es educativa y no diagnóstica, y no guarda imágenes. Los umbrales del semáforo los validan profesores de ingeniería biomédica [PENDIENTE: nombres y fecha de validación]. El mapa de calor, si se incluye, se marca como experimental. RETFound se usa bajo su licencia CC BY-NC 4.0, sin fines comerciales.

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
