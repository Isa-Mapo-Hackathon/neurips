"""Independently recompute both methods' coverage and MAE from AI2 rows and saved forecasts."""

import argparse
import csv
import gzip
import json
import math
from pathlib import Path
from statistics import mean


def open_text(p):
    return gzip.open(p, "rt") if p.suffix == ".gz" else p.open()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ["scores", "manifest", "neural", "lc", "output"]:
        ap.add_argument(name, type=Path)
    ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args()
    size = json.loads(a.manifest.read_text())["repo"].split("-")[-1]
    with open_text(a.scores) as f:
        records = [
            r
            for r in json.load(f)
            if (r["data"], r["params"], r["seed"]) == ("C4", size, "default")
        ]
    keys = {(r["task"], r["step"]): r["metrics"]["acc_raw"] for r in records}
    assert len(keys) == len(records)
    steps = {int(k) for k in json.loads(a.manifest.read_text())["default_steps"]}
    with open_text(a.neural) as f:
        forecasts = json.load(f)["tasks"]
    with open_text(a.lc) as f:
        lc = list(csv.DictReader(f))
    lookup = {(r["task"], int(r["step"])): r for r in lc}
    assert len(lookup) == len(lc)
    tasks = {"arc_easy"} if a.smoke else {t for t, s in keys}
    assert set(forecasts) == tasks
    by_task = []
    all_n, all_l = [], []
    for task in sorted(tasks):
        aligned = sorted(s for t, s in keys if t == task and s > 0 and s in steps)
        k = len(aligned) // 5 + 1
        r = forecasts[task]
        assert r["steps"] == aligned and r["context_end_idx"] == k - 1
        assert [keys[task, s] for s in aligned] == r["accuracies"]
        n, l = [], []
        for s, p in zip(aligned[k:], r["predictions"], strict=True):
            z = lookup.pop((task, s))
            truth = keys[task, s]
            assert truth == float(z["truth"]) and math.isfinite(truth)
            for q in ("q10", "q25", "median", "q75", "q90"):
                assert math.isfinite(p[q]) and math.isfinite(float(z[q]))
            n.append(100 * abs(truth - p["median"]))
            l.append(100 * abs(truth - float(z["median"])))
        assert abs(mean(n) - 100 * r["author_mae"]) < 1e-11
        by_task.append([task, len(n), mean(n), mean(l), mean(l) - mean(n)])
        all_n.extend(n)
        all_l.extend(l)
    assert not lookup
    out = a.output
    out.mkdir()
    with (out / "by_task.csv").open("x") as f:
        w = csv.writer(f)
        w.writerow(
            ["task", "targets", "neuneu_pp", "lc_pfn_pp", "lc_pfn_minus_neuneu_pp"]
        )
        w.writerows(by_task)
    summary = {
        "tasks": len(tasks),
        "targets": len(all_n),
        "neuneu_macro_pp": mean(x[2] for x in by_task),
        "lc_pfn_macro_pp": mean(x[3] for x in by_task),
        "difference_pp": mean(x[4] for x in by_task),
        "neuneu_micro_pp": mean(all_n),
        "lc_pfn_micro_pp": mean(all_l),
        "neuneu_wins": sum(x[4] > 0 for x in by_task),
        "ties": sum(x[4] == 0 for x in by_task),
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(summary)


if __name__ == "__main__":
    main()
