"""Exploratory inventory and label-count figures for the locally available datasets."""

import argparse
import json
import random
from collections import Counter
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd
from PIL import Image


IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".tif", ".tiff"}


def read_config(config_path):
    with config_path.open(encoding="utf-8") as file:
        return json.load(file)


def image_files(directory):
    return sorted(
        path
        for path in directory.rglob("*")
        if path.is_file() and path.suffix.lower() in IMAGE_SUFFIXES
    )


def sample_resolutions(paths, sample_size, seed):
    selected = list(paths)
    if len(selected) > sample_size:
        selected = random.Random(seed).sample(selected, sample_size)

    sizes = Counter()
    for path in selected:
        with Image.open(path) as image:
            sizes[f"{image.width}x{image.height}"] += 1

    return "; ".join(
        f"{size}: {count}/{len(selected)}"
        for size, count in sorted(sizes.items(), key=lambda item: (-item[1], item[0]))
    ), len(selected)


def add_class_counts(rows, dataset, split, label_name, values):
    counts = values.value_counts(dropna=False).sort_index()
    for label, count in counts.items():
        rows.append(
            {
                "dataset": dataset,
                "split": split,
                "label_name": label_name,
                "label": str(label),
                "count": int(count),
            }
        )


def make_grouped_bar(counts, label_name, title, output_path):
    plot_data = counts[counts["label_name"] == label_name]
    if plot_data.empty:
        return False

    pivot = plot_data.pivot(index="split", columns="label", values="count").fillna(0)
    axis = pivot.plot(kind="bar", figsize=(8, 4.8), color=plt.cm.Set2.colors)
    axis.set_title(title)
    axis.set_xlabel("")
    axis.set_ylabel("Número de registros")
    axis.tick_params(axis="x", rotation=0)
    axis.legend(title="Etiqueta")
    axis.grid(axis="y", alpha=0.25)
    axis.set_axisbelow(True)
    for container in axis.containers:
        axis.bar_label(container, fmt="%.0f", padding=2, fontsize=8)
    axis.figure.tight_layout()
    axis.figure.savefig(output_path, dpi=180)
    plt.close(axis.figure)
    return True


def explore_airogs(workspace, spec, seed, sample_size, inventory, counts):
    root = workspace / spec["path"]
    metadata_path = root / spec["metadata"]
    metadata = pd.read_csv(metadata_path)
    required = {"file_name", "label", "folder"}
    missing = required.difference(metadata.columns)
    if missing:
        raise ValueError(f"{metadata_path} is missing columns: {sorted(missing)}")

    resolved_paths = [
        root / str(row.folder) / str(row.label) / str(row.file_name)
        for row in metadata.itertuples(index=False)
    ]
    actual_paths = image_files(root)
    if set(resolved_paths) != set(actual_paths):
        raise ValueError(
            "EyePACS-AIROGS-light metadata and image files do not match: "
            f"{len(set(resolved_paths) - set(actual_paths))} listed files are missing, "
            f"{len(set(actual_paths) - set(resolved_paths))} images are unlisted"
        )
    for split, frame in metadata.groupby("folder", sort=True):
        add_class_counts(counts, spec["name"], split, "label", frame["label"])

    resolutions, sampled = sample_resolutions(resolved_paths, sample_size, seed)
    inventory.append(
        {
            "dataset": spec["name"],
            "image_files": len(resolved_paths),
            "label_records": len(metadata),
            "split_counts": json.dumps(
                metadata["folder"].value_counts().sort_index().to_dict()
            ),
            "target_counts": json.dumps(
                [
                    {"split": split, "label": label, "count": int(count)}
                    for (split, label), count in metadata.groupby(
                        ["folder", "label"]
                    ).size().items()
                ]
            ),
            "target_availability": json.dumps({"label": "present"}),
            "resolution_sample": resolutions,
            "resolution_sample_n": sampled,
            "patient_id_available": "Not established by local metadata",
            "eye_available": "Not established by local metadata",
            "eyePACS_provenance": "source_dataset field is present; provenance needs brief/source confirmation",
            "license": spec["license"],
            "license_status": spec["license_status"],
            "link": spec["link"],
        }
    )


def explore_rfmid(workspace, spec, seed, sample_size, inventory, counts):
    root = workspace / spec["path"]
    all_paths = []
    split_frames = []
    split_count = {}
    target_counts = {}
    target_availability = {}

    for split_spec in spec["splits"]:
        split = split_spec["name"]
        labels_path = root / split_spec["labels"]
        images_path = root / split_spec["images"]
        labels = pd.read_csv(labels_path)
        files = image_files(images_path)
        split_count[split] = len(files)
        split_frames.append((split, labels))
        all_paths.extend(files)

        if "ID" not in labels.columns:
            raise ValueError(f"{labels_path} has no ID column to match image filenames")
        expected = {f"{int(value)}.png" for value in labels["ID"]}
        actual = {path.name for path in files}
        if expected != actual:
            raise ValueError(
                f"RFMiD {split} image/label mismatch: "
                f"{len(expected - actual)} labels without files and "
                f"{len(actual - expected)} image files without labels"
            )

        for target in [
            spec["amd_label_column"],
            spec["glaucoma_label_column"],
        ]:
            if target in labels.columns:
                add_class_counts(counts, spec["name"], split, target, labels[target])
                target_availability[target] = "present"
                target_counts[f"{split}_{target}"] = (
                    labels[target].value_counts().sort_index().to_dict()
                )
            else:
                target_availability[target] = "not present in local label tables"

    resolutions, sampled = sample_resolutions(all_paths, sample_size, seed)
    inventory.append(
        {
            "dataset": spec["name"],
            "image_files": len(all_paths),
            "label_records": sum(len(frame) for _, frame in split_frames),
            "split_counts": json.dumps(split_count, sort_keys=True),
            "target_counts": json.dumps(target_counts, sort_keys=True),
            "target_availability": json.dumps(
                target_availability, sort_keys=True
            ),
            "resolution_sample": resolutions,
            "resolution_sample_n": sampled,
            "patient_id_available": "ID links labels to image filenames; patient identity not established",
            "eye_available": "Not established by local label tables",
            "eyePACS_provenance": "Not stated in the local package; verify",
            "license": spec["license"],
            "license_status": spec["license_status"],
            "link": spec["link"],
        }
    )
    return target_availability


