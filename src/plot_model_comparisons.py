"""Plot real, seed-level benchmark results for the preprint research question."""

import argparse
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


REQUIRED_COLUMNS = {
    "task",
    "test_dataset",
    "embedding_model",
    "classifier",
    "label_fraction",
    "seed",
    "train_subset_hash",
    "pca_components",
    "n_train",
    "test_auc",
    "sensitivity_at_fixed_specificity",
    "specificity_target",
    "selected_threshold",
    "threshold_source",
}
EMBEDDING_MODELS = {"RETFound", "DINOv2"}
CLASSIFIERS = {"LogisticRegression", "SVM_RBF", "QSVM"}
LABEL_FRACTIONS = {0.01, 0.10, 1.00}
QSVM_FRACTIONS = {0.01, 0.10}
COLORS = {"RETFound": "#0072B2", "DINOv2": "#D55E00"}
TITLES = {"LogisticRegression": "Regresión logística", "SVM_RBF": "SVM-RBF", "QSVM": "QSVM"}
# Figure text per language; "es" is the default used by the Spanish paper.
LABELS = {
    "es": {
        "titles": TITLES,
        "auc": "AUC en el test",
        "sensitivity": "Sensibilidad a especificidad fija",
        "xlabel": "Fracción de etiquetas",
        "external": "test externo",
        "target": "especificidad objetivo",
    },
    "en": {
        "titles": {
            "LogisticRegression": "Logistic regression",
            "SVM_RBF": "SVM-RBF",
            "QSVM": "QSVM",
        },
        "auc": "Test AUC",
        "sensitivity": "Sensitivity at fixed specificity",
        "xlabel": "Label fraction",
        "external": "external test",
        "target": "target specificity",
    },
}
PCA_LINE_STYLES = {
    0: "-",
    4: "-",
    5: "--",
    6: "-.",
    7: ":",
    8: ":",
}
GROUP_COLUMNS = [
    "task",
    "test_dataset",
    "embedding_model",
    "classifier",
    "label_fraction",
    "pca_components",
]


def load_metrics(path):
    if not path.is_file():
        raise FileNotFoundError(
            f"Model metrics are not available: {path}. "
            "Run the benchmark first; this script never fabricates scores."
        )
    return pd.read_csv(path)


