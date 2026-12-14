#!/usr/bin/env bash
# Run sequentially in a new directory on an Apple Silicon Mac with sufficient disk.
set -euo pipefail
if [[ $# != 4 ]]; then echo "Usage: bash from_public.sh NEW_OUTPUT REPO LC_PYTHON LC_WEIGHTS" >&2; exit 2; fi
mkdir "$1"
root=$(cd "$1" && pwd)
repo=$(cd "$2" && pwd)
lc_python=$(cd "$(dirname "$3")" && pwd)/$(basename "$3")
lc_weights=$(cd "$(dirname "$4")" && pwd)/$(basename "$4")
pkg=$(cd "$(dirname "$0")" && pwd)
cd "$pkg"
export PYTHONDONTWRITEBYTECODE=1
py="$repo/.venv/bin/python"
"$py" fetch.py "$root" "$repo" 300M 10000
"$py" tokenizer.py "$root"
"$py" scores.py "$root"
"$py" inventory.py "$root" "$repo"
/usr/bin/time -lp "$py" anchor.py "$root" "$repo" 300M --device mps > "$root/control.log" 2>&1
for size in 150M 530M 750M 1B; do
  bash run_one.sh "$root" "$size" "$repo" "$lc_python" "$lc_weights"
  cmp "evidence/$size/full-by_task.csv" "$root/$size/verify-full/by_task.csv"
done
