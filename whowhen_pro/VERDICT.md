# Who&When Pro — Reproduction

**Claim (Table 5)** — All-at-Once beats Step-by-step on exact step accuracy for all 10 LLMs, by about 7.6 percentage points on average. [Who&When Pro, §4.3 and Table 5](https://arxiv.org/html/2607.09996v2#S4.SS3)

## Scope

- **Models** — gpt-oss-120b (primary), plus one second model chosen at the pilot on projected cost only: DeepSeek-V4-Pro if affordable, otherwise Gemma 4 31B. Record exact model IDs before scoring the evaluation subset. Originally planned Qwen3.5-122B is not served by Hugging Face Inference Providers.
- **Provider** — Hugging Face Inference Providers, called through the router's OpenAI-compatible API, pinned to deepinfra for all runs (model ID `openai/gpt-oss-120b:deepinfra`). The paper served open-weight models through Vertex AI and official APIs, so provider-side differences (e.g. quantization) are possible.
- **Modality** — Text only. gpt-oss-120b and DeepSeek-V4-Pro are text-only models in the paper, so their Table 5 numbers are text-only and directly comparable to ours. Gemma 4's Table 5 numbers are averaged over three modalities, so for Gemma we test direction only.
- **Subset** — 500 text traces, stratified by source benchmark and error mode in proportion to the full text split, sampling seed 0. Trace IDs are saved to `results/subset_ids.txt` before any model is run. The paper's exact 1,444-trace subset is not released. Both protocols run on the same traces for each model. If the pilot shows 500 traces don't fit the budget, we reduce to 300 and record the change here before the full runs.
- **Gold answer** — Not shown to the model in either protocol (closed-book), matching the paper's default (§4.1). The open-book setting is only used in §4.5, not Table 5.
- **Decoding** — Temperature 0 requested; max output tokens 8,192 (at the default 2,048, 1 of 5 smoke-test answers was cut off before answering). Both candidate models are reasoning models, and the harness silently drops parameters a provider doesn't support, so we record whether temperature 0 was actually applied. The paper does not report its decoding settings.
- **Runs** — The paper averages Table 5 over three seeds. We run 3 repeats per model and protocol if the pilot shows it fits the budget, otherwise 1. Decided at the pilot on cost only and recorded here before the full runs.
- **Possible extension** — Image traces (500, same stratification and settings), only for a second model that accepts images. We decide after the pilot and before any full text run, based only on projected cost. The decision is recorded here before the full runs. If added, text and image get separate verdicts under the same rule, and the text verdict stands on its own.

## Protocols

- **All-at-Once** — The released harness (`whowhen_eval`, pinned commit), unchanged.
- **Step-by-step** — Not released by the authors (asked in an issue on ag2ai/whowhen_pro, Dec 6). We implement it from the Appendix K.2 prompt template, closed-book, with the loop logic of the original Who&When repo (ag2ai/Agents_Failure_Attribution). The transcript is revealed one step at a time using the harness's own step rendering; at each step the model answers Yes/No on whether the latest step is a decisive error. The first Yes is the predicted step, and its author is the predicted agent. Prompt building, model calls and step scoring reuse the harness, so the protocol is the only difference.
- **Step-by-step edge cases (not specified in the paper)** — If no step is ever flagged, or a reply is neither Yes nor No, the trace gets no prediction for that step and evaluation continues to the next step; a trace with no flagged step counts as wrong. We report how often each happens.

## Verdict rule (written before running)

For each model, gap = All-at-Once step accuracy minus Step-by-step step accuracy, in percentage points, with a 95% paired bootstrap confidence interval.

- **Verified within scope** — For both models, the whole interval is above 0 (All-at-Once is better).
- **Falsified within scope** — For either model, the whole interval is at or below 0 (Step-by-step ties or wins).
- **Inconclusive** — Any interval crosses 0, or either model lacks a complete paired evaluation.

**Context, not pass/fail** — We report each gap next to its Table 5 gap: gpt-oss-120b 10.8 points, DeepSeek-V4-Pro 3.9, Gemma 4 8.3. For the text-only models we also report whether the paper's gap falls inside our 95% interval. Gemma 4's reference is averaged over modalities, so it is context only.

**Sanity check before the verdict** — On text, the paper reports All-at-Once step accuracy of 63.9% for gpt-oss-120b, 68.7% for DeepSeek-V4-Pro and 68.4% for Gemma 4 (Table 4, full text set; 62.6%, 66.2% and 59.7% on the Table 5 subset). If our All-at-Once accuracy is more than 10 points away from the Table 4 number, we treat it as a likely setup problem and investigate before deciding the verdict.

## Noise handling

- Gaps use paired comparisons: each trace is scored under both protocols.
- 95% confidence intervals come from a paired bootstrap: 10,000 resamples of traces with replacement, percentile interval, bootstrap seed 0. With repeated runs, each trace's accuracy is averaged over runs before resampling.
- Traces where a model's output can't be parsed, including outputs cut off by the token cap, count as wrong, for both protocols. We report how many there were.

## Results

TBD

## Verdict

TBD

## So what for product teams

TBD