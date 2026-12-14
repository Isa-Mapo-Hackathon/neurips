"""Check a fresh author run against raw C4 arrays and replay one CPU prediction."""
import argparse
import csv
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import torch

MODEL = "DataDecide-c4-300M"

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    root = args.checkout.resolve()
    out = args.output.resolve()
    sys.path.insert(0, str(root))
    from src.analysis.utils import load_model

    data = root / "data" / MODEL
    records = json.loads((out / f"{MODEL}_predictions.json").read_text())["tasks"]
    reported = json.loads((out / f"{MODEL}_results.json").read_text())
    rows_by_task = {r["task"]: r for r in reported["results"]}
    available = {p.stem for p in data.glob("*.npy")} - {"avg_losses_by_step"}
    expected = {"arc_easy"} if args.smoke else available
    assert len(available) == 66 and set(records) == set(rows_by_task) == expected
    checkpoint = root / "model/best_model.pt"
    avg = data / "avg_losses_by_step.npy"
    anchor = data / "step10000-seed-default/word_losses_shard_00000141.npy"
    manifest = {}
    for p in [checkpoint, avg, anchor, *(data / f"{k}.npy" for k in sorted(expected))]:
        rel = str(p.relative_to(root))
        with p.open("rb") as fd:
            digest = hashlib.file_digest(fd, "sha256").hexdigest()
        pointer = subprocess.check_output(["git", "show", "HEAD:" + rel], cwd=root, text=True)
        assert f"oid sha256:{digest}\n" in pointer and f"size {p.stat().st_size}\n" in pointer
        manifest[rel] = digest
    loss_steps, losses = np.load(avg)
    scores = []
    pooled_errors = []
    for task in sorted(records):
        r = records[task]
        raw_steps, raw_acc = np.load(data / f"{task}.npy")
        steps, ai, li = np.intersect1d(raw_steps, loss_steps, return_indices=True)
        mask = steps > 0
        steps, truth = steps[mask], raw_acc[ai[mask]]
        np.testing.assert_array_equal(steps, r["steps"])
        np.testing.assert_array_equal(truth, r["accuracies"])
        np.testing.assert_array_equal(losses[li[mask]], r["losses"])
        boundary = int(len(steps)*0.2)
        assert len(steps) == 36 and boundary == r["context_end_idx"] and steps[boundary] == 10000
        assert len(r["predictions"]) == 28
        quantiles = np.array([[p[key] for key in ("q10","q25","median","q75","q90")]
                              for p in r["predictions"]])
        assert np.isfinite(quantiles).all() and np.isfinite(truth).all()
        errors = np.abs(quantiles[:, 2] - truth[boundary + 1:])
        # Compare error magnitudes across all held-out observations.
        np.testing.assert_allclose(np.abs(r["errors_per_step"]), errors, atol=1e-9)
        mae = float(errors.mean())
        np.testing.assert_allclose(mae, rows_by_task[task]["mae"], atol=1e-12, rtol=0)
        scores.append((task, len(errors), 100*mae))
        pooled_errors.extend(errors)
    # Independently construct ARC-Easy input directly from its raw arrays.
    raw_steps, arc_acc = np.load(data / "arc_easy.npy")
    ctx = arc_acc[np.isin(raw_steps, np.arange(1250,10001,1250))]
    assert len(ctx) == 8
    raw = np.load(anchor).ravel()[:256000]
    assert raw.size == 256000 and np.isfinite(raw).all()
    probs = np.clip(np.exp(-np.clip(raw, 0, 20)), 0, 1-1e-6).astype("float32")
    model, cfg = load_model(str(checkpoint), torch.device("cpu"))
    assert cfg["seed"] == 0 and cfg["inverse_perplexity"] and cfg["max_encoder_tokens"] == len(probs)
    with torch.inference_mode():
        q = model.forward(encoder_input=torch.from_numpy(probs[None]),
                          context_losses=torch.tensor(ctx[None], dtype=torch.float32),
                          context_gaps=torch.ones((1,8), dtype=torch.long),
                          context_mask=torch.ones((1,8))).reshape(-1).tolist()
    first = records["arc_easy"]["predictions"][0]
    np.testing.assert_allclose(q, [first[k] for k in ("q10","q25","median","q75","q90")],
                               rtol=0, atol=1e-6)
    first_truth = float(arc_acc[raw_steps == 11250].item())
    summary = {"tasks":len(scores), "excluded":sorted(available-expected), "targets":len(pooled_errors),
               "macro_mae_pp":float(np.mean([r[2] for r in scores])),
               "micro_mae_pp":float(np.mean(pooled_errors)*100),
               "max_author_diff_pp":max(abs(r[2]-100*rows_by_task[r[0]]["mae"]) for r in scores),
               "manual_first": {"step":11250,"median":q[2],"accuracy":first_truth,
                                "absolute_error_pp":100*abs(q[2]-first_truth)}}
    with (out / "by_task.csv").open("x") as f:
        writer = csv.writer(f)
        writer.writerow(("task","targets","mae_pp"))
        writer.writerows(scores)
    for name,obj in [("verified.json",summary),("inputs.sha256.json",manifest)]:
        with (out / name).open("x") as f:
            json.dump(obj,f,indent=2)
            f.write("\n")
    print({k:v for k,v in summary.items() if k!="excluded"})

if __name__ == "__main__":
    main()
