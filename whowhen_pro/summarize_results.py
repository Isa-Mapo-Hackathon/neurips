"""Summarize a harness results file: score, tokens and errors per trace.

Usage (from the neurips/ folder, venv active):
    python whowhen_pro/summarize_results.py whowhen_pro/results/<model_folder>/math.jsonl

Prints one block per trace, then totals. No model is called.
"""

import json
import sys


def main() -> None:
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(1)

    rows = [json.loads(line) for line in open(sys.argv[1], encoding="utf-8") if line.strip()]
    total_in = total_out = n_err = 0

    for r in rows:
        usage = r.get("usage") or {}
        tin = usage.get("input_tokens") or 0
        tout = usage.get("output_tokens") or 0
        total_in += tin
        total_out += tout
        if r.get("error"):
            n_err += 1

        raw = (r.get("raw_output") or "").strip().replace("\n", " | ")
        print("-" * 80)
        print(f"trace:       {r.get('trace_id')}")
        print(f"answer key:  {json.dumps(r.get('ground_truth'), ensure_ascii=False)}")
        print(f"prediction:  {json.dumps(r.get('prediction'), ensure_ascii=False)}")
        print(f"score:       {json.dumps(r.get('score'), ensure_ascii=False)}")
        print(f"tokens:      {tin:,} in / {tout:,} out   time: {r.get('duration_s')}s")
        print(f"error:       {r.get('error')}")
        print(f"raw output:  {raw[:300]}{'...' if len(raw) > 300 else ''}")

    n = len(rows) or 1
    print("=" * 80)
    print(f"traces: {len(rows)}   errors: {n_err}")
    print(f"tokens: {total_in:,} in / {total_out:,} out total; "
          f"{total_in // n:,} in / {total_out // n:,} out per trace")


if __name__ == "__main__":
    main()