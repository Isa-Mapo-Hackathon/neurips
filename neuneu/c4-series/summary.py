"""Combine task-level scores with equal size weights and, separately, equal target weights."""

import csv
import gzip
import json
from pathlib import Path
from statistics import mean


def check_rows(neural_file, lc_file, rows, neural_scores, lc_scores):
    with gzip.open(neural_file, "rt") as f:
        neural = json.load(f)["tasks"]
    with gzip.open(lc_file, "rt") as f:
        lc_rows = list(csv.DictReader(f))
    lc = {(r["task"], int(r["step"])): r for r in lc_rows}
    assert len(lc) == len(lc_rows)
    assert set(neural) == {r["task"] for r in rows}
    for row, nscore, lscore in zip(rows, neural_scores, lc_scores, strict=True):
        task = row["task"]
        r = neural[task]
        start = r["context_end_idx"] + 1
        nerrors, lerrors = [], []
        for step, y, p in zip(
            r["steps"][start:], r["accuracies"][start:], r["predictions"], strict=True
        ):
            prediction = lc.pop((task, step))
            assert y == float(prediction["truth"])
            nerrors.append(100 * abs(y - p["median"]))
            lerrors.append(100 * abs(y - float(prediction["median"])))
        assert len(nerrors) == int(row["targets"])
        assert (
            abs(mean(nerrors) - nscore) < 1e-10 and abs(mean(lerrors) - lscore) < 1e-10
        )
    assert not lc


def summarize(e):
    table = []
    for size in ["90M", "150M", "300M", "530M", "750M", "1B"]:
        source = (
            e / "prior" / f"{size}.csv"
            if size in ["90M", "300M"]
            else e / size / "full-by_task.csv"
        )
        with source.open() as f:
            rows = list(csv.DictReader(f))
        assert len(rows) == 66 and len({r["task"] for r in rows}) == 66
        nn = [float(r.get("neuneu_pp", r.get("neuneu_mae_pp"))) for r in rows]
        lc = [float(r.get("lc_pfn_pp", r.get("lcpfn_mae_pp"))) for r in rows]
        prefix = size if size in ["90M", "300M"] else "full"
        check_rows(
            source.parent / f"{prefix}-neural.json.gz",
            source.parent / f"{prefix}-lc.csv.gz",
            rows,
            nn,
            lc,
        )
        counts = [int(r["targets"]) for r in rows]
        assert len(set(counts)) == 1
        table.append(
            {
                "size": size,
                "tasks": len(rows),
                "targets": sum(counts),
                "per_task": counts[0],
                "neuneu_pp": mean(nn),
                "lcpfn_pp": mean(lc),
                "difference_pp": mean(l - n for l, n in zip(lc, nn)),
                "wins": sum(n < l for n, l in zip(nn, lc)),
                "ties": sum(n == l for n, l in zip(nn, lc)),
            }
        )
    n = sum(r["targets"] for r in table)
    return {
        "sizes": table,
        "total_targets": n,
        "task_size_pairs": sum(r["tasks"] for r in table),
        "wins": sum(r["wins"] for r in table),
        "ties": sum(r["ties"] for r in table),
        "equal_size": {
            k: mean(r[k] for r in table)
            for k in ["neuneu_pp", "lcpfn_pp", "difference_pp"]
        },
        "pooled_targets": {
            k: sum(r["targets"] * r[k] for r in table) / n
            for k in ["neuneu_pp", "lcpfn_pp", "difference_pp"]
        },
    }


if __name__ == "__main__":
    print(json.dumps(summarize(Path(__file__).resolve().parent / "evidence"), indent=2))
