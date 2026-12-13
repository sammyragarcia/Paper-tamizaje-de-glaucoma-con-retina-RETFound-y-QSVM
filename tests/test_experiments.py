"""Smoke test of the experiment pipeline on synthetic embeddings (no real data)."""

import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import experiments as ex  # noqa: E402
from make_tables import write_tables  # noqa: E402
from plot_model_comparisons import paired_effects, validate_metrics  # noqa: E402


def synthetic(n_train=1000, n_val=80, n_test=60, dim=32, seed=0):
    rng = np.random.default_rng(seed)
    rows, groups = [], [("train", n_train, ""), ("val", n_val, ""),
                        ("internal_test", n_test, ex.INTERNAL_TEST),
                        ("external_test", n_test, ex.EXTERNAL_TEST)]
    for role, n, test_name in groups:
        for i in range(n):
            rows.append({"path": f"{role}/{i}.jpg", "role": role, "label": i % 2,
                         "test_name": test_name, "excluded": False})
    index = pd.DataFrame(rows)
    y = index["label"].to_numpy()
    embeddings = {}
    for name, signal in [("RETFound", 1.0), ("DINOv2", 0.5)]:
        x = rng.normal(size=(len(index), dim))
        x[:, 0] += signal * (2 * y - 1)
        embeddings[name] = x
    return index, embeddings


class ExperimentsTest(unittest.TestCase):
    def test_pipeline_output_passes_validator(self):
        index, embeddings = synthetic()
        external, internal = ex.run_experiments(index, embeddings, n_boot=10, log=lambda *_: None)
        validated = validate_metrics(external)
        self.assertEqual(len(internal), len(external))
        self.assertFalse(((validated["classifier"] == "QSVM") & (validated["label_fraction"] == 1.0)).any())
        self.assertTrue(external["test_auc"].between(0, 1).all())
        self.assertFalse(paired_effects(validated).empty)
        with tempfile.TemporaryDirectory() as tmp:
            written = write_tables(external, internal, Path(tmp))
            self.assertTrue(all(path.read_text(encoding="utf-8") for path in written))

    def test_near_duplicates_flag_copies(self):
        index, embeddings = synthetic()
        x = embeddings["RETFound"].copy()
        test_pos = np.flatnonzero(index["role"] == "external_test")[0]
        x[test_pos] = x[0]
        found = ex.find_near_duplicates(index, x)
        self.assertTrue(found.loc[found["path"] == index.loc[test_pos, "path"], "excluded"].item())
        self.assertLess(found["excluded"].sum(), 5)

    def test_app_model_thresholds_are_ordered(self):
        index, embeddings = synthetic()
        _, thresholds = ex.fit_app_model(index, embeddings["RETFound"])
        self.assertLessEqual(thresholds["revisar_min_prob"], thresholds["derivar_min_prob"])


if __name__ == "__main__":
    unittest.main()
