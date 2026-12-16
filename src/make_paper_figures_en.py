"""English versions of the descriptive paper figures (Figs. 1-3).

Counts are read from the exported partition files, never typed by hand:
- AIROGS-light v2 and PAPILA (without suspects) image counts come from
  ``results/splits/partition_audit.json`` ("counts").
- The number of PAPILA patients comes from ``results/splits/splits.csv``.
- The label budget is computed: 1%, 10% and 100% of the training images per class.

The only constant is the number of PAPILA suspect images, which are removed
before the splits are exported (see ``PAPILA_SUSPECTS``).

Usage (from the repository root):
    python src/make_paper_figures_en.py --output-dir paper/latex/figures/en
"""

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

# PAPILA suspect images (diagnosis 2). They are excluded before the splits are
# exported, so no results file lists them. Value from the PAPILA data descriptor
# (Kovalyk et al., Sci. Data 2022; ref. [19] of the paper) and Table I of the paper.
PAPILA_SUSPECTS = 68

LABEL_FRACTIONS = [0.01, 0.10, 1.00]
COLORS = {
    "sky": "#56B4E9",
    "orange": "#D55E00",
    "gray": "#B3B3B3",
    "box_blue": "#56B4E9",
    "fill_blue": "#E8F4FB",
    "box_orange": "#D55E00",
    "fill_orange": "#F8E8DD",
}


def thousands(value):
    """Format integers with a thin space as thousands separator (4 000)."""
    return f"{int(value):,}".replace(",", " ")


def load_counts(splits_dir):
    audit = json.loads((splits_dir / "partition_audit.json").read_text(encoding="utf-8"))
    counts = audit["counts"]
    splits = pd.read_csv(splits_dir / "splits.csv")
    papila = splits[splits["dataset"] == "papila"]
    return {
        "airogs": {
            split: {label: counts[f"airogs_light_v2|{split}|{label}"] for label in (0, 1)}
            for split in ("train", "validation", "test")
        },
        "papila": {label: counts[f"papila|test|{label}"] for label in (0, 1)},
        "papila_patients": int(papila["patient_id"].nunique()),
    }


def style():
    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
            "mathtext.fontset": "stix",
            "font.size": 8,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
        }
    )


def save(figure, output_dir, name):
    figure.savefig(output_dir / f"{name}.pdf", bbox_inches="tight", pad_inches=0.02)
    figure.savefig(output_dir / f"{name}.png", dpi=300, bbox_inches="tight", pad_inches=0.02)
    plt.close(figure)


def label_bars(axis, bars, fontsize=7):
    axis.bar_label(bars, labels=[thousands(b.get_height()) for b in bars],
                   padding=2, fontsize=fontsize)


def figure_partitions(data, output_dir):
    airogs = data["airogs"]
    names = {"train": "Training", "validation": "Validation", "test": "Test"}
    splits = list(names)
    figure, axis = plt.subplots(figsize=(3.0, 2.05))
    width = 0.35
    x = range(len(splits))
    for offset, label, color, legend in [
        (-width / 2, 0, COLORS["sky"], "Non-referable (NRG)"),
        (width / 2, 1, COLORS["orange"], "Referable (RG)"),
    ]:
        bars = axis.bar([i + offset for i in x], [airogs[s][label] for s in splits],
                        width, color=color, edgecolor="white", linewidth=0.5,
                        label=legend)
        label_bars(axis, bars)
    axis.set_xticks(list(x), [names[s] for s in splits])
    axis.set_ylabel("Number of images")
    top = max(airogs["train"].values())
    axis.set_ylim(0, top * 1.18)
    axis.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: thousands(v)))
    axis.grid(axis="y", alpha=0.2, linewidth=0.5)
    axis.set_axisbelow(True)
    axis.legend(frameon=False, fontsize=7, loc="upper right")
    save(figure, output_dir, "fig2_partitions")


