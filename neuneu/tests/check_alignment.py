"""Rejoin the saved AI2 projections and compare every step, accuracy and cutoff."""
import argparse
import gzip
import hashlib
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "submission/space/scripts"
sys.path.insert(0, str(SCRIPTS))
from alignment import main as align


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("author_checkout", type=Path)
    args = parser.parse_args()
    rows = {}
    for source in ("c4-series", "c4-90m"):
        with gzip.open(ROOT / source / "evidence/score_rows.json.gz", "rt") as f:
            for row in json.load(f):
                key = tuple(row[k] for k in ("params", "data", "seed", "task", "step"))
                if key in rows and rows[key]["metrics"] != row["metrics"]:
                    raise ValueError(f"Conflicting source records for {key}")
                rows[key] = row
    pins = json.loads((SCRIPTS / "fingerprints.json").read_text())
    with tempfile.TemporaryDirectory() as tmp:
        combined = Path(tmp) / "source.json.gz"
        with gzip.open(combined, "wt") as f:
            json.dump(list(rows.values()), f)
        for size, pin in pins.items():
            work = Path(tmp) / size
            work.mkdir()
            (work / "score_rows.json.gz").symlink_to(combined)
            align(work, args.author_checkout, size)
            tasks = json.loads((work / "alignment.json").read_text())["tasks"]
            schedule = {task: [v["steps"], v["accuracies"], v["context_end_idx"]]
                        for task, v in tasks.items()}
            data = json.dumps(schedule, sort_keys=True, separators=(",", ":")).encode()
            if hashlib.sha256(data).hexdigest() != pin["schedule_sha256"]:
                raise ValueError(f"Schedule or observed accuracy differs for {size}")
    print("All six schedules and accuracy arrays match the pinned fingerprints.")


if __name__ == "__main__":
    main()
