"""Recalculate the paired comparison from saved predictions; Python stdlib only."""
import argparse
import csv
import gzip
import json
import math
from collections import defaultdict
from pathlib import Path
from statistics import mean

def read_text(path):
    return gzip.open(path, "rt") if path.suffix == ".gz" else path.open()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("neuneu", type=Path)
    parser.add_argument("lcpfn", type=Path)
    parser.add_argument("per_task", type=Path)
    args = parser.parse_args()
    with read_text(args.neuneu) as f:
        tasks = json.load(f)["tasks"]
    pairs = {}
    for task, r in tasks.items():
        k = r["context_end_idx"] + 1
        for step, truth, pred in zip(r["steps"][k:], r["accuracies"][k:], r["predictions"], strict=True):
            pairs[task, step] = (truth, pred["median"])
    errors = defaultdict(list)
    with read_text(args.lcpfn) as f:
        for row in csv.DictReader(f):
            task = row["task"]
            truth, neural = pairs.pop((task, int(row["step"])))
            assert truth == float(row["truth"])
            assert all(math.isfinite(float(row[key])) for key in ("q10","q25","median","q75","q90"))
            errors[task].append((100*abs(neural-truth),100*abs(float(row["median"])-truth)))
    assert not pairs and len(errors)==66 and all(len(v)==28 for v in errors.values())
    rows = []
    for task, values in sorted(errors.items()):
        n, b = map(mean,zip(*values))
        rows.append((task,len(values),n,b,b-n))
    with args.per_task.open("x") as f:
        w=csv.writer(f)
        w.writerow(["task","targets","neuneu_mae_pp","lcpfn_mae_pp","lcpfn_minus_neuneu_pp"])
        w.writerows(rows)
    summary = {"tasks":len(rows), "targets":sum(r[1] for r in rows),
               "neuneu_mae_pp":mean(r[2] for r in rows), "lcpfn_mae_pp":mean(r[3] for r in rows),
               "delta_pp":mean(r[4] for r in rows), "neuneu_wins":sum(r[4]>0 for r in rows)}
    print(json.dumps(summary,indent=2))

if __name__ == "__main__":
    main()
