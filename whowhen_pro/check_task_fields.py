"""Check what the `task` field holds in every text trace, especially a gold answer.

Usage (from the neurips/ folder, venv active):
    python whowhen_pro/check_task_fields.py
    python whowhen_pro/check_task_fields.py --show math      # print one full task from a benchmark

No model is called.
"""

import argparse
import json
from collections import Counter, defaultdict

ANSWER_HINTS = ("answer", "gold", "solution", "expected", "target", "label", "reference")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="whowhen-pro/data/text.jsonl")
    ap.add_argument("--show", default=None, help="benchmark name: print one full task example")
    args = ap.parse_args()

    key_counts = Counter()
    per_bench = defaultdict(lambda: {"traces": 0, "with_answer": 0, "answer_keys": Counter()})
    total = 0
    shown = False

    with open(args.data, encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            task = row.get("task")
            if isinstance(task, str):
                task = json.loads(task) if task.strip() else {}
            task = task or {}
            total += 1

            key_counts.update(task.keys())
            b = per_bench[row["benchmark"]]
            b["traces"] += 1
            answer_keys = [k for k, v in task.items()
                           if any(h in k.lower() for h in ANSWER_HINTS) and v not in (None, "", [], {})]
            if answer_keys:
                b["with_answer"] += 1
                b["answer_keys"].update(answer_keys)

            if args.show and not shown and row["benchmark"] == args.show:
                print(f"=== example task: {row['id']} ({row['framework']}) ===")
                print(json.dumps(task, ensure_ascii=False, indent=2)[:3000])
                print()
                shown = True

    print(f"=== keys found in `task` across {total:,} traces ===")
    for k, n in key_counts.most_common():
        print(f"  {k:<25} {n:>6,}")

    print("\n=== traces with a non-empty answer-like field, by benchmark ===")
    for bench, b in sorted(per_bench.items(), key=lambda x: -x[1]["traces"]):
        keys = ", ".join(k for k, _ in b["answer_keys"].most_common()) or "-"
        print(f"  {bench:<20} {b['with_answer']:>5,} / {b['traces']:<5,} fields: {keys}")


if __name__ == "__main__":
    main()
