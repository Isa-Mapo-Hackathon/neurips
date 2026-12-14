#!/bin/bash
set -euo pipefail
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONDONTWRITEBYTECODE=1
export PYTORCH_MPS_HIGH_WATERMARK_RATIO=0.95 PYTORCH_MPS_LOW_WATERMARK_RATIO=0.70
R="$PWD/inputs/author"; P="$R/.venv/bin/python"; L="$PWD/inputs/lc"
case "$1" in
prepare)
  mkdir logs fresh
  (cd space && shasum -a 256 -c SHA256SUMS) > logs/space-check.log
  (cd open-artifact && shasum -a 256 -c SHA256SUMS) > logs/data-check.log
  "$P" verify.py inputs
  for s in 90M 150M 300M 530M 750M 1B; do
    w="$PWD/fresh/$s"; mkdir "$w"
    ln -s "$PWD/inputs/align/$s/alignment.json" "$w/"
    ln -s "$PWD/inputs/small/shard" "$PWD/inputs/small/neox" "$w/"
    if [[ "$s" == 90M || "$s" == 300M ]]; then ln -s "$PWD/inputs/small/$s" "$w/$s"; else ln -s "$PWD/inputs/large/$s/$s" "$w/$s"; fi
  done
  ln -s "$PWD/inputs/align/300M/anchor.npy" fresh/300M/
  "$P" space/scripts/anchor.py fresh/300M "$R" 300M --device cpu > logs/control.log 2>&1
  cp fresh/300M/control.json fresh/
  echo "300M CPU control passed";;
anchors)
  for s in 90M 150M 530M 750M 1B; do
    w="$PWD/fresh/$s"
    cp fresh/control.json "$w/"
    echo "Reconstructing $s"
    if [[ "$s" == 90M ]]; then
      "$P" space/scripts/anchor90.py "$w" "$R" "$s" > logs/$s.log 2>&1
      ln -s 90M-anchor.npy "$w/anchor.npy"
    else
      "$P" space/scripts/anchor.py "$w" "$R" "$s" --device mps > logs/$s.log 2>&1
    fi
    shasum -a 256 "fresh/$s/anchor.npy"
  done
  "$P" verify.py anchors;;
predict)
  "$P" space/reproduce.py --repo "$R" --lc-python "$L/env/bin/python" --lc-weights "$L/model.pt" --cache fresh --out output 2>&1 | tee logs/forecast.log
  cmp output/paired.csv open-artifact/data/paired.csv
  "$P" open-artifact/score.py output/paired.csv open-artifact/schedule.json > logs/scored.log
  cmp logs/scored.log open-artifact/expected.json
  echo "Paired CSV and independent scores identical";;
logistic)
  export PYTHONPATH="$R:$PWD/space/scripts" VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1
  "$P" offline-fit.py inputs/parquet refit output/paired.csv > logs/fit.log 2>&1
  "$P" space/logistic/score.py refit output/paired.csv > logs/logistic.log
  "$P" verify.py results;;
esac
