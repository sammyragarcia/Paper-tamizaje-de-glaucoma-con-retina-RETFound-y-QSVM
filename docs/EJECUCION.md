# Cómo correr todo

## Kaggle (resultados del paper): 5 clics

1. Entra a kaggle.com → **Create → New Notebook** → **File → Import Notebook** → pestaña **GitHub** → pega
   `https://github.com/sammyragarcia/Paper-tamizaje-de-glaucoma-con-retina-RETFound-y-QSVM/blob/main/notebooks/kaggle_pipeline.ipynb` → Import.
   (Si no aparece la pestaña GitHub: descarga ese archivo y súbelo con **File → Import Notebook → Upload**.)
2. Panel derecho → **Settings**: Accelerator **GPU T4 x2**, Internet **On** (pide verificar el teléfono una vez).
3. **Add-ons → Secrets → Add Secret**: nombre `HF_TOKEN`, valor tu token de Hugging Face (el que tiene acceso a RETFound). Marca la casilla para este notebook.
4. **Run All**. El notebook baja solo AIROGS-light v2 y PAPILA; no hay que subir nada. Tarda 1-2 h.
5. Al final, en **Output** descarga `salidas.zip` y pásamelo (o súbelo al repo en `results/`).

Si se corta la sesión, vuelve a darle Run All: los embeddings ya calculados no se repiten mientras siga la misma sesión.

## App (PC con la GTX 1060)

Necesita `app/model/app_model.joblib` y `app/model/thresholds.json`, que salen en `salidas.zip` (carpeta `app_model`).

```powershell
pip install torch --index-url https://download.pytorch.org/whl/cu121
pip install -r requirements-app.txt
$env:HF_TOKEN = "tu-token-de-hugging-face"
uvicorn app.server:app --port 8000
```

Abrir http://localhost:8000. URL pública temporal (en otra terminal):

```powershell
winget install Cloudflare.cloudflared
cloudflared tunnel --url http://localhost:8000
```

Fotos de prueba: `app/static/ejemplos/` (4 fotos de PAPILA: 2 sanas, 2 con glaucoma).
