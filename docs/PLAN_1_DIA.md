# Plan de 1 día: de "protocolo" a "paper con resultados"

Actualizado el 13 dic 2026. La versión de protocolo (sin resultados) ya se entregó en IEEE LaTeX (`paper/latex/`). Este plan cubre lo que falta y está pensado para que **cualquier persona del equipo lo corra con su propio Claude Code en un día de trabajo (8-10 h)**, con Claude haciendo casi todo. Los pasos manuales están marcados con 👤 y son pocos.

Antes de empezar: deja listo lo de [`docs/CONECTORES.md`](CONECTORES.md) (30-45 min, una sola vez por persona).

## Alcance del día

**Entra:**

1. Correr los experimentos en Kaggle (el notebook ya existe) y traer los CSV de resultados al repo.
2. Generar tablas y figuras de resultados **desde esos CSV**.
3. Paper v2: agregar Resultados, Discusión y Conclusión, y actualizar el Resumen, en `paper/preprint.md` y en `paper/latex/preprint.tex`. Recompilar el PDF.
4. App: cargar el modelo que exporta el notebook, probarla con las 4 fotos de ejemplo y dejar capturas.
5. Dejar todo en `main` y documentado.

**No entra (trabajo futuro, ya declarado en el paper):** DMAE, modelo de calidad entrenado con EyeQ, mapa de calor, Space de respaldo, validación clínica de umbrales, partición por paciente, QSVM en hardware real, envío a TechRxiv (lo hace una persona, ver Fase 6).

## Cronograma

| Fase | Qué | Quién | Tiempo |
|---|---|---|---|
| 0 | Herramientas y accesos ([CONECTORES.md](CONECTORES.md)) | 👤 + Claude | 30-45 min |
| 1 | Lanzar el notebook en Kaggle por CLI | Claude (+ 👤 1 vez: secreto) | 20 min |
| 2 | Esperar la corrida; mientras, preparar el paper | Kaggle / Claude | 1-2 h |
| 3 | Bajar salidas, validar, commit | Claude | 30 min |
| 4 | Paper v2 (md → LaTeX → PDF) | Claude, revisa 👤 | 2-3 h |
| 5 | App con modelo real y capturas | Claude | 1 h |
| 6 | Cierre: README, push, entrega | Claude + 👤 | 30 min |

Margen: 2-3 h para reintentos (Kaggle se corta, falta un permiso, etc.).

---

## Fase 1. Lanzar el notebook en Kaggle (Claude)

El notebook `notebooks/kaggle_pipeline.ipynb` clona el repo, baja AIROGS-light v2 (kagglehub) y PAPILA (figshare), extrae embeddings, corre LR / SVM-RBF / QSVM y empaqueta todo en `salidas.zip`. No hay que subir datos.

1. Leer el usuario de Kaggle con `kaggle config view` (no abrir ni imprimir el token).
2. Preparar una carpeta temporal **fuera del repo** con el notebook y la metadata:

   ```powershell
   $k = "$env:TEMP\kaggle_push"; New-Item -ItemType Directory -Force $k | Out-Null
   Copy-Item notebooks\kaggle_pipeline.ipynb $k\
   (Get-Content kaggle\kernel-metadata.example.json) -replace 'KAGGLE_USER','<usuario>' | Set-Content $k\kernel-metadata.json
   kaggle kernels push -p $k
   ```

   La metadata ya pide GPU e Internet y deja el notebook privado.
3. 👤 **Solo la primera vez:** abrir `https://www.kaggle.com/code/<usuario>/tamizaje-glaucoma-pipeline/edit` → **Add-ons → Secrets** → activar `HF_TOKEN` para este notebook. Luego Claude vuelve a correr `kaggle kernels push -p $k`. (Kaggle no permite adjuntar secretos por CLI. Si el log dice que falta `HF_TOKEN`, repetir este paso.)
4. Seguir el estado con `kaggle kernels status <usuario>/tamizaje-glaucoma-pipeline` cada 10-15 min, no más seguido.

**Si falla:** `kaggle kernels output <usuario>/tamizaje-glaucoma-pipeline -p $env:TEMP\kaggle_out` baja también el log. Errores típicos: sin GPU o Internet (falta verificar el teléfono en Kaggle, paso 👤), `401` de Hugging Face (no se aceptaron las condiciones de RETFound o el secreto no está activado), sesión cortada (volver a hacer push).

**Plan B (sin Kaggle), en una PC con GPU NVIDIA:**

```powershell
pip install torch --index-url https://download.pytorch.org/whl/cu121
pip install -r requirements-exp.txt timm huggingface_hub kagglehub
kaggle datasets download deathtrooper/glaucoma-dataset-eyepacs-airogs-light-v2 -p data\airogs --unzip
# PAPILA: https://ndownloader.figshare.com/files/35013982 → descomprimir en data\papila
$env:HF_TOKEN = "<lo pone la persona, no Claude>"
python src\pipeline.py --airogs data\airogs --papila data\papila --work data\work
```

