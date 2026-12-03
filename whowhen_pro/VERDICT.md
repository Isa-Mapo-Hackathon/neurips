# Who&When Pro — Reproduction

**Claim (Table 5)** — All-at-Once beats Step-by-step on exact step accuracy for all 10 LLMs, by about 7.6 percentage points on average. [Who&When Pro, §4.3 and Table 5](https://arxiv.org/html/2607.09996v2#S4.SS3)

## Scope

- **Models** — Qwen3.5-122B and Gemma 4, pending a pilot. Record the final model IDs before scoring the evaluation subset.
- **Modality** — Text only, as planned. Table 5 reports results averaged across modalities for these two models.
- **Subset** — Our own stratified sample. We do not have the paper’s exact 1,444-trace subset. Both protocols will evaluate the same traces for each model.

## Verdict rule (written before running)

For each model, subtract Step-by-step exact step accuracy from All-at-Once exact step accuracy. Use percentage points throughout. The Table 5 reference gaps are **7.4 points** for Qwen3.5-122B and **8.3 points** for Gemma 4.

- **Verified within scope** — Both planned models have positive gaps, and each gap is within 3 percentage points of its Table 5 reference.
- **Falsified within scope** — Either model ties or favors Step-by-step, or its gap is at least 5 percentage points smaller than its Table 5 reference.
- **Inconclusive** — The result meets neither threshold, or the evaluation is too limited to decide. If either planned model lacks a complete paired evaluation, use this verdict.

## Results

TBD

## Verdict

TBD

## So what for product teams

TBD
