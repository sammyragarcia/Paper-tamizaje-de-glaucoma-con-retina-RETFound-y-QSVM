"""Markdown tables for the preprint, generated only from results CSVs.

    python src/make_tables.py --results results --output paper/tables
"""

import argparse
from pathlib import Path

import pandas as pd

from plot_model_comparisons import paired_effects

FRACTION_LABELS = {0.01: "1%", 0.1: "10%", 1.0: "100%"}


def _method(row):
    if row["classifier"] == "LogisticRegression":
        return "LR (embedding completo)"
    return f"{row['classifier'].replace('_', '-')} (q={int(row['pca_components'])})"


def metric_table(frame, metric, digits=3):
    frame = frame.copy()
    frame["method"] = frame.apply(_method, axis=1)
    frame["fraction"] = frame["label_fraction"].round(4).map(FRACTION_LABELS)
    summary = frame.groupby(["method", "embedding_model", "fraction"])[metric].agg(["mean", "std"])
    cells = summary.apply(lambda r: f"{r['mean']:.{digits}f} ± {r['std']:.{digits}f}", axis=1)
    table = cells.unstack(["embedding_model", "fraction"])
    ordered = [(m, f) for m in ("RETFound", "DINOv2") for f in ("1%", "10%", "100%")
               if (m, f) in table.columns]
    table = table[ordered].fillna("—")
    header = "| Método | " + " | ".join(f"{m} {f}" for m, f in ordered) + " |"
    lines = [header, "|" + "---|" * (len(ordered) + 1)]
    for method, row in table.iterrows():
        lines.append(f"| {method} | " + " | ".join(row.tolist()) + " |")
    return "\n".join(lines) + "\n"


def paired_table(frame, digits=3):
    """Mean ± SD over seeds of the paired differences (same subset, seed and q)."""
    effects = paired_effects(frame)
    effects = effects[effects["metric"] == "test_auc"].copy()
    effects["fraction"] = effects["label_fraction"].round(4).map(FRACTION_LABELS)

    def name(row):
        if row["contrast"].startswith("RETFound"):
            method = _method({"classifier": row["classifier"], "pca_components": row["pca_components"]})
            return f"RETFound − DINOv2, {method}"
        return f"QSVM − SVM-RBF (q={int(row['pca_components'])}), {row['embedding_model']}"

    effects["row"] = effects.apply(name, axis=1)
    effects["cell"] = effects.apply(
        lambda r: f"{r['mean_difference']:+.{digits}f} ± {r['sd_difference']:.{digits}f}", axis=1
    )
    table = effects.pivot(index="row", columns="fraction", values="cell")
    columns = [f for f in ("1%", "10%", "100%") if f in table.columns]
    table = table[columns].fillna("—")
    lines = ["| Diferencia pareada de AUC | " + " | ".join(columns) + " |", "|" + "---|" * (len(columns) + 1)]
    for row, values in table.iterrows():
        lines.append(f"| {row} | " + " | ".join(values.tolist()) + " |")
    return "\n".join(lines) + "\n"


def full_label_lr_table(external, internal, digits=3):
    """LR with 100% labels (one subset, so every seed is identical): AUC, 95% CI and threshold metrics."""
    lines = [
        "| Test | Embedding | AUC [IC 95 %] | Sensibilidad | Especificidad obtenida | n (positivos) |",
        "|---|---|---|---|---|---|",
    ]
    for frame in (external, internal):
        rows = frame[(frame["classifier"] == "LogisticRegression") & (frame["label_fraction"] == 1.0)]
        for model in ("RETFound", "DINOv2"):
            r = rows[rows["embedding_model"] == model].sort_values("seed").iloc[0]
            lines.append(
                f"| {r['test_dataset']} | {model} | {r['test_auc']:.{digits}f} "
                f"[{r['auc_ci_low']:.{digits}f}, {r['auc_ci_high']:.{digits}f}] | "
                f"{r['sensitivity_at_fixed_specificity']:.{digits}f} | {r['test_specificity_realized']:.{digits}f} | "
                f"{int(r['n_test'])} ({int(r['n_test_positive'])}) |"
            )
    return "\n".join(lines) + "\n"


def write_tables(external, internal, output_dir, suffix=""):
    output_dir.mkdir(parents=True, exist_ok=True)
    note = "\n*Media ± DE sobre 5 semillas. Generado por src/make_tables.py; no editar a mano.*\n"
    tables = {
        "table_auc_external.md": metric_table(external, "test_auc"),
        "table_sensitivity_external.md": metric_table(external, "sensitivity_at_fixed_specificity"),
        "table_specificity_realized_external.md": metric_table(external, "test_specificity_realized"),
        "table_auc_internal.md": metric_table(internal, "test_auc"),
        "table_paired_auc_external.md": paired_table(external),
        "table_lr_full_labels.md": full_label_lr_table(external, internal),
    }
    written = []
    for name, body in tables.items():
        path = output_dir / name.replace(".md", f"{suffix}.md")
        text = note
        if name == "table_lr_full_labels.md":
            text = (
                "\n*LR con el 100 % de las etiquetas: un solo subconjunto, así que las 5 semillas coinciden. "
                "IC 95 % por bootstrap de imágenes. Generado por src/make_tables.py; no editar a mano.*\n"
            )
        path.write_text(body + text, encoding="utf-8")
        written.append(path)
    return written


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=Path("results"))
    parser.add_argument("--output", type=Path, default=Path("paper") / "tables")
    parser.add_argument("--suffix", default="", help="e.g. _no_exclusion for the sensitivity analysis CSVs")
    args = parser.parse_args()
    external = pd.read_csv(args.results / f"model_performance{args.suffix}.csv")
    internal = pd.read_csv(args.results / f"internal_performance{args.suffix}.csv")
    for path in write_tables(external, internal, args.output, args.suffix):
        print("wrote", path)


if __name__ == "__main__":
    main()
