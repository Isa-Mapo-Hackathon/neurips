"""Run a timed macOS CPU evaluation, preserving the author's logs and output."""
import argparse
import json
import os
import platform
import shlex
import subprocess
import time
from pathlib import Path

PIN = "e57a940682c4f8bccf0137ac41bde39a82dbb6d8"
MODEL = "DataDecide-c4-300M"

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    parser.add_argument("output", type=Path, help="New output directory")
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    src, out = args.checkout.resolve(), args.output.resolve()
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=src, text=True).strip()
    if revision != PIN or platform.system() != "Darwin":
        parser.error("Expected the pinned checkout on macOS for /usr/bin/time -l")
    out.mkdir(parents=True, exist_ok=False)
    cmd = [".venv/bin/python", "-u", "-m", "src.analysis.eval_scaling_predictions",
           "--data_dir", "./data", "--output_dir", os.path.relpath(out, src),
           "--context_ratio", "0.2", "--prediction_mode", "anchored", "--device", "cpu",
           "neural", "--model_name", MODEL, "--checkpoint", "./model/best_model.pt"]
    if args.smoke:
        cmd += ['--tasks=["arc_easy"]']
    start = time.monotonic()
    elapsed = lambda: round(time.monotonic() - start, 4)
    started_tasks = {}
    end_tasks = None
    with (out / "run.log").open("x") as log:
        proc = subprocess.Popen(["/usr/bin/time", "-lp", *cmd], cwd=src, text=True,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        for line in proc.stdout:
            log.write(line)
            if line.strip().startswith("Processing "):
                started_tasks[line.strip()[len("Processing "):].removesuffix("...")] = elapsed()
            if end_tasks is None and line.startswith("Saved results to"):
                end_tasks = elapsed()
        code = proc.wait()
    lines = (out / "run.log").read_text().splitlines()
    rss = next(int(s.split()[0]) for s in lines if "maximum resident set size" in s)
    timing = {"revision": revision, "command": shlex.join(cmd), "wall_s": elapsed(),
              "peak_rss_bytes": rss, "task_start_s": started_tasks, "saved_s": end_tasks,
              "exit_code": code}
    (out / "run.json").write_text(json.dumps(timing, indent=2) + "\n")
    if code or not end_tasks or any("Error:" in line for line in lines):
        raise SystemExit(f"Evaluation failed; inspect {out / 'run.log'}")

if __name__ == "__main__":
    main()
