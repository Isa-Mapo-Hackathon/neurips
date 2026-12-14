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
# Can you predict the curve?

Pick a language model size and evaluation task. Move three handles or use the arrow keys on the sliders to forecast accuracy. Reveal the remaining checkpoints to compare your mean absolute error with three stored forecasts. Shuffle to try another curve.

[Play on Hugging Face](https://mapotofu9-neuneu-c4.static.hf.space/challenge.html) · [Read the report](https://huggingface.co/spaces/MapoTofu9/neuneu-c4)

## Method and scope

The page works offline. It linearly interpolates guesses in training steps from the last observation through three adjustable points. The visible prefix contains floor(0.2 × available checkpoints) + 1 observations. Every player is scored on the same steps. Logistic receives an extra input, the model’s future Pile validation loss. We fitted one curve per task on 4,160 non-C4 checkpoints. This separate study substitutes [AI2 Pile validation perplexity](https://huggingface.co/datasets/allenai/DataDecide-ppl-results/tree/c4a9fa360a0c8351e71f3ede04dd165995fab68c) converted to loss for the paper’s WebOrganizer input. Steps 11,250 and 22,500 at 300M lack losses. The graph marks them with crosses and excludes them from all scores. Across the 8,778 shared targets, equal-size MAE was 1.933 pp for NeuNeu, 2.475 for Logistic and 3.192 for LC-PFN. The chart can rescale after reveal. The hidden values are included in the page source for offline use.

In the original two-predictor comparison across 66 tasks and six DataDecide C4 sizes, the released seed-0 NeuNeu predictor won 337 of 396 comparisons against LC-PFN. We average absolute differences over future checkpoints within each task, then average tasks and sizes equally. We evaluated 8,910 matched targets. Some public schedules are incomplete, especially 750M. Full Figure 3a remains inconclusive given missing settings, seeds and baselines.

[Neural Neural Scaling Laws](https://arxiv.org/abs/2601.19831v3) · [NeuNeu](https://github.com/michahu/neuneu/tree/e57a940682c4f8bccf0137ac41bde39a82dbb6d8) · [LC-PFN](https://github.com/automl/lcpfn)

This database contains information from the Allen Institute for AI [DataDecide evaluation results](https://huggingface.co/datasets/allenai/DataDecide-eval-results/tree/9919b5a0e61e57a85021263918fa82d6ceaee038), made available under the Open Data Commons Attribution License. The derivative database of selected C4 observations and paired forecasts is offered under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). Preserve this notice.
