"""Rebuild the smoke task's first neural prediction directly from AI2 scores and the word-loss array."""

import gzip
import json
from pathlib import Path
import sys
import numpy as np
import torch

root, checkout, predictions = map(Path, sys.argv[1:])
sys.path.insert(0, str(checkout))
from src.analysis.utils import load_model

model, _ = load_model(str(checkout / "model/best_model.pt"), torch.device("cpu"))
steps = json.loads((root / "90M/manifest.json").read_text())["default_steps"]
records = json.load(gzip.open(root / "score_rows.json.gz", "rt"))
truth = {
    r["step"]: r["metrics"]["acc_raw"]
    for r in records
    if (r["params"], r["data"], r["seed"], r["task"])
    == ("90M", "C4", "default", "arc_easy")
    and r["step"] > 0
    and str(r["step"]) in steps
}
ordered = sorted(truth)
assert len(ordered) == 21
k = len(ordered) // 5 + 1
anchor = np.load(root / "90M-anchor.npy")
p = np.clip(np.exp(-np.clip(anchor, 0, 20)), 0, 1 - 1e-6)
ctx = torch.tensor([[truth[s] for s in ordered[:k]]], dtype=torch.float32)
with torch.inference_mode():
    q = (
        model.forward(
            encoder_input=torch.from_numpy(p[None]),
            context_losses=ctx,
            context_gaps=torch.ones(1, k, dtype=torch.long),
            context_mask=torch.ones(1, k),
        )
        .flatten()
        .tolist()
    )
saved = json.loads(predictions.read_text())["tasks"]["arc_easy"]["predictions"][0]
np.testing.assert_allclose(
    q, [saved[t] for t in ["q10", "q25", "median", "q75", "q90"]], rtol=0, atol=1e-7
)
print(
    json.dumps(
        {
            "task": "arc_easy",
            "step": ordered[k],
            "context_steps": ordered[:k],
            "truth": truth[ordered[k]],
            "median": q[2],
            "absolute_error_pp": 100 * abs(q[2] - truth[ordered[k]]),
            "all_quantiles": q,
        },
        indent=2,
    )
)
