# Neural Neural Scaling Laws · C4 reproduction

[Live report](https://huggingface.co/spaces/MapoTofu9/neuneu-c4) · [Best Explainer reflection](submission/space/personal-takeaway.md) · [Compare two tasks](https://mapotofu9-neuneu-c4.static.hf.space/challenge.html) · [Make a forecast](https://mapotofu9-neuneu-c4.static.hf.space/challenge.html#forecast) · [Results dataset](https://huggingface.co/datasets/MapoTofu9/neuneu-c4-results) · [Redacted replay trace](https://huggingface.co/datasets/MapoTofu9/neuneu-c4-trace)

How accurately can early training data predict a language model’s accuracy later in training? We compared NeuNeu, Logistic and LC-PFN across the same six C4 sizes and 66 tasks. The interactive explainer begins with two tests where the same model gets the same rounded score. Choose what happens next, then draw your own forecast and compare it with all three methods.

## Three methods on 8,778 shared targets

The main chart compares forecasts for the same tasks and steps. Mean absolute error was **1.933 pp for NeuNeu**, **2.475 pp for Logistic with Pile loss** and **3.192 pp for LC-PFN**. Logistic used measured future validation loss. Switching to the mean loss over ten validation sets gives 2.490 pp. The paper’s WebOrganizer losses are unavailable. [Logistic method and refit](logistic/README.md) · [Forecasts](logistic/evidence/predictions.csv)

The 300M run lacks validation losses at steps 11,250 and 22,500. We excluded those steps for all three methods. The original two-method comparison below includes them.

Run the commands in this guide from the `neuneu/` directory. From the repository root, run `cd neuneu` first.

[Play the offline C4 prediction challenge](submission/explainer/index.html) · [Explainer notes](submission/explainer/README.md)

Open the local HTML in a browser. The Space and offline editions embed the data, styles and controls from one template. Rebuild both from this directory with `python3 submission/build_explainer.py`. With Playwright Chromium installed, run `uv run --with playwright==1.58.0 tests/check_explainer.py`.

## Original comparison on 8,910 paired targets

On six DataDecide C4 sizes, the released seed-0 NeuNeu predictor reached **1.928471** percentage points MAE and LC-PFN reached **3.196479**. Each of the 66 tasks received equal weight within each size, and each size received equal weight overall. NeuNeu had lower MAE in 337 of 396 task–size pairs, with zero ties. Both predictors forecast the same 8,910 held-out observations. The paper reports 1.92 and 3.29 pp for its C4 panel and 1.99 and 3.70 pp overall. **The full Figure 3a verdict remains inconclusive.** Other held-out families, four comparison methods and the five-seed uncertainty remain outstanding. [Six-size report](c4-series/REPORT.md) · [Machine-readable results](submission/space/results.json) · [Paper](https://arxiv.org/abs/2601.19831v3)

| Files | Contents |
|---|---|
| [HF Space](submission/space/README.md) · [local HTML](submission/space/index.html) | Static report, chart, exact versions, end-to-end reconstruction script and original process logs |
| [Open Artifact](submission/open-artifact/README.md) · [paired CSV](submission/open-artifact/data/paired.csv) | Held-out predictions, observed accuracy, step grids, independent scorer and ODC-By attribution |
| [Original 300M control](c4-300m/REPORT.md) · [release audit](c4-300m/ASSETS.md) | Smoke test, author evaluator, matched LC-PFN run and original public-asset inventory |
| [90M reconstruction](c4-90m/REPORT.md) · [four additional sizes](c4-series/METHOD.md) | Checkpoint alignment, preprocessing controls, quantile forecasts, per-task scores and timings |
| [Verification checklist](submission/review/CHECKLIST.md) · [trace audit](submission/review/TRACE-AUDIT.md) | Validation receipts, rerun scope, public release links and trace limitations |

### Reproduce the numbers offline

Run the following from the `neuneu/` directory with Python 3.12. The first command scores the cached predictions. The second checks the file manifests, joins the original forecasts for all six sizes, validates the 8,910 row keys and checks the per-size results.

```sh
python3.12 submission/open-artifact/score.py submission/open-artifact/data/paired.csv submission/open-artifact/schedule.json
python3.12 tests/test_reproduction.py
```

### Run both predictors

The [Space instructions](submission/space/README.md) give the public-input URLs, exact environments, weight checksums and single inference command. From `submission/space`, with its documented environment variables set, run the following into a new output directory.

```sh
"$R/.venv/bin/python" reproduce.py --repo "$R" --lc-python "$LC_ENV/bin/python" --lc-weights "$LC_ASSETS/model.pt" --out ../new-c4-run
```

The public route reads the pinned AI2 scores, fetches the required checkpoint for each reconstructed anchor, runs the 300M preprocessing control and evaluates both fixed predictors. Four anchor reconstructions originally used Apple MPS. Both forecasting models used CPU. For an offline CPU inference rerun, pass `--cache` with a verified local input directory in the documented layout. The dedicated six-size rerun took 122.58 seconds from cached anchors and regenerated the paired CSV byte for byte. [Rerun receipt](submission/review/rerun-metrics.json)

The AI2 score projections, observed accuracies and derived tables in the research directories use the same source and attribution documented in the [dataset card](submission/open-artifact/README.md). The repository keeps the upstream release fingerprints. Obtain weights, shard inputs and corpus-derived arrays through the pinned reconstruction scripts. The optional upstream Pythia sample used in the asset inventory can be retrieved by URL and verified using its [source index](c4-300m/evidence/pythia_index.json).

With the pinned author environment installed, the following check rejoins the stored AI2 records and validates every accuracy and context cutoff against the fingerprints used for inference.

```sh
"$R/.venv/bin/python" tests/check_alignment.py "$R"
```

To rebuild the two local review archives, run `python3.12 submission/package_review.py ../new-review-archives` from the `neuneu/` directory. The packager verifies each input against its checksum manifest and writes the archives to a new directory. The [Open Artifact card](submission/open-artifact/README.md) documents attribution and reuse.

With Node 22 and a Chromium executable, `node tests/check_space.cjs "$CHROMIUM"` opens the committed HTML locally and checks the mobile and desktop layouts, accessible table and keyboard skip link.
