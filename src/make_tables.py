"""Markdown tables for the preprint, generated only from results CSVs.

    python src/make_tables.py --results results --output paper/tables
"""

import argparse
from pathlib import Path

import pandas as pd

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


def write_tables(external, internal, output_dir):
    output_dir.mkdir(parents=True, exist_ok=True)
    note = "\n*Media ± DE sobre 5 semillas. Generado por src/make_tables.py; no editar a mano.*\n"
    tables = {
        "table_auc_external.md": metric_table(external, "test_auc"),
        "table_sensitivity_external.md": metric_table(external, "sensitivity_at_fixed_specificity"),
        "table_specificity_realized_external.md": metric_table(external, "test_specificity_realized"),
        "table_auc_internal.md": metric_table(internal, "test_auc"),
    }
    written = []
    for name, body in tables.items():
        path = output_dir / name
        path.write_text(body + note, encoding="utf-8")
        written.append(path)
    return written


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=Path("results"))
    parser.add_argument("--output", type=Path, default=Path("paper") / "tables")
    args = parser.parse_args()
    external = pd.read_csv(args.results / "model_performance.csv")
    internal = pd.read_csv(args.results / "internal_performance.csv")
    for path in write_tables(external, internal, args.output):
        print("wrote", path)


if __name__ == "__main__":
    main()
