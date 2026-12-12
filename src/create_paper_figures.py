"""Create publication-style descriptive figures from the local retinal datasets."""

import argparse
import json
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image


COLORS = {
    "blue": "#0072B2",
    "orange": "#D55E00",
    "green": "#009E73",
    "sky": "#56B4E9",
    "yellow": "#E69F00",
    "purple": "#CC79A7",
    "gray": "#666666",
}
SPLIT_ORDER = ["train", "validation", "test"]
IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".tif", ".tiff"}


def configure_style():
    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.size": 8,
            "axes.labelsize": 8,
            "axes.titlesize": 9,
            "legend.fontsize": 7,
            "xtick.labelsize": 7,
            "ytick.labelsize": 7,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.linewidth": 0.7,
            "xtick.major.width": 0.7,
            "ytick.major.width": 0.7,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "savefig.bbox": "tight",
        }
    )


def save_figure(figure, output_dir, figure_id):
    figure.savefig(output_dir / f"{figure_id}.png", dpi=300)
    figure.savefig(output_dir / f"{figure_id}.pdf")
    plt.close(figure)


def ordered_splits(frame):
    present = frame["split"].unique().tolist()
    return [split for split in SPLIT_ORDER if split in present]


def load_inputs(workspace, config):
    airogs_root = workspace / config["datasets"]["airogs_light"]["path"]
    airogs_metadata = pd.read_csv(
        airogs_root / config["datasets"]["airogs_light"]["metadata"]
    )
    airogs_metadata = airogs_metadata.rename(
        columns={"folder": "split", "label": "class_label"}
    )

    rfmid_spec = config["datasets"]["rfmid"]
    rfmid_frames = []
    for split_spec in rfmid_spec["splits"]:
        labels = pd.read_csv(workspace / rfmid_spec["path"] / split_spec["labels"])
        labels["split"] = split_spec["name"]
        rfmid_frames.append(labels[["ID", "ARMD", "split"]])
    rfmid = pd.concat(rfmid_frames, ignore_index=True)

    eyeq_frames = []
    for file_spec in config["datasets"]["eyeq"]["files"]:
        frame = pd.read_csv(workspace / file_spec["path"])
        frame["split"] = file_spec["split"]
        eyeq_frames.append(frame)
    eyeq = pd.concat(eyeq_frames, ignore_index=True)
    return airogs_metadata, rfmid, eyeq


def figure_partition_sizes(airogs, rfmid, output_dir, catalog):
    records = []
    for dataset, frame in [("EyePACS-AIROGS-light v2", airogs), ("RFMiD", rfmid)]:
        for split in SPLIT_ORDER:
            count = int((frame["split"] == split).sum())
            records.append({"dataset": dataset, "split": split, "images": count})
    data = pd.DataFrame(records)
    data.to_csv(output_dir / "figure_data_01_partition_sizes.csv", index=False)

    figure, axis = plt.subplots(figsize=(7.1, 3.4))
    x = np.arange(len(SPLIT_ORDER))
    width = 0.34
    for offset, (dataset, color) in enumerate(
        [
            ("EyePACS-AIROGS-light v2", COLORS["blue"]),
            ("RFMiD", COLORS["orange"]),
        ]
    ):
        values = (
            data[data["dataset"] == dataset]
            .set_index("split")
            .reindex(SPLIT_ORDER)["images"]
        )
        bars = axis.bar(
            x + (offset - 0.5) * width,
            values,
            width,
            label=dataset,
            color=color,
            edgecolor="white",
            linewidth=0.5,
        )
        axis.bar_label(bars, fmt="%.0f", padding=2, fontsize=7)
    axis.set_xticks(x, ["Train", "Validation", "Test"])
    axis.set_ylabel("Number of images")
    axis.set_title("Images available in the provided partitions")
    axis.legend(frameon=False, ncol=2, loc="upper right")
    axis.grid(axis="y", alpha=0.2, linewidth=0.5)
    axis.set_axisbelow(True)
    save_figure(figure, output_dir, "figure_01_partition_sizes")
    catalog.append(
        {
            "figure": "Figure 1",
            "file": "figure_01_partition_sizes",
            "caption": "Image counts in the native train, validation, and test partitions of the two local image datasets.",
            "data_status": "Observed local files; descriptive, not model performance.",
        }
    )