def explore_eyeq(workspace, spec, inventory, counts):
    total_rows = 0
    split_counts = {}
    targets = {}

    for file_spec in spec["files"]:
        path = workspace / file_spec["path"]
        frame = pd.read_csv(path)
        split = file_spec["split"]
        total_rows += len(frame)
        split_counts[split] = len(frame)
        if spec["quality_column"] not in frame.columns:
            raise ValueError(
                f"{path} has no {spec['quality_column']!r} quality column"
            )
        add_class_counts(
            counts, spec["name"], split, "quality_code", frame[spec["quality_column"]]
        )
        for column in ("quality", "DR_grade"):
            if column in frame.columns:
                targets[f"{split}_{column}"] = (
                    frame[column].value_counts(dropna=False).sort_index().to_dict()
                )

    inventory.append(
        {
            "dataset": spec["name"],
            "image_files": 0,
            "label_records": total_rows,
            "split_counts": json.dumps(split_counts, sort_keys=True),
            "target_counts": json.dumps(targets, sort_keys=True),
            "target_availability": json.dumps(
                {"quality": "present", "DR_grade": "present"},
                sort_keys=True,
            ),
            "resolution_sample": "No corresponding image files included with these CSVs",
            "resolution_sample_n": 0,
            "patient_id_available": "CSV filenames contain left/right tokens; patient grouping is unverified",
            "eye_available": "Filename suffix may encode eye; verify before use",
            "eyePACS_provenance": "Mentioned in the outline, not verified by local CSVs",
            "license": spec["license"],
            "license_status": spec["license_status"],
            "link": spec["link"],
        }
    )


def main():
    parser = argparse.ArgumentParser(
        description="Inventory local retinal datasets and plot exploratory label counts."
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "configs" / "exploration.json",
    )
    args = parser.parse_args()
    config_path = args.config.resolve()
    workspace = config_path.parent.parent
    config = read_config(config_path)
    output_dir = workspace / config["output_dir"]
    output_dir.mkdir(parents=True, exist_ok=True)

    inventory = []
    counts = []
    explore_airogs(
        workspace,
        config["datasets"]["airogs_light"],
        config["seed"],
        config["resolution_sample_size"],
        inventory,
        counts,
    )
    rfmid_targets = explore_rfmid(
        workspace,
        config["datasets"]["rfmid"],
        config["seed"],
        config["resolution_sample_size"],
        inventory,
        counts,
    )
    explore_eyeq(workspace, config["datasets"]["eyeq"], inventory, counts)

    inventory_frame = pd.DataFrame(inventory)
    count_frame = pd.DataFrame(counts)
    inventory_frame.to_csv(output_dir / "dataset_inventory.csv", index=False)
    count_frame.to_csv(output_dir / "class_counts.csv", index=False)

    plots = [
        (
            "label",
            config["datasets"]["airogs_light"]["name"],
            "Etiquetas provistas para glaucoma: EyePACS-AIROGS-light v2",
            "exploratory_glaucoma_label_counts.png",
        ),
        (
            config["datasets"]["rfmid"]["amd_label_column"],
            config["datasets"]["rfmid"]["name"],
            "Etiqueta ARMD provista por RFMiD (DMAE)",
            "exploratory_amd_label_counts.png",
        ),
        (
            "quality_code",
            config["datasets"]["eyeq"]["name"],
            "Códigos de calidad en CSV de EyeQ (imágenes no incluidas)",
            "exploratory_eyeq_quality_counts.png",
        ),
    ]
    for label_name, dataset_name, title, filename in plots:
        dataset_counts = count_frame[count_frame["dataset"] == dataset_name]
        if label_name in rfmid_targets and rfmid_targets[label_name] != "present":
            print(f"Skipping {title}: target column is absent from local labels.")
            continue
        make_grouped_bar(dataset_counts, label_name, title, output_dir / filename)

    print(f"Inventory: {output_dir / 'dataset_inventory.csv'}")
    print(f"Class counts: {output_dir / 'class_counts.csv'}")
    print(f"Exploratory figures: {output_dir}")
    print(
        "Note: these are dataset/label-count figures, not model-performance results."
    )


if __name__ == "__main__":
    main()
