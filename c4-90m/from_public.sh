#!/usr/bin/env bash
# Full reconstruction with pinned public inputs. Use a fresh output directory on macOS.
set -euo pipefail
if [[ $# != 4 ]]; then
  echo "Usage: bash from_public.sh NEW_OUTPUT AUTHOR_CHECKOUT LC_PYTHON LC_WEIGHTS" >&2
  exit 2
fi
pkg=$(cd "$(dirname "$0")" && pwd)
mkdir "$1"
out=$(cd "$1" && pwd)
repo=$(cd "$2" && pwd)
lp=$(cd "$(dirname "$3")" && pwd)/$(basename "$3")
lw=$(cd "$(dirname "$4")" && pwd)/$(basename "$4")
py="$repo/.venv/bin/python"
cd "$pkg"
shasum -a 256 -c SHA256SUMS > "$out/package-checks.log"
run() {
  local stage=$1
  shift
  /usr/bin/time -lp "$@" > "$out/$stage.log" 2>&1
}
run fetch300 "$py" fetch.py "$out" "$repo" 300M 10000
run neox "$py" tokenizer.py "$out"
run scores "$py" scores.py "$out"
run alignment "$py" alignment.py "$out" "$repo"
run control "$py" anchor.py "$out" "$repo" 300M
anchor=$("$py" -c 'import json,sys; t=json.load(open(sys.argv[1]))["tasks"].values(); s={r["steps"][r["context_end_idx"]] for r in t}; assert len(s)==1; print(s.pop())' "$out/alignment.json")
run fetch90 "$py" fetch.py "$out" "$repo" 90M "$anchor"
run anchor90 "$py" anchor.py "$out" "$repo" 90M
for stage in smoke full; do
  args=()
  if [[ $stage == smoke ]]; then args+=(--smoke); fi
  run "neural-$stage" "$py" evaluate.py "$out" "$repo" "$out/$stage" ${args[@]+"${args[@]}"}
  run "lcpfn-$stage" "$lp" run_lcpfn.py "$lw" "$out/$stage/predictions.json" "$out/lc-$stage"
  run "score-$stage" "$py" verify.py "$out/score_rows.json.gz" "$out/90M/manifest.json" "$out/$stage/predictions.json" "$out/lc-$stage/predictions.csv" "$out/verify-$stage" ${args[@]+"${args[@]}"}
  cmp "evidence/$stage-by_task.csv" "$out/verify-$stage/by_task.csv"
done
run check-first "$py" check_first.py "$out" "$repo" "$out/smoke/predictions.json"
