"""Independently replay the fitted formula and score only common future targets."""

import csv
import json
import math
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean

if len(sys.argv) not in (2, 3) or (len(sys.argv) == 3 and sys.argv[2] != "--predictions-only"):
    sys.exit("Usage: score.py EVIDENCE [--predictions-only]")
out = Path(sys.argv[1])
predictions_only = len(sys.argv) == 3


def read(path):
    with path.open() as f:
        yield from csv.DictReader(f)


def key(r):
    return r["size"], r["task"], int(r["step"])


artifact = (
    Path(__file__).resolve().parents[1] / "submission/open-artifact/data/paired.csv"
)
base = {key(r): r for r in read(artifact)}
assert len(base) == 8910
fits = json.loads((out / "fits.json").read_text())
train = list(read(out / "training_keys.csv"))
assert all(r["data"] != "C4" and int(r["step"]) > 0 for r in train)
names = ["neuneu", "pile", "mean10", "lcpfn"]
groups = defaultdict(list)
for r in read(out / "predictions.csv"):
    size, task, t = key(r)
    b = base.pop(key(r))
    assert t > int(b["anchor_step"])
    preds = [float(b["neuneu_median"])]
    for col, (a, k, mid, c) in zip(["pile", "mean10"], fits[task]):
        if predictions_only:
            y = float(r[col + "_pred"])
            if not math.isfinite(y):
                raise ValueError("Invalid forecast")
            preds.append(y)
            continue
        x = math.log(float(r[col + "_loss"]) + 1e-8)
        y = a / (1 + math.exp(-k * (x - mid))) + c
        assert abs(y - float(r[col + "_pred"])) < 1e-12
        preds.append(y)
    preds.append(float(b["lcpfn_median"]))
    groups[size, task].append([100 * abs(y - float(b["acc_raw"])) for y in preds])
assert len(base) == 132 and {(s, t) for s, _, t in base} == {
    ("300M", 11250),
    ("300M", 22500),
}
assert len(groups) == 396
by_size = defaultdict(list)
with (out / "task_mae.csv").open("w") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["size", "task", "n", *names])
    for (size, task), values in groups.items():
        avg = list(map(mean, zip(*values)))
        by_size[size].append(avg)
        w.writerow([size, task, len(values), *avg])
assert all(len(v) == 66 for v in by_size.values())
table = {s: dict(zip(names, map(mean, zip(*v)))) for s, v in by_size.items()}
result = {
    "training_checkpoints": len(train),
    "families": len({r["data"] for r in train}),
    "configurations": len({(r["data"], r["size"]) for r in train}),
    "targets": sum(map(len, groups.values())),
    "by_size": table,
    "equal_size": {n: mean(v[n] for v in table.values()) for n in names},
    "pooled": dict(
        zip(names, map(mean, zip(*(v for group in groups.values() for v in group))))
    ),
    "neuneu_wins": {
        n: sum(v[0] < v[i] for group in by_size.values() for v in group)
        for i, n in enumerate(names)
        if i
    },
}
retried = {task for task, _ in json.loads((out / "retries.json").read_text())}
direct = [
    list(map(mean, zip(*v))) for (_, task), v in groups.items() if task not in retried
]
result["no_retry_tasks"] = len(direct) // 6
result["no_retry_equal_size"] = dict(zip(names, map(mean, zip(*direct))))
assert all(len(v) == 2 for v in fits.values())
assert len(train) == 4160 and result["configurations"] == 144
assert result["targets"] == 8778
print(json.dumps(result, indent=2))
(out / "summary.json").write_text(json.dumps(result, indent=2) + "\n")
