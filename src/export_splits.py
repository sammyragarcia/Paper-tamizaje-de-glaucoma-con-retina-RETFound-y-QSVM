"""Export the partitions used in the experiments and the duplicate audits, without images.

Input: the work folder written by pipeline.py (index.csv and results/*.csv) and the
local image copies. Output in results/splits/ (and results/near_duplicates.csv):

- splits.csv: one row per image used (AIROGS-light v2 train/val/test, PAPILA without
  suspects): portable path inside its dataset, dataset, split, role, label, patient_id,
  eye, MD5 of the file and whether it was excluded as a near duplicate.
- exact_duplicate_groups.csv: files with identical MD5 (any dataset, any split).
- partition_audit.json: counts per split, SHA-256 of splits.csv, duplicate totals and a
  diagnostic of the near-duplicate rule (by label, and the same rule on DINOv2).
- ../near_duplicates.csv: the pipeline's near-duplicate table with portable paths.

Only paths are rewritten (to be machine independent); every value comes from the run.
"""

import argparse
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

import experiments as ex

DATASET_ROOTS = {"airogs_light_v2": "eyepac-light-v2-512-jpg", "papila": "FundusImages"}


def portable(path):
    """Path from the dataset's own top folder, with forward slashes."""
    parts = Path(str(path).replace("\\", "/")).parts
    for root in DATASET_ROOTS.values():
        if root in parts:
            return "/".join(parts[parts.index(root):])
    return Path(path).name


def md5_file(path):
    digest = hashlib.md5()
    with open(path, "rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--work", default="data/work")
    parser.add_argument("--output", default="results")
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()
    work, output = Path(args.work), Path(args.output)
    splits_dir = output / "splits"
    splits_dir.mkdir(parents=True, exist_ok=True)

    index = pd.read_csv(work / "index.csv", keep_default_na=False)
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        index["md5"] = list(pool.map(md5_file, index["path"]))

    near = pd.read_csv(work / "results" / "near_duplicates.csv")
    excluded = set(near.loc[near["excluded"], "path"])
    index["near_duplicate_excluded"] = index["path"].isin(excluded)
    index["path"] = index["path"].map(portable)

    columns = ["path", "dataset", "split", "role", "label", "patient_id", "eye", "md5", "near_duplicate_excluded"]
    splits = index[columns].sort_values(["dataset", "split", "path"]).reset_index(drop=True)
    splits_path = splits_dir / "splits.csv"
    splits.to_csv(splits_path, index=False, lineterminator="\n")

    groups = []
    for digest, members in splits.groupby("md5"):
        if len(members) < 2:
            continue
        keys = sorted(set(members["dataset"] + ":" + members["split"]))
        groups.append(
            {
                "md5": digest,
                "n_files": len(members),
                "dataset_splits": "|".join(keys),
                "cross_split": len(keys) > 1,
                "paths": "|".join(sorted(members["path"])),
            }
        )
    groups = pd.DataFrame(groups, columns=["md5", "n_files", "dataset_splits", "cross_split", "paths"])
    groups.to_csv(splits_dir / "exact_duplicate_groups.csv", index=False, lineterminator="\n")

    near_out = near.copy()
    near_out["path"] = near_out["path"].map(portable)
    near_out["nearest_train_path"] = near_out["nearest_train_path"].map(portable)
    near_out.to_csv(output / "near_duplicates.csv", index=False, lineterminator="\n")

    audit = {
        "splits_file": splits_path.as_posix(),
        "splits_file_sha256": sha256_file(splits_path),
        "rows": int(len(splits)),
        "counts": {
            f"{d}|{s}|{lab}": int(n)
            for (d, s, lab), n in splits.groupby(["dataset", "split", "label"]).size().items()
        },
        "partition_policy": "AIROGS-light v2: published train/validation/test folders. "
        "PAPILA: external test only, suspects (diagnosis 2) removed.",
        "patient_level_partition": "AIROGS-light v2 has no patient id (unverified); PAPILA keeps patient_id.",
        "exact_duplicate_groups": int(len(groups)),
        "cross_split_exact_duplicate_groups": int(groups["cross_split"].sum()) if len(groups) else 0,
        "near_duplicate_threshold_cosine": 0.95,
        "near_duplicates_excluded": {
            str(k): int(v) for k, v in near.groupby("test_dataset")["excluded"].sum().items()
        },
    }
    # Diagnostic of the near-duplicate rule: same rule on DINOv2 embeddings and the
    # distribution of the RETFound similarities it thresholds.
    labels = dict(zip(splits["path"], splits["label"]))
    near_out["label"] = near_out["path"].map(labels)
    audit["near_duplicates_excluded_by_label"] = {
        f"{t}|label={int(lab)}": f"{int(g['excluded'].sum())}/{len(g)}"
        for (t, lab), g in near_out.groupby(["test_dataset", "label"])
    }
    audit["retfound_max_cosine_median"] = {
        str(t): round(float(g["max_cosine"].median()), 3) for t, g in near.groupby("test_dataset")
    }
    dino_path = work / "embeddings" / "DINOv2.npy"
    if dino_path.exists():
        raw_index = pd.read_csv(work / "index.csv", keep_default_na=False)
        dino = ex.find_near_duplicates(raw_index, np.load(dino_path))
        audit["dinov2_same_rule_excluded"] = {
            str(t): int(g["excluded"].sum()) for t, g in dino.groupby("test_dataset")
        }
        audit["dinov2_max_cosine_median"] = {
            str(t): round(float(g["max_cosine"].median()), 3) for t, g in dino.groupby("test_dataset")
        }
    (splits_dir / "partition_audit.json").write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(audit, indent=2))


if __name__ == "__main__":
    main()
