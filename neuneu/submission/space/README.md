---
title: Forecasting C4 accuracy
emoji: 📈
colorFrom: green
colorTo: yellow
sdk: static
app_file: index.html
datasets:
- MapoTofu9/neuneu-c4-results
- MapoTofu9/neuneu-c4-trace
tags:
- reproducibility
- learning-curves
- arxiv:2601.19831
---
# Forecasting C4 accuracy from early checkpoints

[Best Explainer reflection](#best-explainer-reflection) · [Compare two tasks](https://mapotofu9-neuneu-c4.static.hf.space/challenge.html) · [Make a forecast](https://mapotofu9-neuneu-c4.static.hf.space/challenge.html#forecast) · [Results dataset](https://huggingface.co/datasets/MapoTofu9/neuneu-c4-results) · [Redacted replay trace](https://huggingface.co/datasets/MapoTofu9/neuneu-c4-trace) · [GitHub](https://github.com/Isa-Mapo-Hackathon/neurips/tree/main/neuneu)

**Full Figure 3a verdict — Inconclusive.** The released seed-0 NeuNeu predictor had lower mean absolute error than LC-PFN at each of six observable C4 sizes. This covers one held-out family and one predictor seed. The original claim also covers unseen seeds and architectures, five training seeds for neural predictors, Logistic, BNSL, NoLoss and Average. We did not establish the overall ranking or the separation of the ±2σ intervals.

## Best Explainer reflection

When we first tried to pick a paper from the list, we asked our agent to recommend several papers based on our experiences and interests. Neural Neural Scaling Laws was one of the papers that our agent recommended. We were particularly interested in its unique perspective on LLM scaling. The paper wasn't focusing on improving performance, instead it is searching for a better way to predict the performance when the model is scaling up.

We initially thought the paper presented a model predicting performance when model parameter is increasing, but it turns out it is able to predict across model sizes and training steps.

During the reproduction, we have several interesting findings. First NeuNeu wins even when Logistic knows the future. Logistic receives measured validation losses from future checkpoints. NeuNeu only has early training information. NeuNeu still has lower error rate given the disadvantages. Second, the results show that NeuNeu does better when model size is bigger, it starts to win over Logistic starting around 300M model size. Third, nearly identical early scores can lead to very different futures.

At training step 10,000, the same model’s scores on HellaSwag and Formal Logic both round to 31.75%. In our explainer, we first ask readers to guess which task will have higher average accuracy over the next 28 checkpoints. When we reveal the results, readers can see how difficult it is to predict future performance from current accuracy alone.

Our biggest limitation of reproducing was data availability. We take C4 as our evaluation dataset and it doesn't cover all the cases in paper. Although our results show that NeuNeu has a mean absolute prediction error of around 1.93 percentage points, we cannot fully verify the original claim because we didn't cover more datasets or using more seeds to run the tests. This experience taught us that there is a difference between reproducing a number and validating a scientific claim.

**[Try the interactive explainer](https://mapotofu9-neuneu-c4.static.hf.space/challenge.html).** Draw your own forecast on any of 396 curves. Switch the loss input after the reveal to see how it changes the Logistic forecast. The word-loss demo uses an invented sentence and synthetic values to illustrate what averaging can hide.

## Three methods on the same 8,778 targets

The [main chart](https://mapotofu9-neuneu-c4.static.hf.space/#comparison) shows mean absolute forecast error in percentage points. NeuNeu scored **1.9332**, Logistic with Pile loss **2.4752** and LC-PFN **3.1924**. Select the ten-set average to see the alternative Logistic fit at **2.4896**. The two 300M steps without validation losses are excluded across methods. Logistic uses measured future validation losses as inputs. Neither variant uses the paper’s exact loss source. [Method and refit](#logistic-sensitivity-study)

## Original comparison on 8,910 targets

| Metric in accuracy percentage points | Paper, full Figure 3a | Paper, C4 panel | Measured, six C4 sizes |
|---|---:|---:|---:|
| NeuNeu median forecast MAE | 1.99 | 1.92 | 1.928471 |
| LC-PFN median forecast MAE | 3.70 | 3.29 | 3.196479 |
| Logistic, WebOrganizer | 3.56 | 2.29 | Exact losses unavailable. See [alternative inputs](#logistic-sensitivity-study) |
| BNSL / NoLoss | 3.94 / 2.11 | — | Unmeasured |
| Average ablation | Included | — | Unmeasured |

Over 8,910 paired targets, NeuNeu won 337 of 396 task–size pairs, LC-PFN won 59 and there were zero ties. The two-method comparison weights each size equally after averaging across its 66 tasks. A target-weighted calculation gives 1.938734 and 3.185882 pp. The C4 panel aggregates several predictor seeds. Exact author inclusion lists and their LC-PFN release remain unverified. [Coverage and original scores](https://mapotofu9-neuneu-c4.static.hf.space/#paired) · [Measured and reported results](results.json) · [Paper, Figure 3a](https://arxiv.org/html/2601.19831v3#S2.F3) · [Official task](https://huggingface.co/spaces/Neurips-2026-MLIntern-Repro/papers/resolve/main/data/p/2601.19831.json)

## Inputs and split

Select C4 default-pretraining-seed records, metric acc_raw, and intersect their positive steps with immutable default-seed model revisions. The final observed index is floor(0.2 × N), counted from zero. Forecast every later eligible step from that fixed anchor. When a model revision lacks a task score it cannot contribute a target. For 750M, 30 late revisions have no public scores. All 66 tasks remain present at each size. [Step grids and task names](schedule.json) · [Score release](https://huggingface.co/datasets/allenai/DataDecide-eval-results/tree/9919b5a0e61e57a85021263918fa82d6ceaee038)

The 300M setting uses the authors’ word-loss array. For the other five sizes, reconstruct the first 256,000 shard-141 word losses at the last observed checkpoint using the actual LM normalization epsilon, original terminal masks and whitespace mapping. The original 90M anchor used CPU. Four larger reconstructed anchors used Apple MPS. Both predictors used CPU. For NeuNeu, pass only observed accuracies to the anchored evaluator, together with the checkpoint steps and word probabilities. For LC-PFN, normalize the numeric step schedule by its maximum and supply only the prefix observations as labels. Each method returns a median for every future step. No fitting uses held-out targets. [Pinned author checkout](https://github.com/michahu/neuneu/tree/e57a940682c4f8bccf0137ac41bde39a82dbb6d8) · [LC-PFN](https://github.com/automl/lcpfn)

## Logistic sensitivity study

NeuNeu averaged **1.9332 pp** versus **2.4752 pp** for Logistic with Pile loss, **2.4896 pp** for Logistic with ten validation sets and **3.1924 pp** for LC-PFN. NeuNeu won 218 of 396 task–size pairs against Pile Logistic. The 21.9% relative reduction concerns C4 with substitute inputs. The paper's full comparison remains inconclusive.

For each of 66 tasks we joined default-seed positive training steps across six sizes and 24 non-C4 mixtures, giving 4,160 checkpoints. The author's four-parameter sigmoid maps log loss to accuracy. We supplied the natural log of the [published Pile perplexity](https://huggingface.co/datasets/allenai/DataDecide-ppl-results/tree/c4a9fa360a0c8351e71f3ede04dd165995fab68c) or the mean of log perplexities over all ten non-C4 sets. Logistic receives **measured future losses**. The paper used WebOrganizer shard 141. The training manifest and exact losses are unavailable.

The original solver converged on 130 of 132 fits. Both abstract algebra fits required bounded L-BFGS-B with four initializations selected by training error. Omitting that task gives 1.9062 pp for NeuNeu and 2.4686 pp for Pile Logistic. We kept the original forecast horizon and removed the two missing 300M steps (11,250 and 22,500) for all methods, leaving 8,778 common targets. We averaged over steps, tasks and sizes in turn.

After the primary run below, use its paired CSV or the Open Artifact CSV. From the Space root, with R pointing to the author checkout, run the following. The fit downloads about 695 MB of pinned public inputs. The separate scorer recalculates the sigmoid and errors without network access.

```sh
export PYTHONPATH="$R:$PWD/scripts" VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1
work=$(mktemp -d)
paired=../new-c4-run/paired.csv
"$R/.venv/bin/python" logistic/compare.py "$work/cache" "$work/output" "$paired"
python3.12 logistic/score.py "$work/output" "$paired"
```

[Source hashes](logistic/sources.json) · [Fitting log](logs/logistic-fit.log) · [Independent scoring](logs/logistic-score.log) · [Machine-readable comparison](results.json)

## Reproduce the experiment

Use an Apple Silicon Mac with at least the measured 16 GiB unified memory. Allow 25 GiB free for model files, dependencies and intermediates. Run commands from the Space root. Install Git LFS, uv and CPython 3.12.16 and 3.9.6. Set R to a fresh author checkout path, LC_ENV to a fresh legacy environment path and LC_ASSETS to a fresh weights directory. Use absolute paths for these shell variables. The scripts download only public inputs. The main script creates a new output directory and refuses to overwrite one.

```sh
bash environment/setup_mini.sh "$R"
uv pip install --python "$R/.venv/bin/python" -r environment/neuneu.requirements.txt
uv venv --python 3.9.6 "$LC_ENV"
uv pip install --python "$LC_ENV/bin/python" -r environment/lcpfn.requirements.txt
mkdir "$LC_ASSETS"
curl -fLsS 'https://ml.informatik.uni-freiburg.de/research-artifacts/lcpfn/pfn_EPOCH1000_EMSIZE512_NLAYERS12_NBUCKETS1000.pt.gz' -o "$LC_ASSETS/model.pt.gz"
gzip -dc "$LC_ASSETS/model.pt.gz" > "$LC_ASSETS/model.pt"
(cd "$LC_ASSETS" && shasum -a 256 -c -) < environment/lcpfn-model.sha256
```

One end-to-end command runs public input acquisition, the 300M preprocessing control, reconstruction, real inference for all six sizes and independent paired scoring. The default uses MPS for the four larger reconstructed anchors. Set `--anchor-device cpu` to run those forwards on CPU. Different hardware can change last-bit numerical values. See the measured output before diagnosing a strict reference comparison failure.

```sh
"$R/.venv/bin/python" reproduce.py --repo "$R" --lc-python "$LC_ENV/bin/python" --lc-weights "$LC_ASSETS/model.pt" --out ../new-c4-run
```

Allow approximately 20–35 minutes on a comparable Mini with the original MPS configuration and similar download bandwidth, excluding environment installation. This is an estimate from timed stages. Four large anchor reconstructions took 71–283 seconds each and 90M took 124 seconds. Largest measured macOS footprint for a single reconstruction was 11.60 GB. The experiment incurred zero billed compute charges. Electricity was unmetered.

### Replay and scoring

For offline **real predictor inference**, append `--cache /path/to/verified-inputs` to the command above. The cache must contain a passing control.json, plus alignment.json and anchor.npy under one directory per size. SHA-256 fingerprints of every alignment and anchor are validated before inference. New run files include six sets of prediction files, stage logs, hash comparisons, paired.csv and measured.json. Anchors contain corpus-derived data and are not distributed here. The full public path regenerates them.

For **scoring saved forecasts only**, use the companion Open Artifact dataset’s command `python3.12 score.py data/paired.csv schedule.json`. This requires the standard library and no models.

## Environment and validation

The measured system used macOS 27.0 build 26A425, arm64 Apple M6, 16 GiB, Git LFS 3.8.1 and uv 0.13.14. NeuNeu used Python 3.12.16, torch 2.9.1, transformers 4.39.3 and ai2-olmo 0.2.2. LC-PFN used Python 3.9.6, torch 1.11.0 and lcpfn 0.1.3. Preserve the separate environments. The setup script compensates for the upstream virtual-project name in its locked specification. The lock and exact installed version lists appear in [the NeuNeu environment](environment/neuneu.requirements.txt), [upstream uv.lock](environment/uv.lock) and [the LC-PFN environment](environment/lcpfn.requirements.txt).

A fresh extraction on the Mini reran both predictors at all six sizes using verified cached anchors and schedules. It took 119.29 seconds with peak RSS of 573,489,152 bytes. All 8,910 CSV rows matched the archived experiment exactly, SHA-256 `d1de8f83a0f16c301178ba8c206b63b5c7be8cc959ba5ded05ad7d7ed70856df`. A second check rebuilt the six schedules from stored AI2 score projections and compared the full accuracy arrays. The original 300M control matched all 2,442 published accuracy records. A new CPU check passed the preprocessing control. Its 2,055 encoder probabilities differed from the released values by 0.00000803 on average and 0.00019425 at most. Prior runs separately rebuilt the five derived anchors; a fresh network download of every raw input and installation of both environments were outside this validation. [Stage output and failures](logs/index.html)

This report uses AI2’s DataDecide evaluation database under ODC-By 1.0. The [results dataset card](https://huggingface.co/datasets/MapoTofu9/neuneu-c4-results) describes the derivative and attribution. The release contains original evaluation scripts, numerical results and privacy-screened process output. Raw web text and model weights are obtained from their respective publishers. [AI2 dataset card](https://huggingface.co/datasets/allenai/DataDecide-eval-results/blob/9919b5a0e61e57a85021263918fa82d6ceaee038/README.md) · [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/)

## Dedicated replay and log coverage

The [replay helpers](trace-replay/README.md) document the offline session. We started with pinned LM weights, shard inputs, prealigned score schedules, public evaluation tables and installed environments. We checked the released 300M control, rebuilt the other five anchors, and compared all six digests. After the isolated Metal attempt failed, four larger reconstructions ran on the same host outside the session. The session independently verified their outputs. The [run index](logs/index.html) includes the process logs, failures and retries.

The session covers a replay of the experiment. The original development conversations, environment setup and input downloads are outside its scope. Some early interactive output was never saved. We cannot certify a full historical record.

In the process logs, placeholders such as $AUTHOR, $EXPERIMENT, $PYTHON, $REPLAY and $REPO replace local paths. The source files and aggregate scores can be verified against [the checksum manifest](SHA256SUMS).