def figure_class_counts_and_shares(airogs, output_dir, catalog):
    counts = (
        airogs.groupby(["split", "class_label"])
        .size()
        .rename("count")
        .reset_index()
    )
    counts.to_csv(output_dir / "figure_data_02_airogs_class_counts.csv", index=False)
    splits = ordered_splits(counts)
    labels = ["NRG", "RG"]
    colors = {"NRG": COLORS["sky"], "RG": COLORS["orange"]}
    figure, axes = plt.subplots(1, 2, figsize=(7.1, 3.25))
    x = np.arange(len(splits))
    width = 0.34

    for offset, label in enumerate(labels):
        values = (
            counts[counts["class_label"] == label]
            .set_index("split")
            .reindex(splits)["count"]
            .fillna(0)
        )
        bars = axes[0].bar(
            x + (offset - 0.5) * width,
            values,
            width,
            label=label,
            color=colors[label],
            edgecolor="white",
            linewidth=0.5,
        )
        axes[0].bar_label(bars, fmt="%.0f", padding=2, fontsize=7)

    shares = counts.copy()
    shares["share"] = shares["count"] / shares.groupby("split")["count"].transform(
        "sum"
    )
    for label in labels:
        values = (
            shares[shares["class_label"] == label]
            .set_index("split")
            .reindex(splits)["share"]
            .fillna(0)
            .to_numpy()
        )
        axes[1].bar(
            x,
            values,
            0.56,
            bottom=(
                shares[shares["class_label"] == labels[0]]
                .set_index("split")
                .reindex(splits)["share"]
                .fillna(0)
                .to_numpy()
                if label == labels[1]
                else None
            ),
            label=label,
            color=colors[label],
            edgecolor="white",
            linewidth=0.5,
        )

    axes[0].set_title("Counts")
    axes[0].set_ylabel("Number of images")
    axes[1].set_title("Within-partition proportion")
    axes[1].set_ylabel("Share of images")
    axes[1].set_ylim(0, 1.08)
    axes[1].set_yticks(np.linspace(0, 1, 6), [f"{v:.0%}" for v in np.linspace(0, 1, 6)])
    for axis in axes:
        axis.set_xticks(x, [split.title() for split in splits])
        axis.grid(axis="y", alpha=0.2, linewidth=0.5)
        axis.set_axisbelow(True)
        axis.legend(frameon=False, title="Provided label")
    figure.suptitle("EyePACS-AIROGS-light v2 label distribution", y=1.02)
    figure.tight_layout()
    save_figure(figure, output_dir, "figure_02_airogs_label_distribution")
    catalog.append(
        {
            "figure": "Figure 2",
            "file": "figure_02_airogs_label_distribution",
            "caption": "Counts and within-partition proportions of the provided RG and NRG labels in EyePACS-AIROGS-light v2.",
            "data_status": "Observed labels; RG/NRG are source labels, not adjudicated patient-level outcomes.",
        }
    )


def wilson_interval(successes, total, z=1.959963984540054):
    if total == 0:
        return np.nan, np.nan
    proportion = successes / total
    denominator = 1 + z**2 / total
    center = (proportion + z**2 / (2 * total)) / denominator
    margin = (
        z
        * math.sqrt(proportion * (1 - proportion) / total + z**2 / (4 * total**2))
        / denominator
    )
    return max(0, center - margin), min(1, center + margin)