def figure_labels_papila(data, output_dir):
    train = data["airogs"]["train"]
    papila = data["papila"]
    figure, (left, right) = plt.subplots(1, 2, figsize=(7.1, 2.2),
                                         gridspec_kw={"width_ratios": [1.05, 1]})
    # (a) label budget per class, computed from the training counts.
    width = 0.35
    for offset, label, color, legend in [
        (-width / 2, 0, COLORS["sky"], "NRG"),
        (width / 2, 1, COLORS["orange"], "RG"),
    ]:
        values = [round(train[label] * f) for f in LABEL_FRACTIONS]
        bars = left.bar([i + offset for i in range(3)], values, width, color=color,
                        edgecolor="white", linewidth=0.5, label=legend)
        label_bars(left, bars)
    left.set_yscale("log")
    left.set_ylim(10, 10 ** 4)
    total = train[0] + train[1]
    left.set_xticks(
        range(3),
        [f"{f:.0%}\n({thousands(round(total * f))} images)" for f in LABEL_FRACTIONS],
    )
    left.set_ylabel("Images per class (log scale)")
    left.set_title("(a) Label budget in training", fontsize=8)
    left.grid(axis="y", alpha=0.2, linewidth=0.5)
    left.set_axisbelow(True)
    left.legend(frameon=False, fontsize=7, title="Label", title_fontsize=7,
                ncol=2, loc="upper left")

    # (b) PAPILA composition.
    values = [papila[0], papila[1], PAPILA_SUSPECTS]
    colors = [COLORS["sky"], COLORS["orange"], COLORS["gray"]]
    bars = right.bar(range(3), values, 0.8, color=colors, edgecolor="white",
                     linewidth=0.5)
    bars[2].set_hatch("///")
    bars[2].set_edgecolor("#777777")
    label_bars(right, bars)
    right.set_xticks(range(3), ["Healthy", "Glaucoma", "Suspect\n(excluded)"])
    right.set_ylabel("Images")
    right.set_ylim(0, max(values) * 1.18)
    used = papila[0] + papila[1]
    right.set_title(f"(b) PAPILA: {used + PAPILA_SUSPECTS} images; the test uses {used}",
                    fontsize=8)
    right.grid(axis="y", alpha=0.2, linewidth=0.5)
    right.set_axisbelow(True)
    figure.tight_layout(w_pad=2.5)
    save(figure, output_dir, "fig3_labels_papila")


def figure_protocol(data, output_dir):
    airogs = data["airogs"]
    n_split = {s: airogs[s][0] + airogs[s][1] for s in airogs}
    n_papila = data["papila"][0] + data["papila"][1]
    boxes = [
        ("1. Data", [
            "AIROGS-light v2:", "training, validation", "and internal test:",
            f"{n_split['train']} / {n_split['validation']} / {n_split['test']} images",
            "", "PAPILA: external test",
            f"{n_papila} images, {data['papila_patients']} patients",
        ]),
        ("2. Embeddings", [
            "Retina crop", "and 224×224", "", "RETFound (ViT-L)",
            "DINOv2 (ViT-L/14)", "", "single extraction,", "cached on disk",
        ]),
        ("3. Leakage control", [
            "Exact duplicates: MD5", "", "Near-duplicates:",
            "test–train cosine ≥ 0.95", "", "excluded from the test",
            "and listed in a CSV",
        ]),
        ("4. Classifiers", [
            "Labels: 1, 10 and 100%", "5 seeds (0 to 4)", "",
            "Logistic regression", "SVM-RBF (q = 4, 6, 8)", "QSVM (1% and 10%)",
        ]),
        ("5. Evaluation", [
            "Threshold fixed on", "AIROGS validation", "",
            "AUC and sensitivity", "at 95% specificity", "Primary: PAPILA",
            "Secondary: AIROGS",
        ]),
    ]
    figure = plt.figure(figsize=(6.9, 2.05))
    axis = figure.add_axes([0, 0, 1, 1])
    axis.set_xlim(0, 100)
    axis.set_ylim(0, 35)
    axis.axis("off")
    box_w, gap, x0, y0, box_h = 17.4, 2.65, 1.0, 1.0, 33.0
    for index, (title, lines) in enumerate(boxes):
        x = x0 + index * (box_w + gap)
        last = index == len(boxes) - 1
        edge = COLORS["box_orange"] if last else COLORS["box_blue"]
        fill = COLORS["fill_orange"] if last else COLORS["fill_blue"]
        axis.add_patch(FancyBboxPatch(
            (x, y0), box_w, box_h, boxstyle="round,pad=0,rounding_size=1.2",
            linewidth=1.2, edgecolor=edge, facecolor=fill))
        axis.text(x + box_w / 2, y0 + box_h - 3.6, title, ha="center", va="center",
                  fontsize=9.5, fontweight="bold")
        body = "\n".join(lines)
        axis.text(x + box_w / 2, y0 + box_h - 7.6, body, ha="center",
                  va="top", fontsize=7.6, linespacing=1.55)
        if not last:
            axis.add_patch(FancyArrowPatch(
                (x + box_w + 0.5, y0 + box_h / 2), (x + box_w + gap - 0.5, y0 + box_h / 2),
                arrowstyle="-|>", mutation_scale=8, color="#666666", linewidth=1.0))
    save(figure, output_dir, "fig1_protocol")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--splits-dir", type=Path, default=Path("results") / "splits")
    parser.add_argument("--output-dir", type=Path,
                        default=Path("paper") / "latex" / "figures" / "en")
    args = parser.parse_args()
    data = load_counts(args.splits_dir)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    style()
    figure_protocol(data, args.output_dir)
    figure_partitions(data, args.output_dir)
    figure_labels_papila(data, args.output_dir)
    print(f"English figures written to {args.output_dir}")


if __name__ == "__main__":
    main()
