"""Educational glaucoma screening demo. Not a diagnostic device; images are never stored.

    set HF_TOKEN=...            (PowerShell: $env:HF_TOKEN="...")
    uvicorn app.server:app --port 8000
    cloudflared tunnel --url http://localhost:8000

Needs app/model/app_model.joblib and app/model/thresholds.json produced by src/pipeline.py.
"""

import io
import json
import os
import sys
from pathlib import Path

import joblib
import numpy as np
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.staticfiles import StaticFiles
from PIL import Image

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "src"))
import embeddings as emb  # noqa: E402

MAX_BYTES = 15 * 1024 * 1024
app = FastAPI(title="Tamizaje educativo de glaucoma")
state = {}


def load():
    if not state:
        import torch

        bundle = joblib.load(ROOT / "model" / "app_model.joblib")
        state["thresholds"] = json.loads((ROOT / "model" / "thresholds.json").read_text(encoding="utf-8"))
        state["scaler"], state["model"] = bundle["scaler"], bundle["model"]
        state["device"] = "cuda" if torch.cuda.is_available() else "cpu"
        state["encoder"] = emb.load_retfound(os.environ.get("HF_TOKEN")).to(state["device"])
    return state


@app.get("/api/health")
def health():
    return {"status": "ok", "model_loaded": bool(state)}


def classify(image):
    """PIL image -> traffic-light result. Shared by the API and app/build_demo.py."""
    import torch

    tensor = torch.from_numpy(emb.preprocess(image))[None]
    s = load()
    with torch.no_grad():
        features = s["encoder"](tensor.to(s["device"])).float().cpu().numpy()
    probability = float(s["model"].predict_proba(s["scaler"].transform(features))[0, 1])
    t = s["thresholds"]
    if probability > t["derivar_min_prob"]:
        level = "Derivar"
    elif probability > t["revisar_min_prob"]:
        level = "Revisar"
    else:
        level = "Bajo"
    return {
        "probabilidad_glaucoma": round(probability, 3),
        "semaforo": level,
        "umbral_estado": t["status"],
        "aviso": "Herramienta educativa. No es un diagnóstico; consulte a un oftalmólogo.",
    }


@app.post("/api/predict")
async def predict(file: UploadFile = File(...)):
    data = await file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "La imagen supera 15 MB.")
    try:
        image = Image.open(io.BytesIO(data))
        image.load()
    except Exception as error:  # noqa: BLE001
        raise HTTPException(400, "No se pudo leer la imagen.") from error
    finally:
        del data  # nothing is written to disk
    return classify(image)


app.mount("/", StaticFiles(directory=ROOT / "static", html=True), name="static")
