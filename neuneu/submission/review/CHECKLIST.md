# Reproduction checks

Paper **2601.19831** evaluates held-out accuracy forecasts over the final 80% of each aligned trajectory. This release covers six C4 sizes, one fixed NeuNeu predictor and LC-PFN. Its full-figure verdict is **Inconclusive**. [Official task](https://huggingface.co/spaces/Neurips-2026-MLIntern-Repro/papers/resolve/7f8d16cd29c94c37103bc2b27519541e60d62792/data/p/2601.19831.json)

[Public links and local verification](ENTRY.md)

## Completed locally

- [x] Prepared a static Space and a separate paired-results dataset with a card, schema, source attribution and reuse instructions.
- [x] Verified the updated Space and the unchanged Open Artifact dataset. The Logistic refit regenerated all evidence byte for byte. Their unpacked contents are in [space](../space/README.md) and [open-artifact](../open-artifact/README.md).
- [x] Verified 8,910 unique held-out rows, six per-size results, two aggregate weighting schemes, and the 337/396 task–size wins.
- [x] Tested fresh extraction with both predictors on CPU. A subsequent dedicated Codex rerun verified the weights and regenerated every paired row. Downloads, anchor generation and environment installation were separate from this timed rerun. [Run receipt](rerun-metrics.json)
- [x] Rendered the chart and table at 390 and 1,280 pixels and tested keyboard navigation. Loaded the dataset locally as a single test split with seven columns. [Browser checks](browser.json) · [Dataset load](dataset-load.json)
- [x] Included saved process output for two failed 300M preprocessing controls and a subsequent successful correction. Saved process logs and native session exports serve different purposes. Some historical interactive commands have no full saved output. [Run index](../space/logs/index.html) · [Trace audit](TRACE-AUDIT.md)

- [x] Added the matched 8,778-target Logistic study and its replay scripts to the Space. The separate explainer scores the same 8,778 targets.

- [x] Audited the expanded session, recovered both historical failure groups and verified all 170 linked logs against the Space manifest. The raw session stays private.