def figure_rfmid_distribution(rfmid, output_dir, catalog):
    records = []
    for split in SPLIT_ORDER:
        subset = rfmid[rfmid["split"] == split]
        total = len(subset)
        positive = int(subset["ARMD"].sum())
        lower, upper = wilson_interval(positive, total)
        records.append(
            {
                "split": split,
                "label": "No ARMD (0)",
                "count": total - positive,
                "total": total,
                "prevalence": 1 - positive / total,
                "lower": np.nan,
                "upper": np.nan,
            }
        )
        records.append(
            {
                "split": split,
                "label": "ARMD (1)",
                "count": positive,
                "total": total,
                "prevalence": positive / total,
                "lower": lower,
                "upper": upper,
            }
        )
    data = pd.DataFrame(records)
    data.to_csv(output_dir / "figure_data_03_rfmid_armd.csv", index=False)
    splits = SPLIT_ORDER
    x = np.arange(len(splits))
    figure, axes = plt.subplots(1, 2, figsize=(7.1, 3.25))

    for label, color in [
        ("No ARMD (0)", COLORS["sky"]),
        ("ARMD (1)", COLORS["orange"]),
    ]:
        values = (
            data[data["label"] == label]
            .set_index("split")
            .reindex(splits)["count"]
        )
        bars = axes[0].bar(
            x + (-0.17 if label == "No ARMD (0)" else 0.17),
            values,
            0.32,
            label=label,
            color=color,
            edgecolor="white",
            linewidth=0.5,
        )
        axes[0].bar_label(bars, fmt="%.0f", padding=2, fontsize=7)

    positive = data[data["label"] == "ARMD (1)"].set_index("split").reindex(splits)
    proportions = positive["prevalence"].to_numpy()
    lower_errors = proportions - positive["lower"].to_numpy()
    upper_errors = positive["upper"].to_numpy() - proportions
    axes[1].errorbar(
        x,
        proportions,
        yerr=np.vstack([lower_errors, upper_errors]),
        fmt="o",
        markersize=5,
        capsize=3,
        linewidth=1.2,
        color=COLORS["orange"],
    )
    for index, row in enumerate(positive.itertuples()):
        axes[1].annotate(
            f"{row.prevalence:.1%} ({int(row.count)}/{int(row.total)})",
            (index, row.prevalence),
            xytext=(0, 9),
            textcoords="offset points",
            ha="center",
            fontsize=7,
        )
    axes[0].set_ylabel("Number of images")
    axes[0].set_title("Counts")
    axes[1].set_ylabel("ARMD-positive proportion")
    axes[1].set_title("Prevalence with 95% Wilson CI")
    axes[1].set_ylim(0, 0.13)
    axes[1].set_yticks(np.arange(0, 0.131, 0.025), [f"{v:.1%}" for v in np.arange(0, 0.131, 0.025)])
    for axis in axes:
        axis.set_xticks(x, [split.title() for split in splits])
        axis.grid(axis="y", alpha=0.2, linewidth=0.5)
        axis.set_axisbelow(True)
    axes[0].legend(frameon=False, title="Source label")
    figure.suptitle("RFMiD ARMD label distribution", y=1.02)
    figure.tight_layout()
    save_figure(figure, output_dir, "figure_03_rfmid_armd_distribution")
    catalog.append(
        {
            "figure": "Figure 3",
            "file": "figure_03_rfmid_armd_distribution",
            "caption": "RFMiD ARMD label counts and positive prevalence across the published partitions; error bars are 95% Wilson intervals.",
            "data_status": "Observed source labels; intervals describe image-level proportions only and do not account for patient clustering.",
        }
    )


def figure_eyeq_distributions(eyeq, output_dir, catalog):
    for figure_number, column, title, filename, caption, label_name in [
        (
            4,
            "quality",
            "EyeQ quality-code distribution",
            "figure_04_eyeq_quality_codes",
            "Counts of EyeQ quality codes in the local train and test CSV files; category meanings are not inferred.",
            "quality code",
        ),
        (
            5,
            "DR_grade",
            "EyeQ DR-grade-code distribution",
            "figure_05_eyeq_dr_grade_codes",
            "Counts of DR-grade codes in the local EyeQ train and test CSV files; these labels are not glaucoma or AMD outcomes.",
            "DR grade code",
        ),
    ]:
        counts = (
            eyeq.groupby(["split", column])
            .size()
            .rename("count")
            .reset_index()
        )
        counts.to_csv(
            output_dir / f"figure_data_{figure_number:02d}_eyeq_{column}.csv",
            index=False,
        )
        categories = sorted(counts[column].unique())
        splits = ["train", "test"]
        x = np.arange(len(splits))
        width = 0.8 / len(categories)
        figure, axis = plt.subplots(figsize=(6.3, 3.2))
        colors = [
            COLORS["blue"],
            COLORS["orange"],
            COLORS["green"],
            COLORS["purple"],
            COLORS["yellow"],
        ]
        for category_index, category in enumerate(categories):
            values = (
                counts[counts[column] == category]
                .set_index("split")
                .reindex(splits)["count"]
                .fillna(0)
            )
            axis.bar(
                x + (category_index - (len(categories) - 1) / 2) * width,
                values,
                width,
                label=f"{label_name} {category}",
                color=colors[category_index % len(colors)],
                edgecolor="white",
                linewidth=0.4,
            )
        axis.set_xticks(x, ["Train CSV", "Test CSV"])
        axis.set_ylabel("Number of label records")
        axis.set_title(title)
        axis.legend(frameon=False, ncol=min(3, len(categories)))
        axis.grid(axis="y", alpha=0.2, linewidth=0.5)
        axis.set_axisbelow(True)
        figure.tight_layout()
        save_figure(figure, output_dir, filename)
        catalog.append(
            {
                "figure": f"Figure {figure_number}",
                "file": filename,
                "caption": caption,
                "data_status": "Observed CSV records; the associated EyeQ images are not present locally.",
            }
        )


