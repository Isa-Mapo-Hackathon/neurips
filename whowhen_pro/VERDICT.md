# Who&When Pro — Reproduction

**Claim (Table 5)** — All-at-Once beats Step-by-step on exact step accuracy for all 10 LLMs, by about 7.6 percentage points on average. [Who&When Pro, §4.3 and Table 5](https://arxiv.org/html/2607.09996v2#S4.SS3)

## Scope

- **Models** — Qwen3.5-122B and Gemma 4, pending a pilot. Record the final model IDs before scoring the evaluation subset.
- **Modality** — Text only. Table 5 averages step accuracy over three modalities and reports no per-modality breakdown, so our text-only gaps cannot be compared directly to its numbers. We test the direction of the claim, not its exact size.
- **Subset** — 500 text traces, stratified by source benchmark and error mode in proportion to the full text split, sampling seed 0. Trace IDs are saved to `results/subset_ids.txt` before any model is run. The paper's exact 1,444-trace subset is not released. Both protocols run on the same traces for each model. If the pilot shows 500 traces don't fit the budget, we reduce to 300 and record the change here before the full runs.
- **Decoding** — Temperature 0, one run per model and protocol. The paper does not report its decoding settings.
- **Possible extension** — Image traces (500, same stratification and settings). We decide after the pilot and before any full text run, based only on projected cost: we add image only if projected spend for text plus image stays within our credits. The decision is recorded here before the full runs. If added, text and image get separate verdicts under the same rule, and the text verdict stands on its own.

## Verdict rule (written before running)

For each model, gap = All-at-Once step accuracy minus Step-by-step step accuracy, in percentage points, with a 95% paired bootstrap confidence interval.

- **Verified within scope** — For both models, the whole interval is above 0 (All-at-Once is better).
- **Falsified within scope** — For either model, the whole interval is at or below 0 (Step-by-step ties or wins).
- **Inconclusive** — Any interval crosses 0, or either model lacks a complete paired evaluation.

**Context, not pass/fail** — We report each gap next to the Table 5 gaps (7.4 points for Qwen3.5-122B, 8.3 for Gemma 4), knowing those are averaged over modalities.

**Sanity check before the verdict** — On text, the paper reports All-at-Once step accuracy of 73.9% for Qwen3.5-122B and 68.4% for Gemma 4 (Table 4, full text set). If our All-at-Once accuracy is more than 10 points away from these, we treat it as a likely setup problem and investigate before deciding the verdict.

## Noise handling

- Gaps use paired comparisons: each trace is scored under both protocols.
- 95% confidence intervals come from a paired bootstrap: 10,000 resamples of traces with replacement, percentile interval, bootstrap seed 0.
- Traces where a model's output can't be parsed count as wrong, for both protocols. We report how many there were.

## Results

TBD

## Verdict

TBD

## So what for product teams

TBD