#!/bin/bash
set -euo pipefail
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONDONTWRITEBYTECODE=1
export PYTORCH_MPS_HIGH_WATERMARK_RATIO=0.95 PYTORCH_MPS_LOW_WATERMARK_RATIO=0.70
R="$PWD/inputs/author"; P="$R/.venv/bin/python"
for s in 150M 530M 750M 1B; do
  w="$PWD/fresh/$s"
  test ! -e "$w/anchor.npy"
  cp fresh/control.json "$w/"
  echo "Reconstructing $s"
  "$P" -u space/scripts/anchor.py "$w" "$R" "$s" --device mps > "logs/metal-$s.log" 2>&1
  shasum -a 256 "fresh/$s/anchor.npy"
done
"$P" verify.py anchors
