#!/usr/bin/env bash
# Repeat source-to-anchor generation with cached immutable LMs and bundled score evidence.
set -euo pipefail
if [[ $# != 3 ]]; then echo "Usage: bash rebuild_cached.sh NEW_OUTPUT ORIGINAL_RUN AUTHOR_CHECKOUT" >&2; exit 2; fi
mkdir "$1"
root=$(cd "$1" && pwd)
cache=$(cd "$2" && pwd)
repo=$(cd "$3" && pwd)
pkg=$(cd "$(dirname "$0")" && pwd)
py="$repo/.venv/bin/python"
cd "$pkg"
export PYTHONDONTWRITEBYTECODE=1
for name in shard neox 300M; do ln -s "$cache/$name" "$root/$name"; done
"$py" - "$cache" <<'PY'
import hashlib,json,sys
from pathlib import Path
cache=Path(sys.argv[1])
def check(path,expected):
    with path.open("rb") as f: actual=hashlib.file_digest(f,"sha256").hexdigest()
    assert expected==actual, path
e=Path("evidence")
for size in ["150M","530M","750M","1B"]:
    for name,obj in json.loads((e/size/"manifest.json").read_text())["files"].items():
        check(cache/size/size/name,obj["sha256"])
for name,obj in json.loads((e/"300M/manifest.json").read_text())["files"].items():
    folder=cache/"shard" if "/" in name else cache/"300M"
    check(folder/Path(name).name,obj["sha256"])
for name,obj in json.loads((e/"neox-manifest.json").read_text()).items():
    check(cache/"neox"/name,obj["sha256"])
PY
"$py" scores.py "$root"
cmp <(gzip -dc "$root/score_rows.json.gz") <(gzip -dc evidence/score_rows.json.gz)
/usr/bin/time -lp "$py" anchor.py "$root" "$repo" 300M --device mps > "$root/control.log" 2>&1
for size in 150M 530M 750M 1B; do
  work="$root/$size"
  mkdir "$work"
  ln -s "$cache/$size/$size" "$work/$size"
  for name in shard neox control.json score_rows.json.gz; do ln -s "$root/$name" "$work/$name"; done
  "$py" alignment.py "$work" "$repo" "$size" > "$work/alignment.log"
  cmp "$work/alignment.json" <(gzip -dc "evidence/$size/alignment.json.gz")
  if [[ $size != 150M ]]; then
    export PYTORCH_MPS_HIGH_WATERMARK_RATIO=0.95
    export PYTORCH_MPS_LOW_WATERMARK_RATIO=0.70
  fi
  /usr/bin/time -lp "$py" anchor.py "$work" "$repo" "$size" --device mps > "$work/anchor.log" 2>&1
  "$py" - "$work/anchor.npy" "$size" <<'PYHASH'
import hashlib, json, sys
from pathlib import Path
pins = json.loads(Path("../submission/space/scripts/fingerprints.json").read_text())
with Path(sys.argv[1]).open("rb") as f:
    assert hashlib.file_digest(f, "sha256").hexdigest() == pins[sys.argv[2]]["anchor_sha256"]
PYHASH
  echo "Exact raw-anchor replay for $size"
done
