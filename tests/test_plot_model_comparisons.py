import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from plot_model_comparisons import (
    paired_effects,
    plot_metric,
    summarize_metrics,
    validate_metrics,
)


def sample_metrics(test_dataset="PAPILA"):
    rows = []
    for fraction in [0.01, 0.10, 1.00]:
        for seed in range(5):
            for embedding in ["RETFound", "DINOv2"]:
                rows.append(
                    {
                        "task": "glaucoma",
                        "test_dataset": test_dataset,
                        "embedding_model": embedding,
                        "classifier": "LogisticRegression",
                        "label_fraction": fraction,
                        "seed": seed,
                        "train_subset_hash": f"train-{fraction}-{seed}",
                        "pca_components": 0,
                        "n_train": 80,
                        "test_auc": 0.70 + seed * 0.01 + (embedding == "RETFound") * 0.02,
                        "sensitivity_at_fixed_specificity": 0.60
                        + seed * 0.01
                        + (embedding == "RETFound") * 0.02,
                        "specificity_target": 0.95,
                        "selected_threshold": 0.5,
                        "threshold_source": "validation",
                    }
                )
                for dimension in range(4, 9):
                    for classifier in (
                        ["SVM_RBF", "QSVM"] if fraction < 1 else ["SVM_RBF"]
                    ):
                        rows.append(
                            {
                                "task": "glaucoma",
                                "test_dataset": test_dataset,
                                "embedding_model": embedding,
                                "classifier": classifier,
                                "label_fraction": fraction,
                                "seed": seed,
                                "train_subset_hash": f"train-{fraction}-{seed}",
                                "pca_components": dimension,
                                "n_train": 80,
                                "test_auc": 0.68
                                + seed * 0.01
                                + (embedding == "RETFound") * 0.02
                                + (classifier == "QSVM") * 0.01,
                                "sensitivity_at_fixed_specificity": 0.58
                                + seed * 0.01
                                + (embedding == "RETFound") * 0.02
                                + (classifier == "QSVM") * 0.01,
                                "specificity_target": 0.95,
                                "selected_threshold": 0.5,
                                "threshold_source": "validation",
                            }
                        )
    return pd.DataFrame(rows)


class ModelComparisonTests(unittest.TestCase):
    def test_valid_external_results_produce_seed_summaries_and_paired_effects(self):
        frame = validate_metrics(sample_metrics())
        summary = summarize_metrics(frame)
        effects = paired_effects(frame)

        self.assertTrue(summary["n_seeds"].eq(5).all())
        self.assertEqual(
            set(effects["contrast"]),
            {"RETFound minus DINOv2", "QSVM minus SVM_RBF"},
        )
        self.assertTrue(effects["n_seeds"].eq(5).all())

    def test_refuses_eye_pacs_as_primary_external_test(self):
        with self.assertRaisesRegex(ValueError, "external non-EyePACS"):
            validate_metrics(sample_metrics("EyePACS-AIROGS-light v2"))

    def test_refuses_threshold_selected_using_test(self):
        frame = sample_metrics()
        frame.loc[0, "threshold_source"] = "test"

        with self.assertRaisesRegex(ValueError, "must come from validation"):
            validate_metrics(frame)

    def test_refuses_unmatched_training_subsets(self):
        frame = sample_metrics()
        frame.loc[
            (frame["embedding_model"] == "DINOv2")
            & (frame["classifier"] == "QSVM")
            & (frame["seed"] == 0),
            "train_subset_hash",
        ] = "different-subset"

        with self.assertRaisesRegex(ValueError, "identical training samples"):
            validate_metrics(frame)

    def test_creates_plot_files_only_from_supplied_results(self):
        summary = summarize_metrics(validate_metrics(sample_metrics()))
        with tempfile.TemporaryDirectory() as temporary_directory:
            output_dir = Path(temporary_directory)
            filename = plot_metric(
                summary, "glaucoma", "PAPILA", "auc", output_dir
            )

            self.assertTrue((output_dir / f"{filename}.png").is_file())
            self.assertTrue((output_dir / f"{filename}.pdf").is_file())


if __name__ == "__main__":
    unittest.main()
