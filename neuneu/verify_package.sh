#!/usr/bin/env bash
# Use Python 3.12 for exact replay. Rerun both predictors when all input paths are supplied.
set -euo pipefail
if [[ $# != 1 && $# != 4 ]]; then
  echo "Usage: PYTHON=python3.12 bash verify_package.sh NEW_OUTPUT [AUTHOR_CHECKOUT LC_PYTHON LC_WEIGHTS]" >&2
  exit 2
fi
package_dir=$(cd "$(dirname "$0")" && pwd)
mkdir "$1"
out=$(cd "$1" && pwd)
if [[ $# == 4 ]]; then
  repo=$(cd "$2" && pwd)
  python="$repo/.venv/bin/python"
  lc_python=$(cd "$(dirname "$3")" && pwd)/$(basename "$3")
  lc_weights=$(cd "$(dirname "$4")" && pwd)/$(basename "$4")
else
  python=${PYTHON:-python3.12}
fi
cd "$package_dir"
shasum -a 256 -c PACKAGE_SHA256SUMS > "$out/checksums.log"
"$python" compare.py evidence/full/predictions.json.gz evidence/lcpfn/predictions.csv.gz "$out/replay.csv" > "$out/replay.json"
cmp evidence/paired.csv "$out/replay.csv"
cmp evidence/paired.json "$out/replay.json"
if [[ $# == 4 ]]; then
  "$python" run_cpu.py "$repo" "$out/full"
  "$python" check_results.py "$repo" "$out/full" > "$out/input-check.log"
  cmp evidence/inputs.sha256.json "$out/full/inputs.sha256.json"
  pred="$out/full/DataDecide-c4-300M_predictions.json"
  /usr/bin/time -lp "$lc_python" run_lcpfn.py "$lc_weights" "$pred" "$out/lcpfn" > "$out/lcpfn.log" 2>&1
  cmp <(gzip -dc evidence/lcpfn/predictions.csv.gz) "$out/lcpfn/predictions.csv"
  "$python" - "$pred" <<'PY'
import gzip
import json
import sys
with gzip.open("evidence/full/predictions.json.gz", "rt") as original, open(sys.argv[1]) as replay:
    if json.load(original) != json.load(replay):
        raise SystemExit("Fresh NeuNeu prediction records differ from the archive")
PY
  "$python" compare.py "$pred" "$out/lcpfn/predictions.csv" "$out/fresh.csv" > "$out/fresh.json"
  cmp evidence/paired.csv "$out/fresh.csv"
  cmp evidence/paired.json "$out/fresh.json"
fi
cat "$out/replay.json"
