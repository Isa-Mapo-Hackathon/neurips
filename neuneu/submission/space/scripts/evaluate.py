"""Call the pinned author's anchored evaluator directly with score/revision alignment and actual word losses."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import torch


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root", type=Path)
    ap.add_argument("checkout", type=Path)
    ap.add_argument("output", type=Path)
    ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args()
    a.output.mkdir()
    sys.path.insert(0, str(a.checkout))
    from src.analysis.eval_scaling_predictions import (
        compute_errors,
        make_anchored_predictions,
    )
    from src.analysis.utils import load_model, load_raw_losses

    ckpt = a.checkout / "model/best_model.pt"
    with ckpt.open("rb") as f:
        assert (
            hashlib.file_digest(f, "sha256").hexdigest()
            == "05be3a844f056d14a10d3ce05778e8aec512e3b618c45367392d0efc09c5ea4f"
        )
    cpu = torch.device("cpu")
    model, cfg = load_model(str(ckpt), cpu)
    assert (
        cfg["seed"] == 0
        and cfg["soft_prompt_type"] == "cnn"
        and cfg["max_encoder_tokens"] == 256000
    )
    alignment = json.loads((a.root / "alignment.json").read_text())
    data = alignment["tasks"]
    size = alignment["size"]
    run_name = f"DataDecide-c4-{size}"
    results = {}
    ckpt_manifest = json.loads((a.root / size / "manifest.json").read_text())
    assert json.loads((a.root / "control.json").read_text())["passed"]
    parent = (
        a.output / "data" / run_name / f"step{ckpt_manifest['anchor']}-seed-default"
    )
    parent.mkdir(parents=True)
    (parent / "word_losses_shard_00000141.npy").symlink_to(
        (a.root / "anchor.npy").resolve()
    )
    actual = load_raw_losses(
        a.output / "data",
        run_name,
        ckpt_manifest["anchor"],
        max_tokens=cfg["max_encoder_tokens"],
        loss_file_pattern=cfg["loss_file_pattern"],
        inverse_perplexity=True,
        bin_min=cfg["bin_min"],
        bin_max=cfg["bin_max"],
    )
    assert (
        actual is not None
        and actual.size == 256000
        and np.isfinite(actual).all()
        and np.ptp(actual) > 0
    )
    for task in ["arc_easy"] if a.smoke else sorted(data):
        row = data[task]
        steps = np.array(row["steps"])
        truth = np.array(row["accuracies"])
        k = row["context_end_idx"]
        assert steps[k] == ckpt_manifest["anchor"]
        pred = make_anchored_predictions(
            model,
            a.output / "data",
            run_name,
            steps,
            truth[: k + 1],
            k,
            len(steps) - k - 1,
            cpu,
            loss_file_pattern=cfg["loss_file_pattern"],
            soft_prompt_type=cfg["soft_prompt_type"],
            inverse_perplexity=cfg["inverse_perplexity"],
            bin_min=cfg["bin_min"],
            bin_max=cfg["bin_max"],
            max_encoder_tokens=cfg["max_encoder_tokens"],
        )
        assert len(pred) == len(steps) - k - 1 and all(
            np.isfinite(list(item.values())).all() for item in pred
        )
        results[task] = {
            "steps": steps.tolist(),
            "accuracies": truth.tolist(),
            "context_end_idx": k,
            "predictions": pred,
            "author_mae": float(compute_errors(truth[k + 1 :], pred)["mae"]),
        }
    (a.output / "predictions.json").write_text(
        json.dumps({"model_name": run_name, "tasks": results}, separators=(",", ":"))
        + "\n"
    )
    print(len(results), "tasks")


if __name__ == "__main__":
    main()
