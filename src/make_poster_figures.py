"""Poster figure (Paper Symposium '26, A0), generated only from the results CSVs.

(a) AUC on PAPILA of logistic regression with RETFound and DINOv2 embeddings by label
    fraction (mean ± SD over 5 seeds), from results/model_performance.csv.
(b) Paired AUC difference QSVM − SVM-RBF (mean ± SD over 5 seeds) for each embedding,
    fraction and q, from results/model_figures/paired_model_effects.csv.

    python src/make_poster_figures.py --output poster/assets
"""

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import matplotlib.patheffects as pe  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

PURPLE, ORANGE, INK, GREY = "#3A00F3", "#FAA419", "#141414", "#8A8A8A"
COMMA = FuncFormatter(lambda v, _: f"{v:.2f}".replace(".", ","))
COMMA1 = FuncFormatter(lambda v, _: f"{v:+.2f}".replace(".", ",").replace("-", "\u2212") if v else "0")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=Path("results"))
    parser.add_argument("--output", type=Path, default=Path("poster") / "assets")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)

    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Segoe UI", "Arial", "DejaVu Sans"],
        "font.size": 18.5, "axes.titlesize": 20, "axes.titleweight": "bold",
        "axes.spines.top": False, "axes.spines.right": False, "svg.fonttype": "none",
    })
    perf = pd.read_csv(args.results / "model_performance.csv")
    effects = pd.read_csv(args.results / "model_figures" / "paired_model_effects.csv")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.5), gridspec_kw={"width_ratios": [1, 1.25]})

    lr = perf[perf["classifier"] == "LogisticRegression"]
    fractions = [0.01, 0.10, 1.00]
    for model, color, offset in (("RETFound", PURPLE, -0.06), ("DINOv2", ORANGE, 0.06)):
        stats = lr[lr["embedding_model"] == model].groupby("label_fraction")["test_auc"].agg(["mean", "std"])
        stats = stats.reindex(fractions)
        x = np.arange(3) + offset
        ax1.errorbar(x, stats["mean"], yerr=stats["std"], color=color, marker="o", markersize=11,
                     linewidth=3.2, capsize=6, capthick=2.4, label=model)
        # Label offsets (points) chosen so no label touches a line or an error bar.
        offsets = {"RETFound": [(-18, 0, "right"), (-18, 8, "right"), (0, -30, "center")],
                   "DINOv2": [(18, -4, "left"), (16, -26, "left"), (0, 26, "center")]}[model]
        for xi, m, (dx, dy, ha) in zip(x, stats["mean"], offsets):
            ax1.annotate(f"{m:.3f}".replace(".", ","), (xi, m), textcoords="offset points",
                         xytext=(dx, dy), ha=ha, va="center", fontsize=16, color=color, fontweight="bold",
                         path_effects=[pe.withStroke(linewidth=5, foreground="white")])
    ax1.set_xticks(range(3), ["1 %\n(80 fotos)", "10 %\n(800)", "100 %\n(8000)"])
    ax1.set_xlim(-0.75, 2.45)
    ax1.set_ylim(0.72, 0.96)
    ax1.yaxis.set_major_formatter(COMMA)
    ax1.set_ylabel("AUC en PAPILA")
    ax1.set_xlabel("Etiquetas de entrenamiento")
    ax1.set_title("(a) Regresión logística: RETFound vs. DINOv2", loc="left")
    ax1.grid(axis="y", alpha=0.25)
    ax1.legend(frameon=False, loc="lower right")

    qs = effects[(effects["contrast"] == "QSVM minus SVM_RBF") & (effects["metric"] == "test_auc")
                 & (effects["test_dataset"] == "PAPILA")].copy()
    qs = qs.sort_values(["embedding_model", "label_fraction", "pca_components"], ascending=[False, True, True])
    labels = [f"q={int(q)}" for q in qs["pca_components"]]
    colors = [PURPLE if m == "RETFound" else ORANGE for m in qs["embedding_model"]]
    x = np.arange(len(qs)) + np.where(qs["embedding_model"].to_numpy() == "RETFound", 0, 0.6)
    ax2.bar(x, qs["mean_difference"], yerr=qs["sd_difference"], color=colors, width=0.75,
            capsize=4, error_kw={"elinewidth": 1.6, "ecolor": INK})
    ax2.axhline(0, color=INK, linewidth=1.6)
    ax2.set_xticks(x, labels, fontsize=15)
    for start in range(0, len(x), 3):
        frac = "1 %" if qs["label_fraction"].iloc[start] == 0.01 else "10 %"
        ax2.text(x[start:start + 3].mean(), -0.17, frac, transform=ax2.get_xaxis_transform(),
                 ha="center", va="top", fontsize=17, fontweight="bold")
    ax2.yaxis.set_major_formatter(COMMA1)
    ax2.set_ylabel("Diferencia de AUC")
    ax2.set_title("(b) QSVM − SVM-RBF (≥ 0: gana el QSVM)", loc="left")
    ax2.grid(axis="y", alpha=0.25)
    ax2.text(x[:6].mean(), 0.2, "RETFound", color=PURPLE, ha="center", fontweight="bold", fontsize=17)
    ax2.text(x[6:].mean(), 0.2, "DINOv2", color=ORANGE, ha="center", fontweight="bold", fontsize=17)
    ax2.set_ylim(-0.32, 0.25)

    fig.tight_layout(w_pad=3)
    for ext in ("svg", "png"):
        fig.savefig(args.output / f"fig_resultados.{ext}", dpi=300, bbox_inches="tight", transparent=True)
    plt.close(fig)
    print("wrote", args.output / "fig_resultados.svg")


if __name__ == "__main__":
    main()
