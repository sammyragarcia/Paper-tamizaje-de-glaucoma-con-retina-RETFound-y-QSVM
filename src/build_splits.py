"""Build split tables from provided partitions and audit exact cross-split duplicates."""

import argparse
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd


def md5_file(path):
    digest = hashlib.md5()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def create_airogs_rows(workspace, spec):
    root = workspace / spec["path"]
    metadata = pd.read_csv(root / spec["metadata"])
    rows = []
    for row in metadata.itertuples(index=False):
        relative_path = (
            Path(spec["path"]) / str(row.folder) / str(row.label) / str(row.file_name)
        )
        if not (workspace / relative_path).is_file():
            raise FileNotFoundError(f"Image referenced by metadata is missing: {relative_path}")
        rows.append(
            {
                "path": relative_path.as_posix(),
                "dataset": spec["dataset_id"],
                "label": row.label,
                "patient_id": "",
                "eye": "",
                "split": row.folder,
            }
        )
    return rows


def create_rfmid_rows(workspace, spec):
    root = workspace / spec["path"]
    rows = []
    for split_spec in spec["splits"]:
        labels_path = root / split_spec["labels"]
        images_path = root / split_spec["images"]
        labels = pd.read_csv(labels_path)
        expected_names = {f"{int(value)}.png" for value in labels["ID"]}
        actual_paths = sorted(
            path for path in images_path.glob("*.png") if path.is_file()
        )
        actual_names = {path.name for path in actual_paths}
        if expected_names != actual_names:
            raise ValueError(
                f"RFMiD {split_spec['name']} image/label mismatch: "
                f"{len(expected_names - actual_names)} labels without files and "
                f"{len(actual_names - expected_names)} images without labels"
            )
        for row in labels.itertuples(index=False):
            image_path = images_path / f"{int(row.ID)}.png"
            rows.append(
                {
                    "path": image_path.relative_to(workspace).as_posix(),
                    "dataset": spec["dataset_id"],
                    "label": getattr(row, spec["amd_label_column"]),
                    "patient_id": "",
                    "eye": "",
                    "split": split_spec["name"],
                }
            )
    return rows


def write_splits(rows, output_path):
    frame = pd.DataFrame(
        rows,
        columns=["path", "dataset", "label", "patient_id", "eye", "split"],
    )
    frame.sort_values(["dataset", "split", "path"], inplace=True)
    frame.to_csv(output_path, index=False, lineterminator="\n")
    return frame


def audit_duplicates(workspace, frame, dataset, workers):
    selected = frame[frame["dataset"] == dataset]
    paths = [workspace / path for path in selected["path"]]
    missing = [path for path in paths if not path.is_file()]
    if missing:
        raise FileNotFoundError(f"Split table contains a missing image: {missing[0]}")

    hashes = []
    with ThreadPoolExecutor(max_workers=workers) as executor:
        for index, digest in enumerate(executor.map(md5_file, paths), start=1):
            hashes.append(digest)
            if index % 500 == 0 or index == len(paths):
                print(f"{dataset}: MD5 calculados {index}/{len(paths)}")

    by_hash = {}
    for (_, row), digest in zip(selected.iterrows(), hashes):
        by_hash.setdefault(digest, []).append(
            {"path": row["path"], "split": row["split"]}
        )

    duplicate_groups = []
    for digest, entries in sorted(by_hash.items()):
        if len(entries) < 2:
            continue
        splits = sorted({entry["split"] for entry in entries})
        duplicate_groups.append(
            {
                "dataset": dataset,
                "md5": digest,
                "splits": "|".join(splits),
                "cross_split": len(splits) > 1,
                "paths": "|".join(sorted(entry["path"] for entry in entries)),
            }
        )

    return duplicate_groups, len(paths)


def sha256_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(
        description="Export existing dataset splits and check exact duplicates."
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "configs" / "exploration.json",
    )
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    if args.workers < 1:
        parser.error("--workers must be at least 1")

    config_path = args.config.resolve()
    workspace = config_path.parent.parent
    config = json.loads(config_path.read_text(encoding="utf-8"))
    datasets = config["datasets"]
    output_dir = workspace / "results" / "splits"
    output_dir.mkdir(parents=True, exist_ok=True)

    rows_by_dataset = {
        datasets["airogs_light"]["dataset_id"]: create_airogs_rows(
            workspace, datasets["airogs_light"]
        ),
        datasets["rfmid"]["dataset_id"]: create_rfmid_rows(
            workspace, datasets["rfmid"]
        ),
    }

    all_rows = []
    manifest = {
        "seed": config["seed"],
        "partition_policy": "Preserve partitions already present in dataset files.",
        "patient_level_verified": False,
        "patient_id_policy": "Leave patient_id blank when the source provides no verified patient identifier.",
        "eye_id_policy": "Leave eye blank when the source does not identify the eye.",
        "datasets": {},
    }
    duplicate_rows = []

    for dataset_id, rows in rows_by_dataset.items():
        output_path = output_dir / f"{dataset_id}_splits.csv"
        frame = write_splits(rows, output_path)
        all_rows.extend(rows)
        duplicates, image_count = audit_duplicates(
            workspace, frame, dataset_id, args.workers
        )
        duplicate_rows.extend(duplicates)
        manifest["datasets"][dataset_id] = {
            "rows": len(frame),
            "images_hashed": image_count,
            "split_counts": {
                str(key): int(value)
                for key, value in frame["split"].value_counts().sort_index().items()
            },
            "patient_id_available": False,
            "patient_level_partition_status": "UNVERIFIED",
            "split_file": output_path.relative_to(workspace).as_posix(),
            "split_file_sha256": sha256_file(output_path),
            "exact_duplicate_groups": sum(
                duplicate["dataset"] == dataset_id for duplicate in duplicates
            ),
            "cross_split_exact_duplicate_groups": sum(
                duplicate["dataset"] == dataset_id and duplicate["cross_split"]
                for duplicate in duplicates
            ),
        }

    combined_path = output_dir / "splits.csv"
    combined_frame = write_splits(all_rows, combined_path)
    manifest["combined_split_file"] = combined_path.relative_to(workspace).as_posix()
    manifest["combined_split_file_sha256"] = sha256_file(combined_path)
    manifest["duplicate_report"] = (
        output_dir / "exact_duplicate_groups.csv"
    ).relative_to(workspace).as_posix()
    pd.DataFrame(
        duplicate_rows,
        columns=["dataset", "md5", "splits", "cross_split", "paths"],
    ).to_csv(output_dir / "exact_duplicate_groups.csv", index=False, lineterminator="\n")
    (output_dir / "partition_audit.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(f"Split tables and audit written to {output_dir}")
    print(
        f"Rows: {len(combined_frame)}. Patient-level partitioning remains unverified."
    )


if __name__ == "__main__":
    main()
