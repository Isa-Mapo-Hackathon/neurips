"""Separate surrogate loss experiment. Use pinned author Python and PYTHONPATH."""

import csv
import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean

import numpy as np
import pyarrow.parquet as pq
from fetch import download, get_json
from scipy.optimize import minimize
from src.analysis.utils import (
    fit_logistic_scaling_law,
    logistic_function,
    predict_logistic,
)

cache, out = map(Path, sys.argv[1:3])
cache.mkdir(exist_ok=True)
out.mkdir(exist_ok=True)
root = Path(__file__).resolve().parent
artifact = root / "space"
sizes = json.loads((artifact / "schedule.json").read_text())["sizes"]
with Path(sys.argv[3]).open() as f:
    rows = list(csv.DictReader(f))
tasks = sorted({r["task"] for r in rows})
assert len(tasks) == 66 and len(rows) == 8910
rev = "9919b5a0e61e57a85021263918fa82d6ceaee038"
ppl_rev = "c4a9fa360a0c8351e71f3ede04dd165995fab68c"
url = "https://huggingface.co/datasets/allenai/DataDecide-"
events = []
events.append(
    download(
        url + "ppl-results/resolve/" + ppl_rev + "/data/train-00000-of-00001.parquet",
        cache / "ppl.parquet",
        "dda83054c20f9a378db63d48baf094b1d73ad5fa4b3af5e30768bff0ccd00886",
        2030850,
    )
)
ppl = pq.read_table(cache / "ppl.parquet")
columns = [k for k in ppl.column_names if k.startswith("eval/") and "c4_en" not in k]
assert len(columns) == 10 and not any(
    "organizer" in k.lower() for k in ppl.column_names
)
loss = {}
for r in ppl.to_pylist():
    if r["seed"] != "default" or r["params"] not in sizes or r["step"] <= 0:
        continue
    key = r["data"], r["params"], int(r["step"])
    assert key not in loss and int(r["step"]) == r["step"]
    values = {k: math.log(r[k]) for k in columns}
    assert all(math.isfinite(v) and v > 0 for v in values.values())
    loss[key] = (values["eval/pile-validation/Perplexity"], mean(values.values()))

train = defaultdict(dict)
held = {}
pattern = re.compile(r"'acc_raw': ([0-9.eE+-]+)(?=[,}])")
files = [dict(path="data/"+Path(v["uri"]).name, lfs=dict(oid=v["sha256"]), size=v["bytes"]) for v in json.loads(Path("space/logistic/sources.json").read_text())[1:]]
for obj in sorted(files, key=lambda f: f["path"]):
    if not obj["path"].startswith("data/train-"):
        continue
    path = cache / Path(obj["path"]).name
    events.append(
        download(
            url + "eval-results/resolve/" + rev + "/" + obj["path"],
            path,
            obj["lfs"]["oid"],
            obj["size"],
        )
    )
    print("Reading", path.name, flush=True)
    for batch in pq.ParquetFile(path).iter_batches(
        8192, columns=["data", "params", "step", "task", "seed", "metrics"]
    ):
        for d, s, t, task, seed, metrics in zip(
            *(c.to_pylist() for c in batch.columns)
        ):
            if seed != "default" or s not in sizes or t <= 0 or task not in tasks:
                continue
            key = (d, s, t)
            acc = float(pattern.search(metrics)[1])
            assert 0 <= acc <= 1
            if d == "C4":
                assert (s, task, t) not in held
                held[s, task, t] = acc
            elif key in loss:
                assert key not in train[task]
                train[task][key] = acc
assert len(events) == 5 and sorted(train) == tasks
(out / "sources.json").write_text(json.dumps(events, indent=2) + "\n")
keys = sorted(train[tasks[0]])
assert all(sorted(v) == keys for v in train.values())
assert all(k[0] != "C4" for k in keys)
print(
    len(keys),
    "training checkpoints",
    len({k[:2] for k in keys}),
    "configurations",
    flush=True,
)
with (out / "training_keys.csv").open("w") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["data", "size", "step", "pile_loss", "mean10_loss"])
    for k in keys:
        w.writerow([*k, *loss[k]])

retries = []
fits = {}
for task in tasks:
    print(task, flush=True)
    y = np.array([train[task][k] for k in keys])
    fits[task] = []
    for j in range(2):
        losses = np.array([loss[k][j] for k in keys])
        params, _ = fit_logistic_scaling_law(losses, y)
        if params is None:
            retries.append([task, j])
            x = np.log(losses + 1e-8)
            candidates = []

            # Same equation, bounds and squared error. Pick by training fit only.
            def objective(p, x=x, y=y):
                return np.mean((logistic_function(x, *p) - y) ** 2)

            for slope in (-50.0, -5.0, 5.0, 50.0):
                res = minimize(
                    objective,
                    [0.05, slope, np.median(x), np.mean(y)],
                    bounds=[(-2, 2), (-100, 100), (-10, 10), (0, 1)],
                    method="L-BFGS-B",
                    options={"maxiter": 3000, "ftol": 1e-12, "gtol": 1e-9},
                )
                if res.success:
                    candidates.append(res)
            if candidates:
                params = min(candidates, key=lambda res: res.fun).x
        assert params is not None and np.isfinite(params).all(), (task, j)
        fits[task].append(params.tolist())
(out / "retries.json").write_text(json.dumps(retries, indent=2) + "\n")
(out / "fits.json").write_text(json.dumps(fits, indent=2) + "\n")
with (out / "predictions.csv").open("w") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(
        ["size", "task", "step", "pile_loss", "mean10_loss", "pile_pred", "mean10_pred"]
    )
    for r in rows:
        s, task, t = r["size"], r["task"], int(r["step"])
        assert t > int(r["anchor_step"]) and held[s, task, t] == float(r["acc_raw"])
        if ("C4", s, t) not in loss:
            continue
        xs = loss["C4", s, t]
        preds = [predict_logistic(np.array([x]), p)[0] for x, p in zip(xs, fits[task])]
        assert np.isfinite(preds).all()
        w.writerow([s, task, t, *xs, *map(float, preds)])
