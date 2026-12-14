"""Preserve a compact, portable evidence set after scoring a size."""

import gzip
import json
import re
import shutil
import sys
from pathlib import Path


def compress(src, dest):
    dest.write_bytes(gzip.compress(src.read_bytes(), mtime=0))


def timing(file):
    lines = file.read_text()
    return {
        k: conv(re.search(regex, lines, re.MULTILINE)[1])
        for k, regex, conv in [
            ("wall_s", r"^real\s+(\S+)", float),
            ("peak_rss_bytes", r"^\s*(\d+)\s+maximum resident set size", int),
            ("peak_footprint_bytes", r"^\s*(\d+)\s+peak memory footprint", int),
        ]
    }


def bundle(work, evidence):
    size = work.name
    out = evidence / size
    out.mkdir(parents=True)
    for name in ("inventory.json", "anchor.json"):
        shutil.copyfile(work / name, out / name)
    shutil.copyfile(work / size / "manifest.json", out / "manifest.json")
    compress(work / "anchor.npy", out / "anchor.npy.gz")
    compress(work / "alignment.json", out / "alignment.json.gz")
    timings = {}
    (out / "logs").mkdir()
    for name in [
        "weights",
        "anchor",
        *[
            f"{method}-{stage}"
            for stage in ["smoke", "full"]
            for method in ["neural", "lc", "verify"]
        ],
    ]:
        file = work / f"{name}.log"
        timings[name] = timing(file)
        shutil.copyfile(file, out / "logs" / file.name)
    for stage in ("smoke", "full"):
        compress(work / stage / "predictions.json", out / f"{stage}-neural.json.gz")
        compress(work / f"lc-{stage}" / "predictions.csv", out / f"{stage}-lc.csv.gz")
        for name in ("by_task.csv", "summary.json"):
            shutil.copyfile(work / f"verify-{stage}" / name, out / f"{stage}-{name}")
    (out / "timings.json").write_text(json.dumps(timings, indent=2) + "\n")


if __name__ == "__main__":
    bundle(*map(Path, sys.argv[1:]))
