# CLAUDE.md

Las instrucciones completas del proyecto están en `AGENTS.md` (se importan abajo). El trabajo pendiente está en `docs/PLAN_1_DIA.md` y la preparación en `docs/CONECTORES.md`.

@AGENTS.md

## Lo mínimo, por si no lees nada más

- **Cero cifras inventadas:** todo número de resultados sale de `results/*.csv` o `paper/tables/*.md`; si no existe, `[PENDIENTE]`.
- **Umbral en validación, nunca en el test.** El resultado principal es PAPILA.
- **Sin datos, pesos, embeddings ni tokens en Git.** Claude no toca credenciales.
- **Paper en español**, `preprint.md` y `latex/preprint.tex` iguales en contenido; recompilar el PDF.
- **Trabajar en `main`, `git pull` al empezar, commit + push al terminar cada fase** (autorizado por el equipo; nunca `--force`).
