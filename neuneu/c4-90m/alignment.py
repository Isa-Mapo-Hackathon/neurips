"""Match all raw 300M scores to the author's arrays, then intersect 90M scores with default revisions."""

import gzip
import json
import sys
from pathlib import Path
import numpy as np
from fetch import default_revisions


def main(root, repo):
    rows = json.load(gzip.open(root / "score_rows.json.gz", "rt"))
    reference = repo / "data/DataDecide-c4-300M"
    tasks = sorted(
        x.stem for x in reference.glob("*.npy") if x.name != "avg_losses_by_step.npy"
    )
    assert len(tasks) == 66
    by_key = {(r["params"], r["task"], r["step"]): r["metrics"] for r in rows}
    assert len(rows) == len(by_key)
    control = []
    aligned = {}
    steps = default_revisions("90M")
    # On the control all eligible default checkpoint IDs also have published average losses.
    control_steps = set(default_revisions("300M"))
    control_loss_steps = set(np.load(reference / "avg_losses_by_step.npy")[0])
    assert control_steps == control_loss_steps
    for task in tasks:
        s, truth = np.load(reference / f"{task}.npy")
        observed = sorted(
            step for size, k, step in by_key if size == "300M" and k == task
        )
        np.testing.assert_array_equal(s, observed)
        acc = [by_key["300M", task, int(step)]["acc_raw"] for step in s]
        primary = [by_key["300M", task, int(step)]["primary_metric"] for step in s]
        control.append(
            {
                "task": task,
                "rows": len(s),
                "raw_max_abs": float(np.max(np.abs(acc - truth))),
                "primary_max_abs": float(np.max(np.abs(primary - truth))),
            }
        )
        np.testing.assert_allclose(acc, truth, atol=1e-12, rtol=0)
        actual = {step for size, k, step in by_key if size == "90M" and k == task}
        included = sorted(actual & set(steps) - {0})
        k = int(len(included) * 0.2) + 1
        aligned[task] = {
            "steps": included,
            "accuracies": [by_key["90M", task, step]["acc_raw"] for step in included],
            "context_end_idx": k - 1,
            "missing_scores": sorted(set(steps) - actual),
            "scores_without_revision": sorted(actual - set(steps)),
        }
    assert set(aligned) == {k for size, k, s in by_key if size == "90M"}
    (root / "alignment.json").write_text(
        json.dumps(
            {
                "control": control,
                "tasks": aligned,
                "default_revisions": dict(sorted(steps.items())),
            },
            indent=2,
        )
        + "\n"
    )
    print(
        len(tasks),
        sum(v["rows"] for v in control),
        max(v["raw_max_abs"] for v in control),
    )
    print(
        [
            (k, v["steps"][v["context_end_idx"]], v["missing_scores"])
            for k, v in list(aligned.items())[:1]
        ]
    )


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
