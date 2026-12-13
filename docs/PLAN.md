# Plan: alcance reducido para cerrar en horas

> El plan activo ahora es [`PLAN_1_DIA.md`](PLAN_1_DIA.md). Las decisiones de este archivo siguen vigentes.

Actualizado el 12 dic 2026. El plazo original ya pasó. El objetivo ahora es que el código salga en una sola pasada (lo escribe Claude) y que el equipo solo tenga que correr **un notebook en Kaggle** y **un servidor en la PC con la GTX 1060**. Las decisiones de abajo reemplazan al plan anterior donde choquen.

## 1. Decisiones críticas

| # | Decisión | Qué cambia frente al plan original |
|---|---|---|
| D1 | **El paper es solo de glaucoma.** DMAE queda fuera del modelo; en la app solo queda su ficha educativa | Antes: glaucoma + DMAE |
| D2 | **Test externo: PAPILA**, binario glaucoma vs. sano, **sin los casos sospechosos** | Antes: sin elegir |
| D3 | **Fracciones 1%, 10% y 100%** (80, 800 y 8000 imágenes). QSVM solo en 1% y 10% | Antes: QSVM en las tres, imposible por costo |
| D4 | **Sensibilidad a 95% de especificidad**, umbral elegido en la validación de AIROGS, más la especificidad que realmente sale en PAPILA | Antes: sin fijar |
| D5 | **Todo el cómputo en un notebook de Kaggle:** embeddings, casi-duplicados, clásicos, QSVM y CSV de resultados | Antes: varios notebooks y scripts |
| D6 | **Control de calidad de la foto por reglas simples en el navegador** (brillo, contraste, nitidez, que se vea el círculo de la retina). Sin modelo entrenado con EyeQ | Antes: MobileNet entrenada con EyeQ → ONNX |
| D7 | **Un solo servidor:** FastAPI en la PC con la GTX 1060 que sirve también la web, publicado con Cloudflare Tunnel. Sin Space de respaldo ni mapa de calor | Antes: túnel + Space de respaldo + mapa de calor |
| D8 | **Semáforo provisional** calculado en validación; la app dice "umbral provisional, pendiente de validación clínica" | Antes: umbrales validados por profesores antes de publicar |

### Por qué

**D1. Solo glaucoma.** DMAE no tiene test externo descargado. En RFMiD hay solo 100 positivos en train, así que el 1% sería 1 caso positivo y no se puede entrenar ni medir con eso. Sacarlo reduce el trabajo a la mitad y no debilita la pregunta del paper, que es sobre embeddings y QSVM, no sobre cuántas enfermedades se cubren. Queda como trabajo futuro.

**D2. PAPILA sin sospechosos.** No viene de EyePACS, así que no puede haber fuga con RETFound ni con AIROGS. Es pública, está publicada en *Scientific Data* y trae ID de paciente y ambos ojos. Tiene tres etiquetas (sano, glaucoma, sospechoso). Quitar los sospechosos es lo estándar: AIROGS también es binario y un "sospechoso" no tiene respuesta correcta clara. ACRIMA se descarta porque sus imágenes vienen recortadas alrededor del disco óptico, distinto a una foto completa. PAPILA es pequeña, así que los intervalos de confianza saldrán anchos; se declara.

**D3. 1%, 10%, 100%.** Son los tres regímenes del handoff: muy pocas etiquetas, pocas y todas. El QSVM simulado arma una matriz de N×N, así que hasta 800 imágenes sale en segundos, pero 8000 ya no tiene sentido. El SVM-RBF y la regresión logística sí corren en las tres. Agregar un 20% (1600 imágenes) no abre un régimen nuevo y también quedaría fuera del QSVM.

**D4. 95% de especificidad.** Es la métrica que usó el reto AIROGS, así que los números son comparables con la literatura. En tamizaje importa no saturar al especialista con falsos positivos, por eso se fija la especificidad alta y se mide cuánta sensibilidad queda. El umbral no puede elegirse mirando el test, por eso se elige en validación. En PAPILA la especificidad real va a salir distinta, y se reporta tal cual.