def figure_label_budgets(airogs, rfmid, output_dir, catalog):
    records = []
    for dataset, frame, label_column, positive_label in [
        ("EyePACS-AIROGS-light v2", airogs, "class_label", "RG"),
        ("RFMiD", rfmid, "ARMD", 1),
    ]:
        train = frame[frame["split"] == "train"]
        total = len(train)
        fractions = [0.01, 0.10, 1.00]
        labels = sorted(train[label_column].unique())
        for fraction in fractions:
            for label in labels:
                available = int((train[label_column] == label).sum())
                records.append(
                    {
                        "dataset": dataset,
                        "fraction": fraction,
                        "fraction_label": f"{fraction:.0%}",
                        "label": str(label),
                        "expected_count": available * fraction,
                        "available_count": available,
                        "train_total": total,
                        "is_positive": label == positive_label,
                    }
                )
    data = pd.DataFrame(records)
    data.to_csv(output_dir / "figure_data_06_label_budgets.csv", index=False)
    figure, axes = plt.subplots(1, 2, figsize=(7.1, 3.3))
    colors = {
        "NRG": COLORS["sky"],
        "RG": COLORS["orange"],
        "0": COLORS["sky"],
        "1": COLORS["orange"],
    }

    for axis, dataset in zip(
        axes, ["EyePACS-AIROGS-light v2", "RFMiD"]
    ):
        subset = data[data["dataset"] == dataset]
        fractions = [0.01, 0.10, 1.00]
        x = np.arange(len(fractions))
        bottom = np.zeros(len(fractions))
        for label in sorted(subset["label"].unique()):
            values = (
                subset[subset["label"] == label]
                .set_index("fraction")
                .reindex(fractions)["expected_count"]
                .fillna(0)
                .to_numpy()
            )
            axis.bar(
                x,
                values,
                0.56,
                bottom=bottom,
                color=colors[label],
                label=(
                    "ARMD positive" if dataset == "RFMiD" and label == "1"
                    else "No ARMD" if dataset == "RFMiD"
                    else "RG" if label == "RG"
                    else "NRG"
                ),
                edgecolor="white",
                linewidth=0.5,
            )
            bottom += values
        axis.set_xticks(x, ["1%", "10%", "100%"])
        axis.set_title(dataset)
        axis.set_ylabel("Expected labeled training images")
        axis.grid(axis="y", alpha=0.2, linewidth=0.5)
        axis.set_axisbelow(True)
        axis.legend(frameon=False, fontsize=7)
        for index, count in enumerate(bottom):
            axis.annotate(
                f"n={count:.0f}",
                (index, count),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                fontsize=7,
            )
    figure.suptitle(
        "Nominal low-label training budgets from the existing train partitions",
        y=1.04,
    )
    figure.text(
        0.5,
        -0.02,
        "Expected class counts assume sampling proportional to the observed train labels; they are not trained results.",
        ha="center",
        fontsize=7,
        color=COLORS["gray"],
    )
    figure.tight_layout()
    save_figure(figure, output_dir, "figure_06_low_label_budgets")
    catalog.append(
        {
            "figure": "Figure 6",
            "file": "figure_06_low_label_budgets",
            "caption": "Nominal 1%, 10%, and 100% label budgets computed from the existing training partitions, with expected class counts based on observed prevalence.",
            "data_status": "Experimental-design calculation only; not sampled subsets or model-performance results.",
        }
    )


def figure_resolution_profiles(workspace, config, output_dir, catalog):
    records = []
    dataset_specs = [
        (
            "EyePACS-AIROGS-light v2",
            workspace / config["datasets"]["airogs_light"]["path"],
        ),
        (
            "RFMiD",
            workspace / config["datasets"]["rfmid"]["path"] / "1. Original Images",
        ),
    ]
    for dataset, root in dataset_specs:
        for path in sorted(root.rglob("*")):
            if path.is_file() and path.suffix.lower() in IMAGE_SUFFIXES:
                with Image.open(path) as image:
                    records.append(
                        {
                            "dataset": dataset,
                            "width": image.width,
                            "height": image.height,
                            "aspect_ratio": image.width / image.height,
                        }
                    )
    data = pd.DataFrame(records)
    data.to_csv(output_dir / "figure_data_07_image_resolutions.csv", index=False)
    figure, axes = plt.subplots(1, 2, figsize=(7.1, 3.25))
    for axis, dataset, color in [
        (axes[0], "EyePACS-AIROGS-light v2", COLORS["blue"]),
        (axes[1], "RFMiD", COLORS["orange"]),
    ]:
        subset = data[data["dataset"] == dataset]
        resolution_counts = (
            subset.assign(
                resolution=subset["width"].astype(str)
                + " × "
                + subset["height"].astype(str)
            )["resolution"]
            .value_counts()
            .sort_values(ascending=True)
        )
        axis.barh(
            resolution_counts.index,
            resolution_counts.values,
            color=color,
            edgecolor="white",
            linewidth=0.4,
        )
        axis.set_title(f"{dataset} (n={len(subset):,})")
        axis.set_xlabel("Number of images")
        axis.grid(axis="x", alpha=0.2, linewidth=0.5)
        axis.set_axisbelow(True)
    figure.suptitle("Native image resolutions before preprocessing", y=1.02)
    figure.tight_layout()
    save_figure(figure, output_dir, "figure_07_native_resolutions")
    catalog.append(
        {
            "figure": "Figure 7",
            "file": "figure_07_native_resolutions",
            "caption": "Native image width-by-height distributions for all local EyePACS-AIROGS-light v2 and RFMiD images, before resizing.",
            "data_status": "Observed from all local image files.",
        }
    )


