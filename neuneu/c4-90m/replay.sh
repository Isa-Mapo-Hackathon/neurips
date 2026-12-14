#!/usr/bin/env bash
# Offline score replay with one argument. Supply local weights/environments to repeat inference.
set -euo pipefail
if [[ $# != 1 && $# != 4 ]]; then
  echo "Usage: bash replay.sh NEW_OUTPUT [AUTHOR_CHECKOUT LC_PYTHON LC_WEIGHTS]" >&2
  exit 2
fi
pkg=$(cd "$(dirname "$0")" && pwd)
mkdir "$1"
out=$(cd "$1" && pwd)
if [[ $# == 4 ]]; then
  repo=$(cd "$2" && pwd)
  lc_python=$(cd "$(dirname "$3")" && pwd)/$(basename "$3")
  lc_weights=$(cd "$(dirname "$4")" && pwd)/$(basename "$4")
  py="$repo/.venv/bin/python"
else
  py=${PYTHON:-python3.12}
fi
cd "$pkg"
shasum -a 256 -c SHA256SUMS > "$out/hashes.log"
e="$pkg/evidence"
"$py" verify.py "$e/score_rows.json.gz" "$e/90M-manifest.json" "$e/full-predictions.json.gz" "$e/full-lcpfn.csv.gz" "$out/replayed"
cmp "$e/full-summary.json" "$out/replayed/summary.json"
cmp "$e/full-by_task.csv" "$out/replayed/by_task.csv"
if [[ $# == 4 ]]; then
  mkdir "$out/90M"
  cp "$e/90M-manifest.json" "$out/90M/manifest.json"
  cp "$e/control.json" "$e/score_rows.json.gz" "$out/"
  if [[ -n ${C4_ANCHOR_FILE:-} ]]; then
    cp "$C4_ANCHOR_FILE" "$out/90M-anchor.npy"
  elif [[ -f "$e/90M-anchor.npy.gz" ]]; then
    gzip -dc "$e/90M-anchor.npy.gz" > "$out/90M-anchor.npy"
  else
    echo "Set C4_ANCHOR_FILE to the reconstructed 90M .npy for predictor replay." >&2
    exit 2
  fi
  (cd "$out" && echo "794f4efbc72514fa31e5ff308dfa101b4a423316aacfe9bd25083ef1d8887db4  90M-anchor.npy" | shasum -a 256 -c -)
  "$py" alignment.py "$out" "$repo" > "$out/alignment.log"
  /usr/bin/time -lp "$py" evaluate.py "$out" "$repo" "$out/full" > "$out/neural.log" 2>&1
  /usr/bin/time -lp "$lc_python" run_lcpfn.py "$lc_weights" "$out/full/predictions.json" "$out/lc" > "$out/lcpfn.log" 2>&1
  "$py" verify.py "$out/score_rows.json.gz" "$out/90M/manifest.json" "$out/full/predictions.json" "$out/lc/predictions.csv" "$out/fresh"
  cmp <(gzip -dc "$e/full-predictions.json.gz") "$out/full/predictions.json"
  cmp <(gzip -dc "$e/full-lcpfn.csv.gz") "$out/lc/predictions.csv"
  cmp "$e/full-by_task.csv" "$out/fresh/by_task.csv"
  cmp "$e/full-summary.json" "$out/fresh/summary.json"
fi