def validate_metrics(frame):
    missing = REQUIRED_COLUMNS.difference(frame.columns)
    if missing:
        raise ValueError(f"Metrics CSV is missing columns: {sorted(missing)}")
    if frame.empty:
        raise ValueError("Metrics CSV contains no model results.")

    frame = frame.copy()
    numeric_columns = [
        "label_fraction",
        "seed",
        "pca_components",
        "n_train",
        "test_auc",
        "sensitivity_at_fixed_specificity",
        "specificity_target",
        "selected_threshold",
    ]
    for column in numeric_columns:
        frame[column] = pd.to_numeric(frame[column], errors="raise")

    if not set(frame["embedding_model"]).issubset(EMBEDDING_MODELS):
        raise ValueError(f"embedding_model must use {sorted(EMBEDDING_MODELS)}")
    if set(frame["embedding_model"]) != EMBEDDING_MODELS:
        raise ValueError("Both RETFound and DINOv2 results are required.")
    if not set(frame["classifier"]).issubset(CLASSIFIERS):
        raise ValueError(f"classifier must use {sorted(CLASSIFIERS)}")
    if set(frame["classifier"]) != CLASSIFIERS:
        raise ValueError(
            "LogisticRegression, SVM_RBF, and QSVM results are all required."
        )

    fractions = set(frame["label_fraction"].round(4))
    if fractions != LABEL_FRACTIONS:
        raise ValueError("Results must include label fractions 0.01, 0.10, and 1.00.")
    for column in [
        "test_auc",
        "sensitivity_at_fixed_specificity",
        "specificity_target",
    ]:
        if not frame[column].between(0, 1).all():
            raise ValueError(f"{column} values must be between 0 and 1.")
    # Thresholds are in each classifier's score units (e.g. SVM margins), not [0, 1].
    if not np.isfinite(frame["selected_threshold"]).all():
        raise ValueError("selected_threshold values must be finite.")
    if (frame["n_train"] <= 0).any():
        raise ValueError("n_train must be positive for every result.")
    if frame["train_subset_hash"].isna().any() or frame[
        "train_subset_hash"
    ].astype(str).str.strip().eq("").any():
        raise ValueError("Every row needs a hash identifying its training subset.")
    if (frame["specificity_target"] <= 0).any() or (
        frame["specificity_target"] >= 1
    ).any():
        raise ValueError("specificity_target must be strictly between 0 and 1.")
    if not frame["threshold_source"].astype(str).str.lower().eq("validation").all():
        raise ValueError(
            "Every selected threshold must come from validation, never from test."
        )

    internal_test_names = frame["test_dataset"].astype(str).str.contains(
        r"eye\s*pacs|airogs", case=False, regex=True
    )
    if internal_test_names.any():
        names = sorted(frame.loc[internal_test_names, "test_dataset"].unique())
        raise ValueError(
            "The primary comparison requires an external non-EyePACS test set; "
            f"these test datasets are not eligible: {names}"
        )

    logistic = frame["classifier"] == "LogisticRegression"
    if (frame.loc[logistic, "pca_components"] != 0).any():
        raise ValueError("LogisticRegression rows must use pca_components=0.")
    kernel = ~logistic
    if not frame.loc[kernel, "pca_components"].between(4, 8).all():
        raise ValueError("SVM_RBF and QSVM must use 4-8 PCA components.")
    qsvm = frame["classifier"] == "QSVM"
    if (frame.loc[qsvm, "n_train"] > 1000).any():
        raise ValueError("QSVM training subsets must contain at most 1000 images.")
    if set(frame.loc[qsvm, "label_fraction"].round(4)) != QSVM_FRACTIONS:
        raise ValueError("QSVM results are required at label fractions 0.01 and 0.10 only.")

    duplicate_keys = GROUP_COLUMNS + ["seed"]
    if frame.duplicated(duplicate_keys).any():
        raise ValueError("Metrics contain duplicate rows for a method/seed.")
    seed_counts = frame.groupby(GROUP_COLUMNS)["seed"].nunique()
    if not seed_counts.eq(5).all():
        raise ValueError("Each method/fraction/PCA group must contain exactly 5 seeds.")

    model_coverage = (
        frame.groupby(
            ["task", "test_dataset", "classifier", "label_fraction", "pca_components"]
        )["embedding_model"]
        .nunique()
    )
    if not model_coverage.eq(2).all():
        raise ValueError("Each classifier setting needs both embedding models.")

    encoder_pairs = frame.pivot(
        index=[
            "task",
            "test_dataset",
            "classifier",
            "label_fraction",
            "pca_components",
            "seed",
        ],
        columns="embedding_model",
        values=["n_train", "train_subset_hash"],
    )
    if encoder_pairs.isna().any().any():
        raise ValueError("RETFound and DINOv2 must use the same paired train subsets.")
    if not encoder_pairs["n_train"]["RETFound"].eq(
        encoder_pairs["n_train"]["DINOv2"]
    ).all() or not encoder_pairs["train_subset_hash"]["RETFound"].eq(
        encoder_pairs["train_subset_hash"]["DINOv2"]
    ).all():
        raise ValueError(
            "RETFound and DINOv2 must use identical training samples per seed."
        )

    kernel_rows = frame["classifier"].isin(["SVM_RBF", "QSVM"]) & frame[
        "label_fraction"
    ].round(4).isin(QSVM_FRACTIONS)
    paired = frame[kernel_rows].pivot(
        index=[
            "task",
            "test_dataset",
            "embedding_model",
            "label_fraction",
            "pca_components",
            "seed",
        ],
        columns="classifier",
        values=["n_train", "train_subset_hash"],
    )
    if paired.isna().any().any():
        raise ValueError("SVM_RBF and QSVM must share each seed's PCA/train subset.")
    if not paired["n_train"]["SVM_RBF"].eq(paired["n_train"]["QSVM"]).all() or not (
        paired["train_subset_hash"]["SVM_RBF"].eq(
            paired["train_subset_hash"]["QSVM"]
        )
    ).all():
        raise ValueError("SVM_RBF and QSVM must use identical training samples.")
    return frame


