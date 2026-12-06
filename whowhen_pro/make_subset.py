"""Build a reproducible stratified subset of Who&When Pro text traces.

Usage (from the neurips/ folder):
    python whowhen_pro/make_subset.py                 # 500 traces, seed 0
    python whowhen_pro/make_subset.py --n 300 --force

Strata are (benchmark, error mode) pairs. Each stratum gets slots in
proportion to its share of the full text split, rounded with the
largest-remainder method so the total is exactly n (ties go to the
stratum name that sorts first). Within each stratum, trace IDs are sorted
and then sampled without replacement. One random.Random(seed) is used
for all strata, visited in sorted order, so the same seed always gives
the same file.

Writes results/subset_ids.txt (one ID per line, sorted) and
results/subset_summary.txt (subset vs full split, per benchmark and per
error mode). Refuses to overwrite either unless --force is given.
Standard library only. No model is called.
"""

import argparse
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_DATA = HERE.parent / "whowhen-pro" / "data" / "text.jsonl"
DEFAULT_OUT = HERE / "results"


def error_mode(row: dict) -> str:
    gt = row.get("ground_truth")
    if isinstance(gt, str):
        try:
            gt = json.loads(gt)
        except json.JSONDecodeError:
            gt = None
    mode = gt.get("mode") if isinstance(gt, dict) else None
    return mode or "unknown"


def load_strata(path: Path) -> dict[tuple[str, str], list[str]]:
    strata: dict[tuple[str, str], list[str]] = defaultdict(list)
    seen: set[str] = set()
    with open(path, encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            row = json.loads(line)
            tid = row["id"]
            if tid in seen:
                sys.exit(f"duplicate trace id in {path}: {tid}")
            seen.add(tid)
            strata[(row["benchmark"], error_mode(row))].append(tid)
    return strata


def stratum_name(key: tuple[str, str]) -> str:
    return f"{key[0]}/{key[1]}"


def allocate(sizes: dict[tuple[str, str], int], n: int) -> dict[tuple[str, str], int]:
    """Largest-remainder allocation, in exact integer arithmetic."""
    total = sum(sizes.values())
    if not 0 < n <= total:
        sys.exit(f"--n must be between 1 and {total}, got {n}")
    alloc = {k: (n * c) // total for k, c in sizes.items()}
    leftover = n - sum(alloc.values())
    # Remainder of n*c/total is (n*c) % total / total; compare the numerators.
    order = sorted(sizes, key=lambda k: (-((n * sizes[k]) % total), stratum_name(k)))
    for k in order[:leftover]:
        alloc[k] += 1
    return alloc


def share_table(title: str, full: Counter, sub: Counter) -> list[str]:
    n_full, n_sub = sum(full.values()), sum(sub.values())
    width = max(len(title), *(len(k) for k in full))
    lines = [
        f"{title:<{width}}  {'full':>6} {'share':>7}  {'subset':>6} {'share':>7}  {'diff':>6}",
        "-" * (width + 46),
    ]
    for k in sorted(full, key=lambda k: (-full[k], k)):
        fs, ss = full[k] / n_full, sub[k] / n_sub
        lines.append(
            f"{k:<{width}}  {full[k]:>6} {fs:>7.2%}  {sub[k]:>6} {ss:>7.2%}  {(ss - fs) * 100:>+6.2f}"
        )
    lines.append(f"{'total':<{width}}  {n_full:>6} {'':>7}  {n_sub:>6}")
    return lines


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", type=Path, default=DEFAULT_DATA, help="text split (jsonl)")
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--n", type=int, default=500, help="subset size (default 500)")
    ap.add_argument("--seed", type=int, default=0, help="sampling seed (default 0)")
    ap.add_argument("--force", action="store_true", help="overwrite existing output files")
    args = ap.parse_args()

    ids_path = args.out_dir / "subset_ids.txt"
    summary_path = args.out_dir / "subset_summary.txt"
    existing = [p for p in (ids_path, summary_path) if p.exists()]
    if existing and not args.force:
        sys.exit(f"refusing to overwrite {', '.join(map(str, existing))} (pass --force)")

    strata = load_strata(args.data)
    sizes = {k: len(v) for k, v in strata.items()}
    alloc = allocate(sizes, args.n)

    rng = random.Random(args.seed)
    chosen: list[str] = []
    for key in sorted(strata, key=stratum_name):
        chosen.extend(rng.sample(sorted(strata[key]), alloc[key]))
    chosen.sort()
    assert len(chosen) == args.n == len(set(chosen))

    id_to_key = {tid: k for k, ids in strata.items() for tid in ids}
    full_bench, full_mode = Counter(), Counter()
    for (bench, mode), c in sizes.items():
        full_bench[bench] += c
        full_mode[mode] += c
    sub_bench = Counter(id_to_key[t][0] for t in chosen)
    sub_mode = Counter(id_to_key[t][1] for t in chosen)
    empty = sorted(stratum_name(k) for k, a in alloc.items() if a == 0)

    summary = [
        f"Subset summary: n={args.n}, seed={args.seed}, source={args.data.name}",
        f"Full split: {sum(sizes.values())} traces in {len(sizes)} (benchmark, error mode) strata",
        f"Strata with 0 slots (too small for their share to round up): {len(empty)}",
        *(f"  {s} ({sizes[tuple(s.split('/', 1))]} in full split)" for s in empty),
        "",
        *share_table("benchmark", full_bench, sub_bench),
        "",
        *share_table("error mode", full_mode, sub_mode),
        "",
    ]

    args.out_dir.mkdir(parents=True, exist_ok=True)
    ids_path.write_text("\n".join(chosen) + "\n", encoding="utf-8")
    summary_path.write_text("\n".join(summary), encoding="utf-8")
    print("\n".join(summary))
    print(f"wrote {ids_path} ({len(chosen)} ids) and {summary_path}")


if __name__ == "__main__":
    main()
