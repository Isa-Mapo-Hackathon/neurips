"""Run all six paired forecasts and independently check the output against the published summary."""
import argparse
import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE / "scripts"
sys.path.insert(0, str(SCRIPTS))
from paired import FIELDS, SIZES, join, score


def load(path):
    return json.loads(path.read_text())


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def run(log, *args):
    print(log.name, flush=True)
    with log.open("x") as f:
        result = subprocess.run(list(map(str,args)), stdout=f, stderr=subprocess.STDOUT)
    if result.returncode:
        raise RuntimeError(f"Stage failed. See {log}")


def reconstruct(args, py, out):
    """Acquire public raw inputs. Every target revision is pinned in scripts/evidence."""
    source = out / "sources"
    source.mkdir()
    run(out/"fetch-control.log",py,SCRIPTS/"fetch.py",source,args.repo,"300M",10000)
    run(out/"tokenizer.log",py,SCRIPTS/"tokenizer.py",source)
    run(out/"scores.log",py,SCRIPTS/"scores.py",source)
    run(out/"inventory.log",py,SCRIPTS/"inventory.py",source,args.repo)
    run(out/"control.log",py,SCRIPTS/"anchor.py",source,args.repo,"300M","--device",args.anchor_device)
    for size in SIZES:
        work = source / size
        if size == "300M":
            (work/"score_rows.json.gz").symlink_to(source/"score_rows.json.gz")
            run(out/"alignment-300M.log",py,SCRIPTS/"alignment.py",work,args.repo,size)
            released = args.repo/"data/DataDecide-c4-300M/step10000-seed-default/word_losses_shard_00000141.npy"
            (work/"anchor.npy").symlink_to(released)
            continue
        for name in ["shard","neox","control.json"]:
            (work/name).symlink_to(source/name)
        run(out/f"weights-{size}.log",py,SCRIPTS/"weights.py",work)
        if size == "90M":
            run(out/"anchor-90M.log",py,SCRIPTS/"anchor90.py",work,args.repo,size)
            (work/"anchor.npy").symlink_to(work/"90M-anchor.npy")
        else:
            run(out/f"anchor-{size}.log",py,SCRIPTS/"anchor.py",work,args.repo,size,"--device",args.anchor_device)
    return source


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo",required=True,type=Path,help="Pinned NeuNeu checkout with .venv")
    ap.add_argument("--lc-python",required=True,type=Path)
    ap.add_argument("--lc-weights",required=True,type=Path)
    ap.add_argument("--out",required=True,type=Path,help="Path that does not yet exist")
    ap.add_argument("--cache",type=Path,help="Six verified input directories with alignment.json, anchor.npy and a shared control.json")
    ap.add_argument("--anchor-device",choices=["cpu","mps"],default="mps",help="New public reconstruction of four large anchors only")
    a=ap.parse_args()
    a.repo=a.repo.resolve()
    py=a.repo/".venv/bin/python"
    pin=subprocess.check_output(["git","-C",a.repo,"rev-parse","HEAD"],text=True).strip()
    if pin!="e57a940682c4f8bccf0137ac41bde39a82dbb6d8":raise ValueError("Unexpected NeuNeu revision")
    if sys.flags.optimize or os.environ.get("PYTHONOPTIMIZE"):raise ValueError("Use Python with assertions enabled")
    os.environ["PYTHONDONTWRITEBYTECODE"]="1"
    os.environ.setdefault("PYTORCH_MPS_HIGH_WATERMARK_RATIO","0.95")
    os.environ.setdefault("PYTORCH_MPS_LOW_WATERMARK_RATIO","0.70")
    out=a.out.resolve()
    out.mkdir()
    inputs=a.cache.resolve() if a.cache else reconstruct(a,py,out)
    pins=load(SCRIPTS/"fingerprints.json")
    control=load(inputs/"control.json")
    if not control.get("passed"):raise ValueError("Missing passing 300M control")
    with (out/"paired.csv").open("x") as f:
        w=csv.writer(f);w.writerow(FIELDS)
        for size in SIZES:
            work=out/size
            work.mkdir()
            for name in ["alignment.json","anchor.npy"]:
                (work/name).symlink_to(inputs/size/name)
            (work/"control.json").symlink_to(inputs/"control.json")
            (work/size).mkdir()
            shutil.copy(SCRIPTS/"evidence"/size/"manifest.json",work/size/"manifest.json")
            rows=load(work/"alignment.json")["tasks"]
            schedule={t:[r["steps"],r["accuracies"],r["context_end_idx"]] for t,r in rows.items()}
            sched_hash=hashlib.sha256(json.dumps(schedule,sort_keys=True,separators=(",",":")).encode()).hexdigest()
            if sched_hash!=pins[size]["schedule_sha256"]:raise ValueError(f"{size} score fingerprint mismatch")
            actual=digest(work/"anchor.npy")
            if a.cache and actual!=pins[size]["anchor_sha256"]:raise ValueError(f"{size} anchor fingerprint mismatch")
            (work/"input-check.json").write_text(json.dumps(dict(schedule_sha256=sched_hash,anchor_sha256=actual,anchor_matches_original=actual==pins[size]["anchor_sha256"]),indent=2))
            run(work/"neuneu.log",py,SCRIPTS/"evaluate.py",work,a.repo,work/"neural")
            run(work/"lcpfn.log",a.lc_python,SCRIPTS/"run_lcpfn.py",a.lc_weights,work/"neural/predictions.json",work/"lc")
            w.writerows(join(size,work/"neural/predictions.json",work/"lc/predictions.csv"))
    measured=score(out/"paired.csv",load(HERE/"schedule.json"))
    (out/"measured.json").write_text(json.dumps(measured,indent=2)+"\n")
    ref=load(HERE/"results.json")["measured"]
    for field in ["total_targets","task_size_pairs","wins","ties"]:
        if measured[field]!=ref[field]:raise ValueError(f"{field} differs")
    for m,r in zip(measured["sizes"],ref["sizes"],strict=True):
        for k in ["neuneu_pp","lcpfn_pp","wins","ties","targets"]:
            if abs(m[k]-r[k])>1e-10:raise ValueError(f"{m['size']} {k} differs. See measured.json")
    print(json.dumps(measured["equal_size"]), measured["total_targets"],"paired targets")

if __name__=="__main__":
    main()
