import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from build_splits import audit_duplicates


class AuditDuplicatesTests(unittest.TestCase):
    def test_reports_duplicate_group_crossing_splits(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            workspace = Path(temporary_directory)
            (workspace / "train").mkdir()
            (workspace / "test").mkdir()
            (workspace / "train" / "first.jpg").write_bytes(b"same-image")
            (workspace / "test" / "copy.jpg").write_bytes(b"same-image")
            frame = pd.DataFrame(
                [
                    {"path": "train/first.jpg", "dataset": "sample", "split": "train"},
                    {"path": "test/copy.jpg", "dataset": "sample", "split": "test"},
                ]
            )

            duplicates, image_count = audit_duplicates(
                workspace, frame, "sample", workers=1
            )

            self.assertEqual(image_count, 2)
            self.assertEqual(len(duplicates), 1)
            self.assertTrue(duplicates[0]["cross_split"])
            self.assertEqual(duplicates[0]["splits"], "test|train")

    def test_does_not_report_distinct_images_as_duplicates(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            workspace = Path(temporary_directory)
            (workspace / "train").mkdir()
            (workspace / "train" / "first.jpg").write_bytes(b"first")
            (workspace / "train" / "second.jpg").write_bytes(b"second")
            frame = pd.DataFrame(
                [
                    {"path": "train/first.jpg", "dataset": "sample", "split": "train"},
                    {"path": "train/second.jpg", "dataset": "sample", "split": "train"},
                ]
            )

            duplicates, _ = audit_duplicates(workspace, frame, "sample", workers=1)

            self.assertEqual(duplicates, [])


if __name__ == "__main__":
    unittest.main()
