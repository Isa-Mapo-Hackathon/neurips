#!/usr/bin/env bash
# Run one new model at a time. ROOT holds the shared shard inputs and passing control.
set -euo pipefail
root=$1; size=$2; repo=$3; lc_python=$4; lc_weights=$5
pkg=$(cd "$(dirname "$0")" && pwd)
work="$root/$size"; py="$repo/.venv/bin/python"
export PYTHONDONTWRITEBYTECODE=1
if [[ $size != 150M ]]; then
  export PYTORCH_MPS_HIGH_WATERMARK_RATIO=0.95
  export PYTORCH_MPS_LOW_WATERMARK_RATIO=0.70
fi
timed() {
  local stage=$1
  shift
  /usr/bin/time -lp "$@" > "$work/$stage.log" 2>&1
}
for name in neox shard control.json; do
  [[ -e "$work/$name" ]] || ln -s "$root/$name" "$work/$name"
done
if [[ ! -f "$work/$size/manifest.json" ]]; then timed weights "$py" "$pkg/weights.py" "$work"; fi
timed anchor "$py" "$pkg/anchor.py" "$work" "$repo" "$size" --device mps
for stage in smoke full; do
  args=()
  if [[ $stage == smoke ]]; then args+=(--smoke); fi
  timed "neural-$stage" "$py" "$pkg/evaluate.py" "$work" "$repo" "$work/$stage" ${args[@]+"${args[@]}"}
  timed "lc-$stage" "$lc_python" "$pkg/run_lcpfn.py" "$lc_weights" "$work/$stage/predictions.json" "$work/lc-$stage"
  timed "verify-$stage" "$py" "$pkg/verify.py" "$root/score_rows.json.gz" "$work/$size/manifest.json" "$work/$stage/predictions.json" "$work/lc-$stage/predictions.csv" "$work/verify-$stage" ${args[@]+"${args[@]}"}
done
"$py" "$pkg/first_prediction.py" "$work" "$repo" > "$work/first.json"
cat "$work/verify-full/summary.json"
