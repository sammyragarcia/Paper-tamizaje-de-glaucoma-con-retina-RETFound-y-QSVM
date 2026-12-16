"""Precompute the traffic light of the 4 example photos for the static online demo.

The static demo (app/static on Cloudflare Pages) has no server, so it cannot run RETFound.
For the example photos it shows these results, computed here with the real app model.

    python app/build_demo.py      # writes app/static/ejemplos/resultados.json
"""

import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
from app.server import classify  # noqa: E402

EXAMPLES = ROOT / "static" / "ejemplos"
TRUE_LABEL = {"glaucoma": "Glaucoma", "sano": "Sano"}


def main():
    results = {}
    for path in sorted(EXAMPLES.glob("*.jpg")):
        with Image.open(path) as image:
            result = classify(image)
        result["diagnostico_papila"] = TRUE_LABEL[path.stem.split("_")[0]]
        results[path.name] = result
        print(path.name, result["semaforo"], result["probabilidad_glaucoma"])
    out = EXAMPLES / "resultados.json"
    out.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("wrote", out)


if __name__ == "__main__":
    main()