def figure_aspect_ratios(workspace, config, output_dir, catalog):
    records = []
    dataset_specs = [
        (
            "EyePACS-AIROGS-light v2",
            workspace / config["datasets"]["airogs_light"]["path"],
        ),
        (
            "RFMiD",
            workspace / config["datasets"]["rfmid"]["path"] / "1. Original Images",
        ),
    ]
    for dataset, root in dataset_specs:
        for path in sorted(root.rglob("*")):
            if path.is_file() and path.suffix.lower() in IMAGE_SUFFIXES:
                with Image.open(path) as image:
                    records.append(
                        {
                            "dataset": dataset,
                            "aspect_ratio": image.width / image.height,
                        }
                    )
    data = pd.DataFrame(records)
    data.to_csv(output_dir / "figure_data_08_aspect_ratios.csv", index=False)
    figure, axis = plt.subplots(figsize=(6.2, 3.25))
    for dataset, color in [
        ("EyePACS-AIROGS-light v2", COLORS["blue"]),
        ("RFMiD", COLORS["orange"]),
    ]:
        values = data.loc[data["dataset"] == dataset, "aspect_ratio"]
        axis.hist(
            values,
            bins=np.linspace(0.6, 1.6, 41),
            density=True,
            alpha=0.62,
            color=color,
            edgecolor="white",
            linewidth=0.35,
            label=f"{dataset} (n={len(values):,})",
        )
    axis.set_xlim(0.6, 1.6)
    axis.set_xlabel("Image width / height")
    axis.set_ylabel("Density")
    axis.set_title("Native image aspect ratios before preprocessing")
    axis.legend(frameon=False)
    axis.grid(axis="y", alpha=0.2, linewidth=0.5)
    axis.set_axisbelow(True)
    figure.tight_layout()
    save_figure(figure, output_dir, "figure_08_native_aspect_ratios")
    catalog.append(
        {
            "figure": "Figure 8",
            "file": "figure_08_native_aspect_ratios",
            "caption": "Native image width-to-height ratio distributions for all local images, before the specified crop-and-resize preprocessing.",
            "data_status": "Observed from all local image files; supports preprocessing characterization, not model performance.",
        }
    )


def main():
    parser = argparse.ArgumentParser(
        description="Create eight paper-style descriptive figures from local datasets."
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "configs" / "exploration.json",
    )
    args = parser.parse_args()
    config_path = args.config.resolve()
    workspace = config_path.parent.parent
    config = json.loads(config_path.read_text(encoding="utf-8"))
    output_dir = workspace / "results" / "paper_figures"
    output_dir.mkdir(parents=True, exist_ok=True)
    configure_style()
    airogs, rfmid, eyeq = load_inputs(workspace, config)
    catalog = []

    figure_partition_sizes(airogs, rfmid, output_dir, catalog)
    figure_class_counts_and_shares(airogs, output_dir, catalog)
    figure_rfmid_distribution(rfmid, output_dir, catalog)
    figure_eyeq_distributions(eyeq, output_dir, catalog)
    figure_label_budgets(airogs, rfmid, output_dir, catalog)
    figure_resolution_profiles(workspace, config, output_dir, catalog)
    figure_aspect_ratios(workspace, config, output_dir, catalog)

    catalog_frame = pd.DataFrame(catalog)
    catalog_frame.to_csv(output_dir / "figure_catalog.csv", index=False)
    print(f"Generated {len(catalog_frame)} publication-style figures in {output_dir}")
    print("Every figure is exported as 300-dpi PNG and vector PDF.")
    print("No model-performance metrics are synthesized or plotted.")


if __name__ == "__main__":
    main()
