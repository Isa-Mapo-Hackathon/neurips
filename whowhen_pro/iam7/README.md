# IAM-7: GLM-5 partial evidence — paused for admission-race re-review

**250/380 observed exact-step matches (65.7895%); 1,064 of 1,444 IDs remain missing.** Home has suspended paid dispatch pending Doug's review of the admission-race fix. This is a partial checkpoint for [issue #8](https://github.com/Isa-Mapo-Hackathon/neurips/issues/8), not a completed model comparison. Do not merge as a completed evaluation.

The native WSL evaluator exited after a clean drain. All 380 unique admissions have an HTTP 200 response, a settled charge and a saved/scored record. There are no duplicate, unexpected or request-error IDs and no outstanding liability. Every retained record was validated against archived responses and the pinned scorer without new inference. The original empty response `gpqa_debate_0067` remains a scored miss and was never rebilled. The historical eighth response recovered offline retains its explicit null duration.

## Counts and usage

The partial cohort used **1,607,053 input + 1,279,654 output = 2,886,707 tokens**, with **USD 5.7019458** recorded locally including all original charges. The cumulative local ceiling remains USD 50, and reserved liability is zero. Historical provider billing attribution/finality remains provisional; these figures are not a finalized invoice. The active Home hold overrides unused budget.

| Benchmark | Exact / observed | Frozen cohort | Missing | Errors |
|---|---:|---:|---:|---:|
| gpqa | 5/7 | 31 | 24 | 0 |
| tablebench | 50/61 | 212 | 151 | 0 |
| livecodebench_pro | 1/7 | 34 | 27 | 0 |
| bigcodebench | 7/13 | 44 | 31 | 0 |
| dsqa | 30/50 | 192 | 142 | 0 |
| mmlu_pro | 13/18 | 84 | 66 | 0 |
| kramabench | 0/4 | 15 | 11 | 0 |
| math | 18/24 | 104 | 80 | 0 |
| gaia | 9/13 | 71 | 58 | 0 |
| scibench | 23/34 | 119 | 85 | 0 |
| databench | 39/46 | 184 | 138 | 0 |
| dabench | 17/28 | 78 | 50 | 0 |
| simpleqa_verified | 26/38 | 120 | 82 | 0 |
| alfworld | 10/19 | 78 | 59 | 0 |
| dacode | 1/17 | 71 | 54 | 0 |
| humaneval | 1/1 | 7 | 6 | 0 |

## Protocol and provenance

The request remains exactly `zai-org/GLM-5:amazon-bedrock` through `https://router.huggingface.co/v1`; responses identify `z-ai/glm-5`. All-at-Once prompts, ordered frozen 1,444 IDs, taxonomy and parser/scorer source hashes match IAM-6 PR #3. Temperature is 0, output cap is 8,192, and reasoning uses the original default. `prepare.py`, the retained manifests, `prompt-map.json` and source hashes reproduce these checks. No model/provider substitution or extra paid test cohort was used.

The published predictions omit raw response prose and prediction reasons. Original local raw responses/results are preserved; `publication.json` includes their hashes, and `budget-ledger.json` includes canonical saved-record and response digests. `verify.py` independently rescores the sanitized predictions, reconciles the ordered cohort partition, usage and local budget, and checks all published file hashes. Missing IDs are distinct from error/uncertain IDs; empty or unparseable successful responses remain scored misses.

## Concurrency and current hold

The serial baseline was 48 saves in 1,155.9047 seconds (**2.4916/min**). The parallel continuation saved 16 remaining IDs in 166.2376 seconds (**5.7749/min**) with **two actually overlapping requests**. No width-4 or width-8 paid batch ran before Home's hold. Different cohort windows have different trace difficulty, so this is an operational throughput observation, not a controlled speed benchmark. Per-window evidence is in `concurrency-windows.jsonl`.

Doug identified a caller that passed an early suspension check before waiting on the admission mutex. The fix checks suspension inside the admission critical section immediately before committing the reservation. External pause and reservation now share a file lock, making committed reservation the admission boundary. Admitted calls may drain; later callers cannot reserve. The deterministic regression failed before the fix and passes afterward; all **31 offline tests** pass. See [CONTINUATION.md](CONTINUATION.md), [CONCURRENCY.md](CONCURRENCY.md), `admission-race-verification.json` and the sanitized red/green logs.

All paid dispatch remains paused until explicit Home re-review clearance. There is no serial fallback or second evaluator. The remaining 1,064 IDs can only resume through the same locked launcher after clearance and full retained-record checks; completed responses must never be rebilled. Final cohort results and comparison remain outstanding.