**D5. Un notebook.** Kaggle da GPU gratis y monta los datasets sin descargarlos. Con un solo "Run all" el equipo no tiene que entender cada paso, y todo queda reproducible. La estimación es de una a dos horas de ejecución en total, en su mayoría para extraer los embeddings de unas 10 000 imágenes con dos modelos ViT-L.

**D6. Calidad por reglas.** Las imágenes de EyeQ vienen de la competencia de Kaggle de 2015 (decenas de GB) y entrenar y exportar un modelo es un proyecto en sí. Las reglas simples atrapan los fallos obvios (foto oscura, borrosa o sin retina) y corren en el navegador sin servidor. El paper no hace afirmaciones sobre ese módulo. Si sobra tiempo, el modelo con EyeQ es la primera mejora.

**D7. Un servidor.** El Space público requiere confirmar si los términos de RETFound permiten servirlo así, y eso no se resuelve en horas. Que FastAPI sirva también la web evita problemas de CORS y de hosting. Un Cloudflare Tunnel rápido da una URL pública sin configurar nada. La contra es que la app solo funciona con la PC prendida; para la demo alcanza.

**D8. Semáforo provisional.** No hay tiempo para la reunión con los profesores antes de la demo. Regla propuesta: **Derivar** si la probabilidad supera el umbral de 95% de especificidad; **Revisar** si supera el umbral de 90% de sensibilidad; **Bajo** en otro caso. Los dos umbrales salen de validación. El modelo de la app es la regresión logística sobre RETFound con el 100% de las etiquetas: es simple y rápida, y no depende de cómo salgan los experimentos.

## 2. Decisiones estándar (no requieren discusión)

- Se respeta la partición publicada de AIROGS-light v2; la falta de ID de paciente se declara como limitación.
- 5 semillas (0-4). En 100% el subconjunto es el mismo para todas; ahí la variación solo viene del clasificador.
- Preprocesamiento: recorte del borde negro, 224×224, normalización ImageNet (la que usa RETFound).
- DINOv2 ViT-L/14, del mismo tamaño que RETFound, para que la comparación aísle el preentrenamiento.
- PCA con q ∈ {4, 6, 8}, ajustado solo con el train de cada subconjunto.
- QSVM con PennyLane, kernel de fidelidad de tipo ZZ (Havlíček et al.), simulación exacta con vectores de estado.
- Hiperparámetros por grilla en validación, con la misma grilla para SVM-RBF y QSVM.
- Casi-duplicados: coseno ≥ 0,95 entre train y cada test sobre embeddings de RETFound. Los pares se excluyen del test y se listan en un CSV.
- Intervalos por bootstrap (1000 remuestreos) del AUC en el test.

## 3. Qué hace cada quien

**Claude (una sola pasada):**
1. `notebooks/pipeline_kaggle.ipynb`: embeddings → casi-duplicados → LR / SVM-RBF / QSVM → `results/*.csv` + modelo de la app (`app_model.joblib` y `thresholds.json`).
2. Ajustes al validador (QSVM solo en 1% y 10%, columna de especificidad realizada) y tests.
3. `src/make_tables.py`: tablas markdown para el paper desde los CSV.
4. `app/`: FastAPI + web estática en español según el lienzo, con el control de calidad en JavaScript.
5. Instrucciones paso a paso para correr todo.

**Equipo:**
1. Aceptar las condiciones de `YukunZhou/RETFound_mae_natureCFP` en Hugging Face y guardar el token en Kaggle Secrets como `HF_TOKEN`.
2. Descargar PAPILA de figshare y subirla como dataset privado de Kaggle.
3. Adjuntar AIROGS-light v2 y PAPILA al notebook y darle a "Run all".
4. Bajar `results/` y el modelo de la app y subirlos al repo.
5. En la PC con la 1060: `pip install`, levantar el servidor y el túnel.
6. Revisar que las licencias de PAPILA y AIROGS-light permitan el uso (lo más probable es que sí, para investigación).

**Luego, con resultados:** Claude completa Resultados, Discusión y Resumen del paper desde las tablas.

## 4. Lo que queda como trabajo futuro (y así se dice en el paper)

DMAE, modelo de calidad entrenado con EyeQ, mapa de calor, Space de respaldo, validación clínica de los umbrales y partición por paciente en el train.
