# Cómo correr todo

Hay dos partes: (1) un notebook en Kaggle produce todos los resultados y el modelo de la app; (2) la PC con la GTX 1060 sirve la app.

## 1. Preparar (una vez, ~15 min)

1. **RETFound:** en Hugging Face, entra a `YukunZhou/RETFound_mae_natureCFP`, acepta las condiciones y crea un token de lectura (Settings → Access Tokens).
2. **GitHub:** el repo es privado. Crea un token de GitHub de solo lectura para este repo (Settings → Developer settings → Fine-grained tokens).
3. **PAPILA:** descárgala de figshare (enlace en el plan del proyecto) y súbela a Kaggle como dataset privado (Datasets → New Dataset). Sube la carpeta tal cual, con las imágenes y las hojas de datos clínicos (`.xlsx`).
4. **Notebook nuevo en Kaggle:**
   - Settings → Accelerator: **GPU T4 x2** (o P100) e **Internet on**.
   - Add-ons → Secrets: `HF_TOKEN` (Hugging Face) y `GH_TOKEN` (GitHub).
   - Add Input: `glaucoma-dataset-eyepacs-airogs-light-v2` y tu dataset de PAPILA.

## 2. Correr en Kaggle (1-2 h, casi todo es extraer embeddings)

Celda 1: traer el código.

```python
from kaggle_secrets import UserSecretsClient
gh = UserSecretsClient().get_secret("GH_TOKEN")
!git clone https://{gh}@github.com/sammyragarcia/Paper-tamizaje-de-glaucoma-con-retina-RETFound-y-QSVM.git repo
!ls /kaggle/input
```

Celda 2: ajustar las dos rutas según lo que mostró `ls` y correr todo.

```python
AIROGS = "/kaggle/input/glaucoma-dataset-eyepacs-airogs-light-v2"
PAPILA = "/kaggle/input/CAMBIAR-papila"
!python repo/src/pipeline.py --airogs {AIROGS} --papila {PAPILA} --work /kaggle/working
```

Revisar en la salida:
- Las cuentas de PAPILA: `0 healthy, 1 glaucoma, 2 suspect`. Los sospechosos se excluyen.
- Las cuentas de AIROGS: deben salir 8000 / 770 / 770.
- Cuántos casi-duplicados se excluyeron por test. Si son muchos (más del 5%), avisar antes de usar los resultados.

Si PAPILA no se lee bien (cambió el formato de las hojas), arma un CSV con columnas `path,label,patient_id,eye` (label: 0 sano, 1 glaucoma, 2 sospechoso) y agrega `--papila-labels ruta.csv`.

Si la sesión se corta, vuelve a correr la celda 2: los embeddings ya calculados no se repiten.

Celda 3: empaquetar lo que hay que subir al repo.

```python
!cd /kaggle/working && zip -r salidas.zip results app_model index.csv
```

Descarga `salidas.zip` (panel Output). **No subas los `.npy` a GitHub** (son grandes; si quieres guardarlos, crea un dataset privado de Kaggle con ellos).

## 3. Subir resultados y generar tablas (en cualquier PC)

```powershell
# desde la carpeta del repo, con salidas.zip descomprimido en una carpeta temporal
Copy-Item salidas\results\* results\
Copy-Item salidas\app_model\* app\model\
python src\make_tables.py
python src\plot_model_comparisons.py --input results\model_performance.csv
git add results app\model paper\tables
git commit -m "Add experiment results"
git push
```

`index.csv` tiene rutas de Kaggle; no hace falta subirlo.

## 4. Levantar la app (PC con la GTX 1060)

```powershell
pip install torch --index-url https://download.pytorch.org/whl/cu121
pip install -r requirements-app.txt
$env:HF_TOKEN = "tu-token-de-hugging-face"
uvicorn app.server:app --port 8000
```

Abrir http://localhost:8000. Para una URL pública temporal, en otra terminal:

```powershell
cloudflared tunnel --url http://localhost:8000
```

`cloudflared` se instala con `winget install Cloudflare.cloudflared`. La app solo funciona mientras la PC esté prendida.
