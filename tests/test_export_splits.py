import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from export_splits import portable  # noqa: E402


class PortablePathTest(unittest.TestCase):
    def test_paths_start_at_dataset_folder(self):
        self.assertEqual(
            portable(r"data\airogs\eyepac-light-v2-512-jpg\train\RG\EyePACS-TRAIN-RG-1.jpg"),
            "eyepac-light-v2-512-jpg/train/RG/EyePACS-TRAIN-RG-1.jpg",
        )
        self.assertEqual(
            portable("/kaggle/input/papila/x/PapilaDB/FundusImages/RET004OD.jpg"),
            "FundusImages/RET004OD.jpg",
        )


if __name__ == "__main__":
    unittest.main()
