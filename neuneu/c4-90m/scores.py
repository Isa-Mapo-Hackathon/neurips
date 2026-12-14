"""Read relevant default-seed rows from four pinned parquet shards using range requests."""

import ast
import concurrent.futures
import gzip
import json
import sys
from pathlib import Path
import pyarrow.parquet as pq
from huggingface_hub import HfFileSystem

REV = "9919b5a0e61e57a85021263918fa82d6ceaee038"


def scan(i):
    path = f"datasets/allenai/DataDecide-eval-results@{REV}/data/train-{i:05d}-of-00004.parquet"
    rows, groups = [], []
    with HfFileSystem(token=False).open(path, "rb", block_size=128_000) as f:
        t = pq.ParquetFile(f)
        for n in range(t.num_row_groups):
            rg = t.metadata.row_group(n)

            def overlaps(col, expected):
                s = rg.column(col).statistics
                return (
                    not s
                    or not s.has_min_max
                    or any(s.min <= key <= s.max for key in expected)
                )

            if (
                not overlaps(0, ["90M", "300M"])
                or not overlaps(1, ["C4"])
                or not overlaps(4, ["default"])
            ):
                continue
            groups.append(n)
            table = t.read_row_group(
                n,
                columns=[
                    "params",
                    "data",
                    "seed",
                    "step",
                    "task",
                    "metrics",
                    "chinchilla",
                ],
            )
            for row in table.to_pylist():
                if (
                    row["data"] == "C4"
                    and row["params"] in ("90M", "300M")
                    and row["seed"] == "default"
                ):
                    metrics = ast.literal_eval(
                        row.pop("metrics").replace("nan", "None")
                    )
                    row["metrics"] = {
                        k: v
                        for k, v in metrics.items()
                        if k.startswith("acc") or k == "primary_metric"
                    }
                    rows.append(row)
    return rows, {"file": path, "groups_read": groups, "matched_rows": len(rows)}


if __name__ == "__main__":
    root = Path(sys.argv[1])
    with concurrent.futures.ThreadPoolExecutor(4) as workers:
        shards = list(workers.map(scan, range(4)))
    rows = [r for part, _ in shards for r in part]
    with gzip.open(root / "score_rows.json.gz", "xt") as f:
        json.dump(rows, f, separators=(",", ":"))
    (root / "score_sources.json").write_text(
        json.dumps([m for _, m in shards], indent=2) + "\n"
    )
    print(
        len(rows),
        sorted({r["params"] for r in rows}),
        sorted({r["seed"] for r in rows}),
    )