def summarize_metrics(frame):
    metrics = [
        "test_auc",
        "sensitivity_at_fixed_specificity",
        "specificity_target",
    ]
    summary = (
        frame.groupby(GROUP_COLUMNS, as_index=False)
        .agg(
            n_seeds=("seed", "nunique"),
            test_auc_mean=("test_auc", "mean"),
            test_auc_sd=("test_auc", "std"),
            sensitivity_mean=("sensitivity_at_fixed_specificity", "mean"),
            sensitivity_sd=("sensitivity_at_fixed_specificity", "std"),
            specificity_target=("specificity_target", "first"),
        )
        .sort_values(GROUP_COLUMNS)
    )
    if not summary["n_seeds"].eq(5).all():
        raise ValueError("Summary found a method with fewer than five seeds.")
    return summary


def safe_name(value):
    return re.sub(r"[^a-z0-9]+", "_", str(value).lower()).strip("_")


def plot_metric(summary, task, test_dataset, metric, output_dir, lang="es"):
    text = LABELS[lang]
    classifiers = ["LogisticRegression", "SVM_RBF", "QSVM"]
    fractions = [0.01, 0.10, 1.00]
    metric_info = {
        "auc": ("test_auc_mean", "test_auc_sd", text["auc"]),
        "sensitivity": (
            "sensitivity_mean",
            "sensitivity_sd",
            text["sensitivity"],
        ),
    }
    mean_column, sd_column, y_label = metric_info[metric]
    subset = summary[
        (summary["task"] == task) & (summary["test_dataset"] == test_dataset)
    ]
    target_specificity = subset["specificity_target"].unique()
    if len(target_specificity) != 1:
        raise ValueError("Use one fixed specificity target per task/test dataset.")
    figure, axes = plt.subplots(1, 3, figsize=(9.0, 3.2), sharey=True)

    for axis, classifier in zip(axes, classifiers):
        method_rows = subset[subset["classifier"] == classifier]
        for embedding_model in ["RETFound", "DINOv2"]:
            embedding_rows = method_rows[
                method_rows["embedding_model"] == embedding_model
            ]
            dimensions = sorted(embedding_rows["pca_components"].unique())
            for dimension in dimensions:
                curve = (
                    embedding_rows[
                        embedding_rows["pca_components"] == dimension
                    ]
                    .set_index("label_fraction")
                    .reindex(fractions)
                )
                label = embedding_model
                if dimension:
                    label += f", PCA-{dimension}"
                axis.errorbar(
                    np.arange(3),
                    curve[mean_column],
                    yerr=curve[sd_column].fillna(0),
                    color=COLORS[embedding_model],
                    linestyle=PCA_LINE_STYLES.get(int(dimension), "-"),
                    marker="o",
                    markersize=3.5,
                    linewidth=1.1,
                    capsize=2,
                    label=label,
                )
        axis.set_title(text["titles"].get(classifier, classifier))
        axis.set_xticks(np.arange(3), ["1%", "10%", "100%"])
        axis.set_xlabel(text["xlabel"])
        axis.grid(axis="y", alpha=0.2, linewidth=0.5)
        axis.set_axisbelow(True)
    axes[0].legend(frameon=False, fontsize=6.5)
    handles, labels = axes[1].get_legend_handles_labels()
    figure.legend(handles, labels, loc="lower center", ncol=6, frameon=False,
                  fontsize=6.5, bbox_to_anchor=(0.5, -0.08))
    axes[0].set_ylabel(y_label)
    if metric == "sensitivity":
        figure.suptitle(
            f"{task.title()} — {text['external']}: {test_dataset} "
            f"({text['target']} {target_specificity[0]:.0%})",
            y=1.04,
        )
    else:
        figure.suptitle(
            f"{task.title()} — {text['external']}: {test_dataset}", y=1.04
        )
    figure.tight_layout()
    filename = f"model_{metric}_{safe_name(task)}_{safe_name(test_dataset)}"
    figure.savefig(output_dir / f"{filename}.png", dpi=300, bbox_inches="tight")
    figure.savefig(output_dir / f"{filename}.pdf", bbox_inches="tight")
    plt.close(figure)
    return filename


