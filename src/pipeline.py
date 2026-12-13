"""End-to-end pipeline for Kaggle: index -> embeddings -> near duplicates -> experiments.

    python src/pipeline.py --airogs /kaggle/input/<airogs> --papila /kaggle/input/<papila> \
        --work /kaggle/working

Writes under --work:
    index.csv, embeddings/{RETFound,DINOv2}.npy
    results/near_duplicates.csv, results/model_performance.csv,
    results/internal_performance.csv, results/run_info.json
    app_model/app_model.joblib, app_model/thresholds.json
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import experiments as ex  # noqa: E402

IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".tif", ".tiff"}
AIROGS_ROLES = {"train": "train", "validation": "val", "val": "val", "test": "internal_test"}


def index_airogs(root):
    rows = []
    for path in sorted(Path(root).rglob("*")):
        if path.suffix.lower() not in IMAGE_SUFFIXES:
            continue
        parts = [p.lower() for p in path.parts]
        split = next((p for p in parts if p in AIROGS_ROLES), None)
        label = "RG" if "RG" in path.parts else ("NRG" if "NRG" in path.parts else None)
        if split is None or label is None:
            continue
        rows.append(
            {
                "path": str(path),
                "dataset": "airogs_light_v2",
                "label": int(label == "RG"),
                "split": split,
                "patient_id": "",
                "eye": "",
                "role": AIROGS_ROLES[split],
                "test_name": ex.INTERNAL_TEST if split == "test" else "",
            }
        )
    frame = pd.DataFrame(rows)
    if frame.empty:
        raise FileNotFoundError(f"No AIROGS images with split/RG|NRG folders under {root}")
    return frame


def _read_papila_sheet(path):
    """PAPILA sheets: 3 header rows; column 0 holds IDs like '#002', 'Diagnosis' is a header cell."""
    raw = pd.read_excel(path, header=None)
    header = raw.head(3).astype(str).apply(lambda col: col.str.strip().str.lower())
    diagnosis_cols = [c for c in raw.columns if (header[c] == "diagnosis").any()]
    if not diagnosis_cols:
        raise ValueError(f"Could not find a Diagnosis column in {path}")
    ids = raw[0].astype(str).str.strip()
    data = raw[ids.str.match(r"^#?\d+$")]
    return pd.DataFrame({"id": data[0].astype(str), "diagnosis": data[diagnosis_cols[0]]})


def index_papila(root, labels_csv=None):
    """Binary glaucoma (1) vs healthy (0); suspects (2) are excluded.

    labels_csv overrides the spreadsheet parsing: columns path,label,patient_id,eye.
    """
    if labels_csv:
        frame = pd.read_csv(labels_csv)
    else:
        images = {p.stem.upper(): p for p in Path(root).rglob("*") if p.suffix.lower() in IMAGE_SUFFIXES}
        rows = []
        for sheet_path in sorted(Path(root).rglob("*.xlsx")):
            eye = "OD" if re.search(r"od", sheet_path.stem, re.I) else (
                "OS" if re.search(r"os", sheet_path.stem, re.I) else None)
            if eye is None:
                continue
            for record in _read_papila_sheet(sheet_path).itertuples(index=False):
                digits = re.sub(r"\D", "", str(record.id))
                if not digits or pd.isna(record.diagnosis):
                    continue
                name = f"RET{int(digits):03d}{eye}"
                if name not in images:
                    print(f"PAPILA: no image for {name}")
                    continue
                rows.append(
                    {
                        "path": str(images[name]),
                        "label": int(record.diagnosis),
                        "patient_id": f"papila_{int(digits):03d}",
                        "eye": eye,
                    }
                )
        frame = pd.DataFrame(rows)
    if frame.empty:
        raise FileNotFoundError(f"No PAPILA images/labels under {root}")
    print("PAPILA diagnosis counts (0 healthy, 1 glaucoma, 2 suspect):",
          frame["label"].value_counts().sort_index().to_dict())
    frame = frame[frame["label"].isin([0, 1])].copy()
    frame["dataset"] = "papila"
    frame["split"] = "test"
    frame["role"] = "external_test"
    frame["test_name"] = ex.EXTERNAL_TEST
    return frame


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--airogs", required=True)
    parser.add_argument("--papila", required=True)
    parser.add_argument("--papila-labels", default=None)
    parser.add_argument("--work", default="/kaggle/working")
    parser.add_argument("--stage", choices=["all", "embed", "experiments"], default="all")
    parser.add_argument("--n-boot", type=int, default=1000)
    parser.add_argument("--batch-size", type=int, default=32)
    args = parser.parse_args()

    work = Path(args.work)
    (work / "embeddings").mkdir(parents=True, exist_ok=True)
    (work / "results").mkdir(parents=True, exist_ok=True)
    index_path = work / "index.csv"
    if index_path.exists():
        index = pd.read_csv(index_path, keep_default_na=False)
    else:
        index = pd.concat(
            [index_airogs(args.airogs), index_papila(args.papila, args.papila_labels)],
            ignore_index=True,
        )
        index.to_csv(index_path, index=False)
    print(index.groupby(["dataset", "role", "label"]).size())

    if args.stage in {"all", "embed"}:
        import embeddings as emb

        token = os.environ.get("HF_TOKEN")
        if token is None:
            try:
                from kaggle_secrets import UserSecretsClient

                token = UserSecretsClient().get_secret("HF_TOKEN")
            except Exception:  # noqa: BLE001 - outside Kaggle
                pass
        loaders = {"RETFound": lambda: emb.load_retfound(token), "DINOv2": emb.load_dinov2}
        for name, load in loaders.items():
            target = work / "embeddings" / f"{name}.npy"
            if target.exists():
                print(f"{name}: embeddings already present, skipping")
                continue
            print(f"{name}: extracting {len(index)} images")
            np.save(target, emb.extract(load(), index["path"].tolist(), args.batch_size))

    if args.stage in {"all", "experiments"}:
        embeddings = {name: np.load(work / "embeddings" / f"{name}.npy") for name in ("RETFound", "DINOv2")}
        for name, matrix in embeddings.items():
            if len(matrix) != len(index):
                raise ValueError(f"{name}: {len(matrix)} embeddings for {len(index)} images")

        duplicates = ex.find_near_duplicates(index, embeddings["RETFound"])
        duplicates.to_csv(work / "results" / "near_duplicates.csv", index=False)
        excluded = set(duplicates.loc[duplicates["excluded"], "path"])
        index["excluded"] = index["path"].isin(excluded)
        print("Near duplicates excluded per test:", duplicates.groupby("test_dataset")["excluded"].sum().to_dict())

        external, internal = ex.run_experiments(index, embeddings, n_boot=args.n_boot)
        external.to_csv(work / "results" / "model_performance.csv", index=False)
        internal.to_csv(work / "results" / "internal_performance.csv", index=False)

        import joblib

        app_dir = work / "app_model"
        app_dir.mkdir(exist_ok=True)
        model, thresholds = ex.fit_app_model(index, embeddings["RETFound"])
        joblib.dump(model, app_dir / "app_model.joblib")
        (app_dir / "thresholds.json").write_text(json.dumps(thresholds, indent=2), encoding="utf-8")

        info = {
            "n_images": int(len(index)),
            "counts": {f"{k[0]}|{k[1]}|{k[2]}": int(v) for k, v in index.groupby(["dataset", "role", "label"]).size().items()},
            "near_duplicate_threshold": ex.NEAR_DUPLICATE_THRESHOLD,
            "near_duplicates_excluded": int(len(excluded)),
            "fractions": ex.FRACTIONS,
            "qsvm_fractions": ex.QSVM_FRACTIONS,
            "seeds": ex.SEEDS,
            "pca_dims": ex.PCA_DIMS,
            "specificity_target": ex.SPECIFICITY_TARGET,
            "n_boot": args.n_boot,
        }
        (work / "results" / "run_info.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
        print("Done. Results in", work / "results")


if __name__ == "__main__":
    main()
