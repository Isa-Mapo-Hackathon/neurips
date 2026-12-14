"""Independently construct the first ARC-Easy query from the archived AI2 observations."""

import gzip
import json
import sys
from pathlib import Path

import numpy as np
import torch


def check(source, repo, size):
    sys.path.insert(0, str(repo))
    from src.analysis.utils import load_model

    model, _ = load_model(str(repo / "model/best_model.pt"), torch.device("cpu"))
    manifest = json.loads((source / size / "manifest.json").read_text())
    steps = {int(s) for s in manifest["default_steps"]}
    with gzip.open(source.parent / "score_rows.json.gz", "rt") as f:
        truth = {
            r["step"]: r["metrics"]["acc_raw"]
            for r in json.load(f)
            if (r["params"], r["data"], r["seed"], r["task"])
            == (size, "C4", "default", "arc_easy")
            and r["step"] in steps
            and r["step"] > 0
        }
    ordered = sorted(truth)
    k = len(ordered) // 5 + 1
    assert ordered[k - 1] == manifest["anchor"]
    raw = np.load(source / "anchor.npy")
    x = np.clip(np.exp(-np.clip(raw, 0, 20)), 0, 1 - 1e-6)
    ctx = torch.tensor([[truth[s] for s in ordered[:k]]], dtype=torch.float32)
    with torch.inference_mode():
        q = (
            model.forward(
                encoder_input=torch.from_numpy(x[None]),
                context_losses=ctx,
                context_gaps=torch.ones(1, k, dtype=torch.long),
                context_mask=torch.ones(1, k),
            )
            .flatten()
            .tolist()
        )
    task = json.loads((source / "smoke/predictions.json").read_text())["tasks"][
        "arc_easy"
    ]
    p = task["predictions"][0]
    np.testing.assert_allclose(
        q, [p[t] for t in ("q10", "q25", "median", "q75", "q90")], rtol=0, atol=1e-7
    )
    return {
        "task": "arc_easy",
        "step": ordered[k],
        "context": ordered[:k],
        "quantiles": q,
        "truth": truth[ordered[k]],
        "absolute_error_pp": 100 * abs(q[2] - truth[ordered[k]]),
    }


if __name__ == "__main__":
    source = Path(sys.argv[1])
    print(json.dumps(check(source, Path(sys.argv[2]), source.name), indent=2))
