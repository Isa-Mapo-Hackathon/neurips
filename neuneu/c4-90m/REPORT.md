# DataDecide C4-90M

**On 66 tasks and 1,056 matched future checkpoints, NeuNeu achieved 1.921578 percentage points MAE and LC-PFN achieved 3.602850.** The difference was 1.681273 pp. NeuNeu had lower MAE on 59 tasks, LC-PFN on seven, with zero ties. Macro and pooled MAE agreed because every task had 16 targets. This adds a second C4 size to the previously verified C4-300M result. The other 16 language-model runs, four methods and neural seed uncertainty in Figure 3a remain open. [Per-task results](evidence/full-by_task.csv) · [Paper, Figure 3a](https://arxiv.org/html/2601.19831v3#S2.F3)

### Which steps and metric were scored?

The AI2 default-seed C4-90M model has 25 checkpoint branches. Each task has 22 public score records, including step 0. All 22 have matching revisions. Steps 5,000, 16,250 and 26,250 have model branches but no scores. The positive intersection contains 21 steps. Following the author's inclusive index rule, floor(0.2 × 21) = 4 gives five observations at 1,250, 2,500, 3,750, 6,250 and 7,500. The remaining 16 start at 8,750 and end at 29,901. All 66 tasks were eligible. The 90M alignment reconstructs the public default-revision/score intersection. An original per-run 90M inclusion manifest remains unavailable. On the 300M control, default model revisions exactly cover the author's 38 average-loss step IDs. [Score dataset revision](https://huggingface.co/datasets/allenai/DataDecide-eval-results/tree/9919b5a0e61e57a85021263918fa82d6ceaee038) · [90M step manifest](evidence/90M-manifest.json)

Across all 2,442 released 300M control scores (66 tasks × 37 steps including zero), AI2's `acc_raw` matched the author arrays exactly. The AI2 `primary_metric` differs on seven tasks by as much as 22.2 pp in an individual observation. The 90M evaluation uses `acc_raw` throughout. Four parquet footers and 14 candidate row groups were sufficient to extract the 3,894 applicable 90M/300M records. [Projected records](evidence/score_rows.json.gz) · [Source row groups](evidence/score_sources.json)

### How the shard-141 control was resolved

Two software defaults changed the result. First, the author's converter dispatches to the GPT-NeoX tokenizer for OLMo. Automatic punctuation/whitespace cleanup disagreed with the released boundaries on 81 of the first 498 documents, losing 241 words cumulatively. Disabling cleanup reproduced every boundary. Reaggregating the released raw losses then reproduced the first 256,000 word losses to a maximum absolute error of 0.00001526 nats (mean 0.000000019). [Pinned word conversion code](https://github.com/michahu/neuneu/blob/e57a940682c4f8bccf0137ac41bde39a82dbb6d8/scripts/convert_to_word_losses.py) · [Tokenizer revision](https://huggingface.co/EleutherAI/gpt-neox-20b/tree/c292233c833e336628618a88a648727eb3dff0a7)

Second, the installed `ai2-olmo==0.2.2` creates RMS normalization layers with epsilon 1e-5. The published 90M and 300M checkpoint configs specify 1e-6. The original 300M test using the library default missed some individual token losses by 3.0961 nats. Padding the batch to 1,024 tokens did not resolve it. Applying the checkpoint's epsilon to every RMS normalization layer reproduced the control to the errors below. This adjustment comes from the checkpoint configuration and uses no held-out fit. Both the unsuccessful and corrected controls are included. [300M model config](evidence/300M-config.json) · [Default-epsilon result](evidence/control-variable-length.json) · [Corrected result](evidence/control.json)

| 300M control at step 10,000 | Compared values | Mean absolute error | Largest absolute error |
|---|---:|---:|---:|
| Fresh token losses, nats | 3,330 finite and one matching NaN | 0.00003157 | 0.00010562 |
| Fresh word losses, nats | 2,055 | 0.00004649 | 0.00044632 |
| CNN input probabilities | 2,055 | 0.00000803 | 0.00019425 |

The reconstruction preserves an upstream indexing detail. The trainer truncates each document to 1,024 tokens, concatenates per-document next-token losses and retains the terminal zero or NaN produced by right padding. The converter indexes that flattened stream using ranges from the original shard boundaries. A long document therefore changes how later losses map to words. Applying the released procedure to the needed prefix required 624 LM documents (362,933 evaluated tokens) for 498 word-mapping documents. This produced 256,000 float32 word losses. Only the 90M context checkpoint at step 7,500 was needed. Both LM checkpoints were fetched by immutable revision and verified against safetensors SHA-256. [90M anchor revision](https://huggingface.co/allenai/DataDecide-c4-90M/tree/5e124c213f9268a87c67bf06cba09cb5798e097c) · [300M control revision](https://huggingface.co/allenai/DataDecide-c4-300M/tree/6c7c5c708d1bd74c26737da79bee9ca9f826536c)

### Forecast and independent checks

The local adapter calls the pinned author's `make_anchored_predictions` for the CNN, supplies its released seed-0 checkpoint, and checks that the 256,000-element anchor actually loaded. Future mean losses play no part in this CNN or in LC-PFN, so the adapter bypasses the stock CLI's average-loss file join. LC-PFN uses its public 12-layer weights, raw historical accuracy, and steps normalized by the maximum scheduled step. A separately implemented scorer joined both sets of forecasts directly to the original AI2 rows, verified finite quantiles, checked unique keys and coverage, and reproduced the author utility's per-task NeuNeu MAEs within 1e-11 pp. [Author evaluator](https://github.com/michahu/neuneu/blob/e57a940682c4f8bccf0137ac41bde39a82dbb6d8/src/analysis/eval_scaling_predictions.py) · [LC-PFN weights and package provenance](https://pypi.org/project/lcpfn/0.1.3/)

ARC-Easy passed the 16-target smoke test at 0.747261 pp MAE for NeuNeu and 1.171496 pp for LC-PFN. A separate model forward built directly from the raw score records and the anchor reproduced all five quantiles of the first query. At step 8,750 its median was 0.39263412 and the observed accuracy was 0.39436027. [First forecast](evidence/first.json)

| Local CPU stage | Wall seconds | Peak RSS bytes |
|---|---:|---:|
| Score extraction | 7.81 | 151,306,240 |
| 300M control download plus shard and tokenizer inputs | 34.82 | 31,309,824 |
| Corrected 300M forward and word control | 8.19 | 3,260,432,384 |
| 90M checkpoint download | 11.72 | 32,505,856 |
| 90M anchor generation with mapping check | 123.60 | 1,330,692,096 |
| ARC-Easy NeuNeu / LC-PFN smoke | 1.24 / 0.48 | 571,588,608 / 223,461,376 |
| 66-task NeuNeu / LC-PFN inference | 9.04 / 1.09 | 571,195,392 / 224,837,632 |

macOS `/usr/bin/time -lp` measured wall time and maximum resident set size per command. Download-process RSS does not estimate the memory required to load the model. All reported measurements used the local Apple M6 Mini with 16 GB RAM. Cloud spend was zero. [Timing logs](evidence/logs)

### Reproduce

From the extracted directory, verify the hashes, coverage and paired scores offline using Python 3.12. To regenerate predictions, supply the original pinned checkout with its verified 300M inputs and Python environment, the LC-PFN Python 3.9 environment and its verified weight file. The repository includes the score records and prediction rows. For predictor replay, set `C4_ANCHOR_FILE` to the absolute path of the 90M array produced by `from_public.sh` (90M-anchor.npy) or the six-size reconstruction (sources/90M/anchor.npy). Large model weights live separately. Use a fresh output path for each command.

```sh
PYTHON=python3.12 bash replay.sh ../score-replay
bash replay.sh ../predictor-replay "$R" "$LC_PYTHON" "$LC_WEIGHTS"
bash from_public.sh ../from-public "$R" "$LC_PYTHON" "$LC_WEIGHTS"
```

The third command rebuilds the score projection and anchor from the immutable public sources, runs the 300M control, then the 90M smoke and full evaluations. The two required base-model weight files total 1,984,018,784 bytes. Version lists, file fingerprints, raw-row group membership and per-task exclusions accompany the package. The separate predictor environments used torch 2.9.1 and 1.11.0 respectively. [Source acquisition](fetch.py) · [Score verification](verify.py)

For a new installation on macOS, `bash setup_mini.sh "$R"` builds the branch-pinned author environment using uv, Git LFS and selective release downloads. Create a separate CPython 3.9 environment for LC-PFN and install `evidence/lcpfn.requirements.txt`. Download the [released LC-PFN checkpoint](https://ml.informatik.uni-freiburg.de/research-artifacts/lcpfn/pfn_EPOCH1000_EMSIZE512_NLAYERS12_NBUCKETS1000.pt.gz), decompress it, and verify both SHA-256 entries in [lcpfn-model.sha256](evidence/lcpfn-model.sha256). The retained raw 90M anchor array SHA-256 is `794f4efbc72514fa31e5ff308dfa101b4a423316aacfe9bd25083ef1d8887db4`.