`data/` no se sube a Git. Es más lento que Kaggle; úsalo solo si Kaggle no funciona.

## Fase 2. Mientras corre (Claude)

- Correr `python -m pytest -q` y dejar los tests en verde.
- Preparar en `paper/preprint.md` los encabezados de las nuevas secciones (Resultados, Discusión, Conclusión) con `[PENDIENTE]` donde irán cifras.
- No escribir ninguna cifra todavía.

## Fase 3. Traer resultados (Claude)

1. `kaggle kernels output <usuario>/tamizaje-glaucoma-pipeline -p $env:TEMP\kaggle_out`
2. Descomprimir `salidas.zip` y copiar al repo:
   - `results/*.csv` y `results/run_info.json` → `results/`
   - `tables/*.md` → `paper/tables/`
   - `figures/*` → `results/model_figures/`
   - `app_model/app_model.joblib` y `app_model/thresholds.json` → `app/model/`
3. Validar: `python src\plot_model_comparisons.py --input results\model_performance.csv --output-dir results\model_figures`. Si el validador rechaza el CSV, **no se arregla a mano**: se corrige el código y se vuelve a correr.
4. Commit y push: "Add experiment results from Kaggle run <fecha>".

## Fase 4. Paper v2 (Claude escribe, 👤 revisa)

Regla de oro: **cada cifra del paper sale de `results/*.csv` o de `paper/tables/*.md`**, copiada tal cual. Nada de redondeos nuevos ni cifras "de memoria".

1. En `paper/preprint.md`:
   - Cambiar la Sección 5 de "Estado de la implementación" a incluir los resultados, o agregar "Resultados" después de Métodos (mantener la Sección 5 actual como "Implementación").
   - Resultados: tabla de AUC en PAPILA (externo), tabla de sensibilidad a 95% de especificidad con la especificidad realizada, comparación pareada RETFound−DINOv2 y QSVM−SVM-RBF (`paired_model_effects.csv`), test interno AIROGS como secundario, número de casi-duplicados excluidos (`near_duplicates.csv`).
   - Discusión: responder las tres preguntas de la Sección 6 (Análisis previsto) **según salgan los datos**. Empate o desventaja del QSVM es un resultado válido; decirlo así.
   - Conclusión corta. Actualizar el Resumen: quitar "Los resultados experimentales se publicarán en una versión posterior" y poner el hallazgo principal con sus cifras.
   - Figuras de `results/model_figures/` (las curvas por fracción de etiquetas).
2. Pasar lo mismo a `paper/latex/preprint.tex` con la plantilla IEEE que ya está (tablas con `table` + `tabular`, figuras con `\includegraphics[width=\columnwidth]{...pdf}`). No tocar autores ni la estructura de la plantilla.
3. Compilar dos veces en `paper/latex/`: `pdflatex -interaction=nonstopmode preprint.tex` (o `tectonic -X compile preprint.tex`). Revisar que no haya `??` ni errores. Subir solo `.tex` y `.pdf`.
4. Opcional: `pandoc paper/preprint.md -o paper/export/preprint.docx --resource-path=paper`.
5. Verificación automática antes del commit: un script que saque todos los números de la sección de Resultados y confirme que cada uno aparece en algún CSV o tabla. Si alguno no aparece, se corrige.
6. 👤 Leer el PDF. Claude ajusta lo que pidan.

## Fase 5. App (Claude)

```powershell
pip install torch --index-url https://download.pytorch.org/whl/cu121
pip install -r requirements-app.txt
uvicorn app.server:app --port 8000
```

`HF_TOKEN` tiene que estar en el entorno (lo pone la persona). Claude abre `http://localhost:8000` en el navegador integrado de Claude Code, prueba las 4 fotos de `app/static/ejemplos/` y una foto degradada, y guarda capturas en `docs/capturas/`. No se suben imágenes de pacientes salvo esas 4 de PAPILA que ya están en el repo.

URL pública opcional (solo para la demo, la PC debe quedar prendida): `cloudflared tunnel --url http://localhost:8000`.

## Fase 6. Cierre

- Claude: actualizar `README.md` (qué hay, cómo reproducir), marcar en este archivo qué fases quedaron hechas, commit y push a `main`.
- 👤 Envío a TechRxiv u otro lugar: lo hace una persona con su cuenta (Claude no crea cuentas ni acepta términos por nadie).

## Definición de terminado

- [x] `results/model_performance.csv` real en `main` y aceptado por el validador (corrida local en GTX 1060, 15 dic 2026, Plan B).
- [x] `paper/tables/` y `results/model_figures/` generados desde ese CSV.
- [x] `paper/preprint.md` y `paper/latex/preprint.tex` con Resultados, Discusión y Conclusión; cero `[PENDIENTE]`; cada cifra rastreable a un CSV.
- [x] `paper/latex/preprint.pdf` recompilado sin errores.
- [x] App probada con el modelo real (15 dic 2026). Demo estática en https://tamizaje-glaucoma-demo.pages.dev. Sin capturas en `docs/capturas/`.
- [ ] Todo en `main`.
