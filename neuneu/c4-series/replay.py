"""Replay four paired forecasts from local anchors, or just re-score them offline."""

import argparse
import gzip
import hashlib
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SIZES = ("150M", "530M", "750M", "1B")


def read(p):
    return gzip.decompress(p.read_bytes()) if p.suffix == ".gz" else p.read_bytes()


def identical(a, b):
    if read(a) != read(b):
        raise ValueError(f"Replay differs: {a.name} and {b.name}")


def run(*cmd):
    subprocess.run(list(map(str, cmd)), check=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("out", type=Path, help="New output folder")
    ap.add_argument("--repo", type=Path)
    ap.add_argument("--lc-python", type=Path)
    ap.add_argument("--lc-weights", type=Path)
    ap.add_argument("--anchors", type=Path, help="Root containing SIZE/anchor.npy from public reconstruction")
    a = ap.parse_args()
    supplied = [v is not None for v in [a.repo, a.lc_python, a.lc_weights]]
    if any(supplied) and not all(supplied):
        ap.error("Supply all three model input paths for inference replay")
    out = a.out.resolve()
    out.mkdir()
    e = HERE / "evidence"
    for size in SIZES:
        model = e / size
        work = out / size
        work.mkdir()
        neo = model / "full-neural.json.gz"
        lc = model / "full-lc.csv.gz"
        if a.repo:
            (work / "alignment.json").write_bytes(read(model / "alignment.json.gz"))
            source = a.anchors / size / "anchor.npy" if a.anchors else model / "anchor.npy.gz"
            if not source.is_file():
                ap.error("Supply reconstructed arrays with --anchors for predictor replay")
            anchor = read(source)
            pins = json.loads((HERE.parent / "submission/space/scripts/fingerprints.json").read_text())
            if hashlib.sha256(anchor).hexdigest() != pins[size]["anchor_sha256"]:
                raise ValueError(f"{size} anchor fingerprint differs")
            (work / "anchor.npy").write_bytes(anchor)
            (work / "control.json").write_bytes(read(e / "control.json"))
            (work / size).mkdir()
            (work / size / "manifest.json").write_bytes(read(model / "manifest.json"))
            run(
                a.repo / ".venv/bin/python",
                HERE / "evaluate.py",
                work,
                a.repo.resolve(),
                work / "neural",
            )
            run(
                a.lc_python,
                HERE / "run_lcpfn.py",
                a.lc_weights,
                work / "neural/predictions.json",
                work / "lc",
            )
            identical(neo, work / "neural/predictions.json")
            identical(lc, work / "lc/predictions.csv")
        run(
            sys.executable,
            HERE / "verify.py",
            e / "score_rows.json.gz",
            model / "manifest.json",
            neo,
            lc,
            work / "scores",
        )
        identical(model / "full-summary.json", work / "scores/summary.json")
        identical(model / "full-by_task.csv", work / "scores/by_task.csv")
    print(
        "Verified four score tables and summaries"
        + (" and four complete pairs of prediction files" if a.repo else "")
    )


if __name__ == "__main__":
    main()
