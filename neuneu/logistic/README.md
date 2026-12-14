# Logistic scaling laws using alternative validation losses

On 8,778 common C4 targets, seed-0 NeuNeu reduced mean absolute error by **21.9%** relative to a per-task Logistic fit using Pile validation loss. Logistic was more accurate at 90M and 150M. NeuNeu won the four larger sizes and 218 of 396 task–size pairs. The biggest difference occurred at 1B, where NeuNeu averaged 2.12 pp versus 4.20 pp.

**Scope.** This is a separate sensitivity study. [The paper](https://arxiv.org/pdf/2601.19831v3) uses WebOrganizer shard 141. The [public perplexity table](https://huggingface.co/datasets/allenai/DataDecide-ppl-results/tree/c4a9fa360a0c8351e71f3ede04dd165995fab68c) has 11 other validation sets. Exact 141 losses across training and evaluation or the authors’ matching predictions are still missing. The paper's full Figure 3a and its 44% reduction remain inconclusive.

## Matched MAE in percentage points

| C4 size | NeuNeu | Logistic, Pile | Logistic, mean of ten | LC-PFN |
|---|---:|---:|---:|---:|
| 90M | 1.922 | 1.597 | 1.757 | 3.603 |
| 150M | 1.824 | 1.631 | 1.743 | 3.231 |
| 300M | 2.056 | 2.267 | 2.380 | 3.195 |
| 530M | 1.939 | 2.687 | 2.662 | 3.143 |
| 750M | 1.739 | 2.473 | 2.536 | 3.059 |
| 1B | 2.120 | 4.196 | 3.860 | 2.924 |
| Equal sizes | **1.933** | **2.475** | **2.490** | **3.192** |

- Joined default-seed positive steps by pretraining mixture, model size and step. Fit each of 66 tasks using 4,160 accuracy–loss pairs from 24 non-C4 mixtures × six sizes. C4 never enters fitting. The original training inclusion manifest remains unknown.
- The primary input is natural log of Pile validation perplexity. The sensitivity input averages log perplexities equally across all ten validation sets excluding C4 English. The [authors’ code](https://github.com/michahu/neuneu/blob/e57a940682c4f8bccf0137ac41bde39a82dbb6d8/src/analysis/utils.py) then log-transforms each scalar loss and fits a bounded four-parameter sigmoid. Logistic receives the measured **future** validation loss at each target, an oracle advantage unavailable to the early forecasts.
- The authors’ solver converged in 130 of 132 fits. Both MMLU abstract algebra fits exceeded 10,000 evaluations. A shorter two-start least-squares retry also failed on Pile. For this task we used four L-BFGS-B starts with the same bounds and objective, selecting by training error alone. Dropping that task yields 1.906 vs 2.469 pp for NeuNeu and Pile Logistic. [Retry list](evidence/retries.json) uses indices 0 for Pile and 1 for mean of ten.
- Verified every original target against the [AI2 scores](https://huggingface.co/datasets/allenai/DataDecide-eval-results/tree/9919b5a0e61e57a85021263918fa82d6ceaee038). Dropped 300M steps 11,250 and 22,500 across all methods because validation losses were unavailable. The original context windows and predictions stayed fixed. We averaged absolute errors over future steps, tasks and sizes in that order. [Summary and pooled scores](evidence/summary.json) · [Task errors](evidence/task_mae.csv) · [Fitted parameters](evidence/fits.json).

## Reproduce

Run from the `neuneu/` directory. The release contains training keys and fitted predictions. The offline scorer checks the paired target keys and recomputes every score directly from those predictions. A fresh fit also verifies each forecast against the fitted equation and source losses. Use a temporary copy to keep the original results intact.

```sh
work=$(mktemp -d)
cp -R logistic/evidence "$work/check"
python3.12 logistic/score.py "$work/check" --predictions-only
diff -rq logistic/evidence "$work/check"
```

For a fresh fit, set R to the pinned [author environment](../submission/space/README.md) with PyArrow 21.0.0 and SciPy 1.16.1. The download is about 695 MB. Exact last digits can vary with numerical libraries.

```sh
export PYTHONPATH="$R:$PWD/c4-series"
export VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1
"$R/.venv/bin/python" logistic/compare.py "$work/cache" "$work/refit"
"$R/.venv/bin/python" logistic/score.py "$work/refit"
diff logistic/evidence/summary.json "$work/refit/summary.json"
diff logistic/evidence/task_mae.csv "$work/refit/task_mae.csv"
```

The derived tables contain Allen Institute for AI DataDecide-eval-results data under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). Keep the [attribution](../submission/open-artifact/README.md). The separate perplexity dataset card does not state a license. The two loss columns are omitted from each public CSV. The refit retrieves the inputs from AI2 and writes those columns locally. The [submission](../submission/space/README.md#logistic-sensitivity-study) reports aggregates and the [explainer](../submission/explainer/README.md) displays derived Pile Logistic predictions.
