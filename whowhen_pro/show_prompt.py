"""Print the exact All-at-Once prompt the harness would send for a few traces.

Usage (from the neurips/ folder, venv active):
    python whowhen_pro/show_prompt.py --benchmark math --n 1
    python whowhen_pro/show_prompt.py --benchmark math --n 2 > whowhen_pro/logs/prompt_math.txt

Uses the harness's own functions (release_from_row, build_prompt), so the
output matches what a real run sends. No model is called.
"""

import argparse
import json
from pathlib import Path

from whowhen_eval.prompts import load_taxonomy
from whowhen_eval.run import build_prompt, release_from_row


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-root", default="./whowhen-pro")
    ap.add_argument("--benchmark", required=True)
    ap.add_argument("--n", type=int, default=1, help="number of traces to print")
    args = ap.parse_args()

    data_root = Path(args.data_root)
    taxonomy = load_taxonomy(data_root)

    shown = 0
    with open(data_root / "data" / "text.jsonl", encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            if row["benchmark"] != args.benchmark:
                continue

            release = release_from_row(row, "text", data_root)
            parts = build_prompt(release, row["framework"], taxonomy)
            text = "\n".join(p.get("text") or "" for p in parts if p.get("type") == "text")

            print("=" * 80)
            print(f"trace_id:  {row['id']}")
            print(f"framework: {row['framework']}")
            print(f"benchmark: {row['benchmark']}")
            print(f"prompt:    {len(text):,} characters (~{len(text) // 4:,} tokens)")
            print(f"answer key (ground_truth): {json.dumps(release.get('ground_truth'), ensure_ascii=False)}")
            print("=" * 80)
            print(text)
            print()

            shown += 1
            if shown >= args.n:
                break

    if shown == 0:
        print(f"No traces found for benchmark={args.benchmark!r}")


if __name__ == "__main__":
    main()