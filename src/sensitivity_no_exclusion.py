"""Sensitivity analysis: the same experiments without the near-duplicate exclusion.

The protocol excludes test images whose centered RETFound cosine similarity to any
training image is >= 0.95. On PAPILA (a non-EyePACS external test) that rule removes
about half of the images, which suggests it flags similarity of the representation and
not copies of the same eye. This script reruns the identical protocol (same subsets,
grids, seeds and validation thresholds) on the complete test sets so both readings can
be reported. The primary analysis stays the one written by pipeline.py.

    python src/sensitivity_no_exclusion.py --work data/work
"""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

import experiments as ex


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--work", default="/kaggle/working")
    parser.add_argument("--n-boot", type=int, default=1000)
    args = parser.parse_args()
    work = Path(args.work)
    index = pd.read_csv(work / "index.csv", keep_default_na=False)
    embeddings = {name: np.load(work / "embeddings" / f"{name}.npy") for name in ("RETFound", "DINOv2")}
    index["excluded"] = False
    external, internal = ex.run_experiments(index, embeddings, n_boot=args.n_boot)
    out = work / "results"
    out.mkdir(parents=True, exist_ok=True)
    external.to_csv(out / "model_performance_no_exclusion.csv", index=False)
    internal.to_csv(out / "internal_performance_no_exclusion.csv", index=False)
    print("Done:", out / "model_performance_no_exclusion.csv")


if __name__ == "__main__":
    main()
