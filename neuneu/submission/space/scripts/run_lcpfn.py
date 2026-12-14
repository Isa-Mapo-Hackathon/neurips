"""Replay paper Appendix A.1 on the exact NeuNeu target rows on CPU."""

import argparse
import csv
import hashlib
import json
import time
from pathlib import Path

import numpy as np
import torch
from lcpfn import LCPFN


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("weights", type=Path)
    ap.add_argument("neuneu_predictions", type=Path)
    ap.add_argument("output", type=Path)
    args = ap.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    with args.weights.open("rb") as f:
        sha = hashlib.sha256()
        for chunk in iter(lambda: f.read(1048576), b""):
            sha.update(chunk)
    if (
        sha.hexdigest()
        != "195df6bafff54addf3535ceb15944d1f6d48924221911f7b48517dab2e0e7b84"
    ):
        raise ValueError(
            "LC-PFN default twelve-layer release weight fingerprint mismatch"
        )
    model = LCPFN(str(args.weights.resolve())).eval()
    records = json.loads(args.neuneu_predictions.read_text())["tasks"]
    start = time.monotonic()
    qs = [0.10, 0.25, 0.50, 0.75, 0.90]
    with (args.output / "predictions.csv").open("x") as f:
        writer = csv.writer(f)
        writer.writerow(["task", "step", "truth", "q10", "q25", "median", "q75", "q90"])
        for task, r in sorted(records.items()):
            steps = np.array(r["steps"])
            x = torch.tensor(steps / steps.max(), dtype=torch.float32).unsqueeze(-1)
            k = r["context_end_idx"] + 1
            y = torch.tensor(r["accuracies"][:k], dtype=torch.float32).unsqueeze(-1)
            pred = model.predict_quantiles(x[:k], y, x[k:], qs).numpy()
            assert pred.shape == (len(steps) - k, 5) and np.isfinite(pred).all(), task
            for step, truth, row in zip(steps[k:], r["accuracies"][k:], pred):
                writer.writerow([task, step, truth, *map(float, row)])
    print(f"{len(records)} tasks, inference loop {time.monotonic() - start:.3f} s")


if __name__ == "__main__":
    main()
