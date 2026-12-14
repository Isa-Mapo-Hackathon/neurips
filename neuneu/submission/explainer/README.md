---
title: Can you predict the curve?
emoji: 📈
colorFrom: green
colorTo: orange
sdk: static
app_file: index.html
tags:
- arxiv:2601.19831
- learning-curves
- reproducibility
---
# Same score. What comes next?

[Compare two tasks](https://mapotofu9-neuneu-c4.static.hf.space/challenge.html) · [Make a forecast](https://mapotofu9-neuneu-c4.static.hf.space/challenge.html#forecast) · [Read the report](https://huggingface.co/spaces/MapoTofu9/neuneu-c4)

1. **Compare the early scores.** Move along the chart with a pointer, touch or the arrow keys. Both HellaSwag and MMLU Formal Logic round to 31.75% on the same 300M model at step 10,000. Choose which test will have higher average accuracy over the next 28 checkpoints. View the full table or try the question again.
2. **Forecast a curve.** Try either task or choose another model size and task. Drag the three orange points or use the sliders. Reveal the actual values and compare the errors. Switch the Logistic input between Pile loss and the mean loss on ten validation sets. Shuffle for another round.
3. **Explore word loss.** Adjust the losses of individual words in a six-word sentence while keeping both averages at 1.00. The example uses invented values. The two real tests share the same model and word probabilities, so their different outcomes alone cannot establish a benefit from word-level inputs.

The first exercise compares actual scores at all 28 later checkpoints. The forecast game compares methods on 26 of those checkpoints because two lack the loss input for Logistic. Both exercises include accessible data tables. You can open this directory’s index.html offline.

## Method and scope

The game linearly interpolates guesses in training steps from the last observation through three adjustable points. The visible prefix contains floor(0.2 × available checkpoints) + 1 observations. Every player is scored on the same steps. Logistic uses the model’s measured future validation loss. The default is Pile loss. We fitted one curve per task on 4,160 non-C4 checkpoints. This separate study substitutes [AI2 Pile validation perplexity](https://huggingface.co/datasets/allenai/DataDecide-ppl-results/tree/c4a9fa360a0c8351e71f3ede04dd165995fab68c) converted to loss for the paper’s WebOrganizer input. Steps 11,250 and 22,500 at 300M lack losses. The graph marks them with crosses and excludes them from all scores. Across the 8,778 shared targets, equal-size MAE was 1.933 pp for NeuNeu, 2.475 for Logistic with Pile loss, 2.490 for Logistic with ten sets and 3.192 for LC-PFN. The chart can rescale after reveal. The hidden values are included in the page source for offline use.

In the original two-predictor comparison across 66 tasks and six DataDecide C4 sizes, the released seed-0 NeuNeu predictor won 337 of 396 comparisons against LC-PFN. We average absolute differences over future checkpoints within each task, then average tasks and sizes equally. We evaluated 8,910 matched targets. Some public schedules are incomplete, especially 750M. Full Figure 3a remains inconclusive given missing settings, seeds and baselines.

## Build and verify

From the neuneu directory, run the following commands with Python 3.12 and Playwright Chromium installed.

    python3.12 submission/build_explainer.py
    uv run --no-project --with playwright==1.58.0 tests/check_explainer.py

The builder checks both Logistic variants against the per-size study and embeds the predictions into both HTML files. The browser test checks all 396 rounds against the per-task export, the 36 scores for each example task, keyboard and pointer input, and both report links.

[Neural Neural Scaling Laws](https://arxiv.org/abs/2601.19831v3) · [NeuNeu](https://github.com/michahu/neuneu/tree/e57a940682c4f8bccf0137ac41bde39a82dbb6d8) · [LC-PFN](https://github.com/automl/lcpfn)

This database contains information from the Allen Institute for AI [DataDecide evaluation results](https://huggingface.co/datasets/allenai/DataDecide-eval-results/tree/9919b5a0e61e57a85021263918fa82d6ceaee038), made available under the Open Data Commons Attribution License. The derivative database of selected C4 observations and paired forecasts is offered under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). Preserve this notice.
