# AGENTS.md: instrucciones para Claude Code (y cualquier agente) en este repo

Preprint de estudiantes de IEEE Computer Society PUCP: embeddings congelados de **RETFound vs DINOv2** para tamizaje de glaucoma con pocas etiquetas (1%, 10%, 100%), y **QSVM simulado vs SVM-RBF ajustado**. Test externo: PAPILA. Incluye una app web educativa (no diagnóstica).

Estado al 15 dic 2026: experimentos ejecutados (Plan B local, GTX 1060) y paper con resultados, discusión y conclusiones por objetivo, respondiendo la revisión del Entregable 4. Lo que queda está en **[`docs/PLAN_1_DIA.md`](docs/PLAN_1_DIA.md)** (app probada; demo estática en https://tamizaje-glaucoma-demo.pages.dev). Antes, la persona debe tener lo de **[`docs/CONECTORES.md`](docs/CONECTORES.md)**.

## Cómo empezar una sesión

1. Leer este archivo, `docs/PLAN_1_DIA.md` y `docs/CONECTORES.md`.
2. Ver qué fases del plan ya están hechas: `git log --oneline -15`, existencia de `results/model_performance.csv`, `[PENDIENTE]` en `paper/preprint.md`.
3. Comprobar herramientas (sección 5 de `docs/CONECTORES.md`) y decirle a la persona en una lista corta qué le falta hacer a ella.
4. Seguir el plan desde la primera fase no terminada. Usar la lista de tareas para mostrar el avance.

## Reglas que no se rompen

1. **Ninguna cifra inventada.** Toda cifra de rendimiento (AUC, sensibilidad, especificidad, diferencias, intervalos, conteos de duplicados) sale de `results/*.csv` o de `paper/tables/*.md` generadas por `src/make_tables.py`, copiada tal cual. Si no existe todavía, se escribe `[PENDIENTE]`. Ni "aproximadamente", ni redondeos nuevos, ni números de ejemplo.
2. **El umbral se elige en la validación de AIROGS, nunca en el test.** El resultado principal es el de PAPILA (test externo). El test interno de AIROGS es secundario.
3. **No arreglar resultados a mano.** Si el validador (`src/plot_model_comparisons.py`) rechaza un CSV, se corrige el código y se vuelve a correr.
4. **No cambiar el protocolo** (fracciones, semillas 0-4, q ∈ {4, 6, 8}, grillas, PAPILA sin sospechosos, coseno ≥ 0,95) sin que el equipo lo pida. Si se cambia, se actualiza el paper en la misma sesión.
5. **El QSVM puede perder o empatar.** Se reporta tal cual; no se buscan configuraciones nuevas para que gane.
6. **Datos y secretos fuera de Git:** nada de imágenes de datasets (salvo las 4 de `app/static/ejemplos/`), pesos (`*.pth`, `*.pt`), embeddings (`*.npy`), `kaggle.json`, tokens ni `.env`. Revisar `git status` antes de cada commit.
7. **Claude no maneja credenciales:** no pide, no lee, no imprime ni escribe tokens o contraseñas. Si falta uno, le dice a la persona qué paso de `docs/CONECTORES.md` hacer.
8. **La app es educativa, no diagnóstica.** No quitar ese aviso ni el de "umbral provisional". No guarda imágenes.
9. **Paper:** texto en español. `paper/preprint.md` es la fuente; `paper/latex/preprint.tex` se mantiene igual en contenido con la plantilla IEEE conference (`IEEEtran`). No tocar autores ni reintroducir texto guía de la plantilla. Recompilar el PDF después de cada cambio y subir solo `.tex` y `.pdf` (no `.aux`, `.log`).
10. **Git:** se trabaja directo en `main`. Al terminar cada fase: tests en verde, commit con mensaje claro y `git push`. El equipo ya autorizó el push; no hace falta preguntar. Antes de empezar: `git pull`. Nunca `push --force`.

## Mapa del repo

| Ruta | Qué es |
|---|---|
| `notebooks/kaggle_pipeline.ipynb` | Corre todo en Kaggle y deja `salidas.zip` |
| `kaggle/kernel-metadata.example.json` | Metadata para lanzar el notebook con `kaggle kernels push` |
| `src/pipeline.py` | Embeddings, casi-duplicados, LR / SVM-RBF / QSVM, CSV de resultados, modelo de la app |
| `src/quantum_kernel.py` | Kernel ZZ simulado (NumPy) |
| `src/make_tables.py` | Tablas markdown del paper desde los CSV |
| `src/plot_model_comparisons.py` | Validador del protocolo + figuras de comparación |
| `tests/` | `python -m pytest -q` |
| `app/` | FastAPI + web estática; el modelo va en `app/model/` |
| `paper/preprint.md` | Paper (fuente) |
| `paper/latex/` | Versión IEEE (`preprint.tex`, `preprint.pdf`) |
| `results/` | Exploración, figuras de datos y (luego) resultados |
| `docs/PLAN.md` | Decisiones de alcance y por qué (sigue vigente) |
| `docs/PLAN_1_DIA.md` | **Plan activo** |
| `docs/CONECTORES.md` | Herramientas y accesos |
| `docs/EJECUCION.md` | Cómo correr a mano (Kaggle por la web, app) |

## Comandos frecuentes

```powershell
python -m pytest -q
python src\make_tables.py --results results --output paper\tables
python src\plot_model_comparisons.py --input results\model_performance.csv --output-dir results\model_figures
cd paper\latex; pdflatex -interaction=nonstopmode preprint.tex; pdflatex -interaction=nonstopmode preprint.tex
uvicorn app.server:app --port 8000
```

## Cuándo preguntarle a la persona

- Falta un acceso o un paso 👤 de `docs/CONECTORES.md`.
- Los resultados contradicen lo que dice el paper de forma que cambia la conclusión: escribir lo que dicen los datos y avisar.
- Algo del plan no se puede hacer en el día: decir qué queda y por qué, en vez de recortar en silencio.
