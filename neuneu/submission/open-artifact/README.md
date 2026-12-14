---
pretty_name: Paired C4 accuracy forecasts for NeuNeu and LC-PFN
license: odc-by
language:
- en
size_categories:
- 1K<n<10K
tags:
- evaluation
- learning-curves
- arxiv:2601.19831
configs:
- config_name: default
  data_files:
  - split: test
    path: data/paired.csv
---
# Paired C4 accuracy forecasts

This evaluation dataset contains 8,910 held-out observations across six DataDecide C4 sizes and 66 tasks. Each row pairs two fixed predictors with the same observed accuracy. Use the file to compare methods by task, model size or forecast step. Treat the entire table as test data. Fitting a predictor on its targets would invalidate evaluation on this split.

| Column | Meaning |
|---|---|
| size | DataDecide pretraining model size, from 90M through 1B |
| task | Benchmark or subject identifier |
| anchor_step | Last observed pretraining step for both predictors |
| step | Held-out pretraining step |
| acc_raw | AI2 observed task accuracy, on the 0–1 scale |
| neuneu_median | Released NeuNeu seed-0 median forecast, in accuracy units |
| lcpfn_median | Released twelve-layer LC-PFN median forecast, in accuracy units |

The primary key is (size, task, step). Each step is strictly greater than its anchor. The schedule file contains all eligible positive steps, including the prefix. For N aligned steps the authors include indices zero through floor(0.2 × N) in the prefix. The remaining steps are evaluation targets. Only prefix accuracy entered either predictor. The seed called “default” in the LM records and the NeuNeu predictor seed 0 refer to different models.

## Use the dataset

From the dataset root, run the following with Python 3.12. The script checks key uniqueness, data types, task membership and complete held-out coverage, then outputs per-size MAE, task wins and both weighting schemes.

```sh
python3.12 score.py data/paired.csv schedule.json
```

For each task, compute 100 times the mean absolute difference between its forecast and observed accuracy. Average equally over 66 tasks at each size and then over six sizes. The equal-size values are 1.928471 pp for NeuNeu and 3.196479 pp for LC-PFN. Weighting each row equally gives 1.938734 pp and 3.185882 pp. The expected summary is in [expected.json](expected.json).

## Provenance and reuse

This database contains information from **Allen Institute for AI, DataDecide-eval-results**, made available under the Open Data Commons Attribution License. We selected C4, default seed, the six sizes, and the factual acc_raw observations having a matching positive public checkpoint step. We added independently generated forecasts, keys and held-out split information. The derivative database is offered under ODC-By 1.0. Keep this attribution and license notice when reusing it. AI2 describes the data as intended for research and education and links its Responsible Use Guidelines. The license covers database rights. Model weights, benchmark questions, training text, web documents and token arrays are outside this release. [Pinned AI2 dataset card](https://huggingface.co/datasets/allenai/DataDecide-eval-results/blob/9919b5a0e61e57a85021263918fa82d6ceaee038/README.md) · [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/) · [AI2 guidelines](https://allenai.org/responsible-use)

NeuNeu is by Michael Hu, Jane Pan, Ayush Rajesh Jhaveri, Nicholas Lourie and Kyunghyun Cho. The forecasts use their released fixed checkpoint and the publicly released LC-PFN weights. The observed 300M aligned scores agree exactly with the authors’ released accuracy arrays. Remaining model schedules were reconstructed from pinned public AI2 records. [NeuNeu paper](https://arxiv.org/abs/2601.19831v3) · [Pinned NeuNeu implementation](https://github.com/michahu/neuneu/tree/e57a940682c4f8bccf0137ac41bde39a82dbb6d8) · [LC-PFN implementation and release](https://github.com/automl/lcpfn)

The original complete C4 inclusion manifest and the paper’s LC-PFN version remain unverified. The public 750M accuracies end at step 26,250. C4 results from one NeuNeu seed cannot establish the five-seed uncertainty or generalization across other held-out families in Figure 3a.
