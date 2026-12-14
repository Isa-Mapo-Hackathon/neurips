# NeuNeu Figure 3a · local reproduction

**Verdict for the full claim: inconclusive.** On DataDecide-C4-300M, the released seed-0 NeuNeu predictor achieved **2.027435 pp MAE**. The released LC-PFN achieved **3.219179 pp** on exactly the same 1,848 targets. NeuNeu reduced MAE by **1.191744 pp** (37.0% relative) and had lower MAE on 56 of 66 tasks. This measures one model size, one pretraining run and one NeuNeu seed. The overall 1.99 pp and the five-seed separation from NoLoss remain unverified. [Official task](https://huggingface.co/spaces/Neurips-2026-MLIntern-Repro/papers/blob/main/data/p/2601.19831.json) · [Paper v3, Figure 3a](https://arxiv.org/html/2601.19831v3#S2.F3) · [Pinned source](https://github.com/michahu/neuneu/tree/e57a940682c4f8bccf0137ac41bde39a82dbb6d8)

### Results and resource use

| Run on Local CPU | Tasks × targets | MAE (percentage points) | Wall time | Peak RSS (bytes) |
|---|---:|---:|---:|---:|
| NeuNeu smoke, ARC-Easy | 1 × 28 | 1.523378 | 2.223 s | 575,029,248 |
| NeuNeu, seed 0 | 66 × 28 | 2.027435 | 55.066 s | 575,438,848 |
| LC-PFN, released default 12-layer model | 66 × 28 | 3.219179 | 1.02 s | 224,231,424 |

Smoke startup to first task took 1.2931 s, evaluation through saving the result took 0.7973 s, and shutdown took about 0.133 s. Counting fixed overhead once projected 54.05 s for 66 tasks. The actual full-subset run took 55.07 s with zero swaps reported by macOS time. LC-PFN predicts a task's entire query vector in one call; the stock NeuNeu evaluator prepares inputs and predicts separately for each target. Times describe these implementations with inputs already local.

**Manual check.** On ARC-Easy, intersecting raw accuracy and loss step IDs and dropping step 0 gave 36 positive aligned steps. The author code uses inclusive index floor(36 × 0.2) = 7. It saw 8 observations through step 10,000 and forecast 28 (77.78%) from 11,250 to the end. Every task had the same alignment. We independently built the eight historical accuracy inputs, eight unit gaps for the first query, and the first 256,000 anchor probabilities from shard 141. Calling the model's forward method reproduced all five quantiles within 1e-6. The first median was 0.4773071706; the raw target was 0.4747474747, for a 0.2559696 pp absolute error.

**Scoring check.** For each task we matched the saved step IDs, actuals and losses back to the raw arrays, checked all five predicted quantiles for finiteness, then recomputed every absolute median error. All 66 per-task MAEs matched the evaluator at tolerance 1e-12 in fractional accuracy. Equal-task macro and pooled micro MAE both round to 2.027435 pp because the denominators are identical. No task was excluded. A separate standard-library scorer joined LC-PFN rows to NeuNeu by task and step, requiring exact truth equality, unique keys and full coverage. Appendix A.1 specifies normalizing steps by the maximum training step; we supplied that schedule and only the first eight accuracies to LC-PFN, with identity accuracy normalization and its five default study quantile levels. The paper does not pin its LC-PFN package release; this comparison uses 0.1.3.

### Coverage audit

Figure 3a covers four evaluation groups. A fifth plotted panel aggregates across them. The paper's withheld-downstream-task experiment is in Figure 5a and is outside this claim. The seed in a DataDecide run identifies the language model training run. The five seeds behind an error bar identify five separately trained predictors. [Evaluation definitions](https://arxiv.org/html/2601.19831v3#S2.SS4) · [Figure image with bar labels](https://arxiv.org/html/2601.19831v3/figures/mae_comparison_1x5.png)

| Held-out group | Paper configurations | Author full.sh on pinned commit | Inputs recovered or available | Matched coverage measured |
|---|---|---|---|---|
| C4, LM default/seed 0 | 90M, 150M, 300M, 530M, 750M, 1B | Six sizes | Bundled 300M accuracy arrays and shard-141 losses. 38 step directories, 37 accuracy columns, 36 positive aligned steps. Input manifest hashes all 66 task arrays, average loss, anchor word losses and seed-0 weights. | 300M only; NeuNeu and LC-PFN |
| DCLM-Baseline, LM seed 2 | Same six sizes | Five sizes, omits 1B | AI2 publishes DataDecide scores/LM weights. The matching processed loss trajectories and the authors' joined test files are absent from this checkout. | None |
| Pythia | 70M, 1.4B, 2.8B, 6.9B, 12B | Four sizes, omits 12B | Upstream index lists 27 zero-shot accuracy files for each required size. The collector maps 61 task names; flags HellaSwag, BoolQ, CSQA, SocialIQA and OpenBookQA as missing. One small zero-shot source was retrieved and fingerprinted. Corresponding shard-141 loss arrays are missing. | None |
| OLMo-Hybrid | 7B | Absent | Public LM checkpoint branches exist. The matching checkpoints, per-task accuracy series and word/average losses used for the figure have not been identified as a complete processed release. | None |

The 300M fixed-context evaluation needs just the step-10,000 word-loss payload. We verified all 69 required LFS objects against their pinned SHA-256 and size, 251,446,372 bytes total. Unused step payloads remain LFS pointers. For Pythia, the manifest records the upstream revision, available steps and a representative source hash. Public raw checkpoints or correctness scores alone do not supply the model-specific WebOrganizer losses. [DataDecide task results](https://huggingface.co/datasets/allenai/DataDecide-eval-results) · [Pythia collector](https://github.com/michahu/neuneu/blob/e57a940682c4f8bccf0137ac41bde39a82dbb6d8/scripts/collect_pythia_evals.py) · [OLMo-Hybrid release](https://huggingface.co/allenai/Olmo-Hybrid-7B)

| Predictor | Paper overall | Paper C4 group | Measured 300M | Blocker for remaining cells |
|---|---:|---:|---:|---|
| NeuNeu | 1.99 | 1.92 | 2.027435 | Single released predictor; other four seeds and remaining LM inputs needed |
| LC-PFN | 3.70 | 3.29 | 3.219179 | Remaining matched LM trajectories and exact publication-version provenance |
| NoLoss | 2.11 | 1.98 | — | No released predictor weights; requires training or recovering five seeds |
| Average | 2.18 | 2.03 | — | No released predictor weights; requires five seeds and historical mean probabilities |
| Logistic | 3.56 | 2.29 | — | Missing per-task training pairs of aligned accuracy and shard-141 mean loss, or published fitted parameters |
| BNSL | 3.94 | 2.45 | — | Missing training pairs and progress normalization; no pinned fit implementation in author checkout |

All numeric columns are pp. The C4 panel aggregates multiple model sizes and the neural methods across seeds. Neither paper column is a matched single-size, single-seed target. Baselines trained on held-out C4 points would leak target information. The pinned Logistic CLI evaluates **all** aligned checkpoints by default. To match Figure 3a's task, fit on training trajectories, give it the permissible oracle average losses, and join predictions to the same held-out suffix before scoring. The pinned plot code averages absolute errors per task and then task MAEs per model; one cannot reconstruct the paper's overall bar by simply averaging the four printed group bars. The full run script defaults to delta and seed 0, and does not schedule all paper configurations. The upstream main predictor training set comprises 144 configurations (six sizes × 24 mixtures). No held-out task was used to fit a baseline here. [Evaluation script](https://github.com/michahu/neuneu/blob/e57a940682c4f8bccf0137ac41bde39a82dbb6d8/src/analysis/eval_scaling_predictions.py) · [Evaluation launcher](https://github.com/michahu/neuneu/blob/e57a940682c4f8bccf0137ac41bde39a82dbb6d8/scripts/eval/full.sh)

### Costs and next decision

Observed cloud charges and credits spent were zero. Electricity was unmetered; its estimated cost would be average watts × wall hours × local price per kWh / 1,000. The next useful inputs are the authors' processed loss caches, exact evaluation step/task lists, fitted baseline parameters and multi-seed predictor weights. Without them, generating word losses across many LM checkpoints is a separate forward-inference workload, especially for 12B and hybrid models. Its duration and total cost are unknown. Seed variability and non-overlap of ±2σ cannot be inferred from this one seed.

For planning only, December 12 public Modal rates assuming one GPU, two physical CPU cores and 16 GiB RAM imply roughly $0.96/h for L4, $2.21/h for L40S or $5.21/h for H200. The paper's approximate two L40S GPU-hours correspond to about $4.43 under that assumption; **if** required separately for all 15 method/seed runs, 30 hours would cost about $66.39 before losses, transfers, storage or retries. The paper leaves that timing scope ambiguous. These are gross scenarios independent of credit balances. Lor's corresponding hardware and agent rates are unverified; no quote or job was requested. [Modal pricing](https://modal.com/pricing) · [Paper compute appendix](https://arxiv.org/html/2601.19831v3#A1)

### Reproduce and inspect

The compact evidence directory contains the complete prediction records (compressed), raw evaluator logs and task results, timings, package versions, input hashes, and the paired 66-task comparison. Measurements used Apple M6, 16 GB RAM, git-lfs 3.8.1, uv 0.13.14, CPython 3.12.16 and torch 2.9.1 for NeuNeu. LC-PFN ran in a separate Python 3.9.6 environment with torch 1.11.0 and NumPy 1.26.4.

From this report's directory, independently regenerate the paired MAE table from the archived predictions with Python 3.12. Use a new output filename.

```sh
python3.12 compare.py evidence/full/predictions.json.gz evidence/lcpfn/predictions.csv.gz paired-recheck.csv
(cd evidence && shasum -a 256 -c SHA256SUMS)
```

For a new macOS run, use an existing verified checkout or run `bash setup_mini.sh "$R"` with a fresh path and Git LFS, uv and Python 3.12 available. This creates a separate envspec directory to reconcile the upstream lockfile's virtual-project name, retaining all upstream dependency pins. The run scripts refuse to replace an existing output directory.

```sh
R=${R:?Set R to the absolute path of the pinned author checkout}
OUT=$(mktemp -d "${TMPDIR:-/tmp}/neuneu-run.XXXXXXXX")
for STAGE in smoke full; do
  if [ "$STAGE" = smoke ]; then set -- --smoke; else set --; fi
  python3 run_cpu.py "$R" "$OUT/$STAGE" "$@"
  "$R/.venv/bin/python" check_results.py "$R" "$OUT/$STAGE" "$@"
done
```

To run the pinned LC-PFN release, fetch only the default 12-layer weight, check its fingerprints and reuse the same split. Its legacy torch dependency requires a separate interpreter.

```sh
uv venv --python 3.9 "$OUT/lc-env"
uv pip install --python "$OUT/lc-env/bin/python" -r evidence/lcpfn.requirements.txt
curl -fLsS https://ml.informatik.uni-freiburg.de/research-artifacts/lcpfn/pfn_EPOCH1000_EMSIZE512_NLAYERS12_NBUCKETS1000.pt.gz -o "$OUT/model.pt.gz"
gzip -dc "$OUT/model.pt.gz" > "$OUT/model.pt"
(cd "$OUT" && shasum -a 256 -c -) < evidence/lcpfn/model.sha256
PRED="$OUT/full/DataDecide-c4-300M_predictions.json"
/usr/bin/time -lp "$OUT/lc-env/bin/python" run_lcpfn.py "$OUT/model.pt" "$PRED" "$OUT/lc-eval"
"$R/.venv/bin/python" compare.py "$PRED" "$OUT/lc-eval/predictions.csv" "$OUT/paired.csv"
```

### Release search and package verification

[ASSETS.md](ASSETS.md) records the supplemental-asset search, minimum inputs for each next comparison, and compute estimates. After extracting the archive, run the following from its `neuneu` directory with a new output path. The first command verifies all payload hashes and regenerates the paired table and summary offline. The second additionally repeats both predictors from the original inputs on macOS and compares every prediction and both scores with the archived evidence.

```sh
PYTHON=python3.12 bash verify_package.sh ../score-replay
bash verify_package.sh ../inference-replay "$R" "$LC_PYTHON" "$LC_WEIGHTS"
```

Set `R` to the pinned author checkout, `LC_PYTHON` to the separate LC-PFN environment's Python executable and `LC_WEIGHTS` to the released uncompressed twelve-layer weight file.
