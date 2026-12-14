"""Join original forecast files on held-out task and checkpoint, then score paired medians."""
import csv
import gzip
import json
import math
from collections import defaultdict
from pathlib import Path
from statistics import mean

SIZES = ("90M", "150M", "300M", "530M", "750M", "1B")
FIELDS = ("size", "task", "anchor_step", "step", "acc_raw", "neuneu_median", "lcpfn_median")


def reader(path):
    return gzip.open(path, "rt") if path.suffix == ".gz" else path.open()


def join(size, neural, baseline):
    with reader(neural) as f:
        tasks = json.load(f)["tasks"]
    with reader(baseline) as f:
        baseline_rows = list(csv.DictReader(f))
    lookup = {(r["task"], int(r["step"])): r for r in baseline_rows}
    if len(lookup) != len(baseline_rows):
        raise ValueError("Duplicate LC-PFN task/step")
    for task, row in sorted(tasks.items()):
        steps = row["steps"]
        k = len(steps) // 5
        if row["context_end_idx"] != k or steps != sorted(set(steps)) or steps[0] <= 0:
            raise ValueError(f"Invalid schedule for {size} {task}")
        for step, y, p in zip(steps[k+1:], row["accuracies"][k+1:], row["predictions"], strict=True):
            lc = lookup.pop((task, step))
            if float(lc["truth"]) != y:
                raise ValueError("Methods disagree on truth")
            yield (size, task, steps[k], step, y, p["median"], float(lc["median"]))
    if lookup:
        raise ValueError("Unpaired LC-PFN target")


def score(path, schedule):
    with Path(path).open() as f:
        table = csv.DictReader(f)
        if tuple(table.fieldnames) != FIELDS:
            raise ValueError("Unexpected columns")
        groups = defaultdict(list)
        keys = set()
        for r in table:
            size, task = r["size"], r["task"]
            anchor, step = int(r["anchor_step"]), int(r["step"])
            steps = schedule["sizes"][size]
            split = len(steps) // 5
            key = (size, task, step)
            if key in keys or anchor != steps[split] or step not in steps[split+1:] or task not in schedule["tasks"]:
                raise ValueError(f"Duplicate or invalid target {key}")
            keys.add(key)
            y, n, l = map(float, (r["acc_raw"], r["neuneu_median"], r["lcpfn_median"]))
            if not 0 <= y <= 1 or not all(map(math.isfinite,(n,l))):
                raise ValueError("Invalid observation")
            groups[size, task].append((100*abs(y-n), 100*abs(y-l)))
    sizes = []
    if set(schedule["sizes"]) != set(SIZES) or len(set(schedule["tasks"])) != 66:
        raise ValueError("Unexpected model or task coverage")
    for size in SIZES:
        steps = schedule["sizes"][size]
        if steps != sorted(set(steps)) or min(steps) <= 0:
            raise ValueError("Invalid positive step grid")
        expected = len(steps) - len(steps)//5 - 1
        pairs = []
        for task in schedule["tasks"]:
            errors = groups[size, task]
            if len(errors) != expected:
                raise ValueError(f"Missing targets for {size}/{task}")
            pairs.append(tuple(map(mean,zip(*errors))))
        n, l = map(mean, zip(*pairs))
        sizes.append(dict(size=size,tasks=len(pairs),targets=expected*len(pairs),per_task=expected,
                          neuneu_pp=n,lcpfn_pp=l,difference_pp=l-n,wins=sum(a<b for a,b in pairs),ties=sum(a==b for a,b in pairs)))
    count = sum(r["targets"] for r in sizes)
    metrics = ("neuneu_pp","lcpfn_pp","difference_pp")
    return dict(sizes=sizes,total_targets=count,task_size_pairs=sum(r["tasks"] for r in sizes),
                wins=sum(r["wins"] for r in sizes),ties=sum(r["ties"] for r in sizes),
                equal_size={k:mean(r[k] for r in sizes) for k in metrics},
                pooled_targets={k:sum(r["targets"]*r[k] for r in sizes)/count for k in metrics})


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("csv",type=Path)
    ap.add_argument("schedule",type=Path)
    args=ap.parse_args()
    print(json.dumps(score(args.csv,json.loads(args.schedule.read_text())),indent=2))