def paired_effects(frame):
    metrics = ["test_auc", "sensitivity_at_fixed_specificity"]
    rows = []

    encoder_rows = frame.pivot(
        index=[
            "task",
            "test_dataset",
            "classifier",
            "label_fraction",
            "pca_components",
            "seed",
        ],
        columns="embedding_model",
        values=metrics,
    )
    for metric in metrics:
        for index, values in encoder_rows[metric].dropna().iterrows():
            rows.append(
                {
                    "contrast": "RETFound minus DINOv2",
                    "metric": metric,
                    "task": index[0],
                    "test_dataset": index[1],
                    "embedding_model": "RETFound vs DINOv2",
                    "classifier": index[2],
                    "label_fraction": index[3],
                    "pca_components": index[4],
                    "seed": index[5],
                    "difference": values["RETFound"] - values["DINOv2"],
                }
            )

    classifier_rows = frame[frame["classifier"].isin(["SVM_RBF", "QSVM"])].pivot(
        index=[
            "task",
            "test_dataset",
            "embedding_model",
            "label_fraction",
            "pca_components",
            "seed",
        ],
        columns="classifier",
        values=metrics,
    )
    for metric in metrics:
        for index, values in classifier_rows[metric].dropna().iterrows():
            rows.append(
                {
                    "contrast": "QSVM minus SVM_RBF",
                    "metric": metric,
                    "task": index[0],
                    "test_dataset": index[1],
                    "embedding_model": index[2],
                    "classifier": "QSVM vs SVM_RBF",
                    "label_fraction": index[3],
                    "pca_components": index[4],
                    "seed": index[5],
                    "difference": values["QSVM"] - values["SVM_RBF"],
                }
            )

    differences = pd.DataFrame(rows)
    group_columns = [
        "contrast",
        "metric",
        "task",
        "test_dataset",
        "embedding_model",
        "classifier",
        "label_fraction",
        "pca_components",
    ]
    summary = (
        differences.groupby(group_columns, as_index=False)
        .agg(
            n_seeds=("seed", "nunique"),
            mean_difference=("difference", "mean"),
            sd_difference=("difference", "std"),
        )
        .sort_values(group_columns)
    )
    if not summary["n_seeds"].eq(5).all():
        raise ValueError("Paired comparisons must include all 5 matched seeds.")
    return summary


def main():
    parser = argparse.ArgumentParser(
        description="Plot real model comparisons; require an external test set."
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("results") / "model_performance.csv",
        help="Seed-level metrics CSV; must follow the README schema.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("results") / "paper_figures",
    )
    parser.add_argument(
        "--lang",
        choices=sorted(LABELS),
        default="es",
        help="Language of the figure text (default: es).",
    )
    args = parser.parse_args()
    frame = validate_metrics(load_metrics(args.input))
    summary = summarize_metrics(frame)
    effects = paired_effects(frame)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    summary.to_csv(args.output_dir / "model_performance_summary.csv", index=False)
    effects.to_csv(args.output_dir / "paired_model_effects.csv", index=False)

    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.size": 8,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
        }
    )
    for task, test_dataset in summary[["task", "test_dataset"]].drop_duplicates().itertuples(
        index=False, name=None
    ):
        for metric in ["auc", "sensitivity"]:
            plot_metric(
                summary, task, test_dataset, metric, args.output_dir, lang=args.lang
            )
    print(f"Model comparison plots written to {args.output_dir}")
    print("Means/SDs and paired RETFound–DINOv2, QSVM–SVM effects are saved.")


if __name__ == "__main__":
    main()
