# IAM-7: GLM-5 partial evidence — blocked after Orca restart

**291/449 observed exact-step matches (64.8107%).** The frozen 1,444-ID cohort partitions into **449 scored responses, three unknown outcomes, and 992 unattempted IDs**. Unknown outcomes are not scored wrong. This is partial evidence for [issue #8](https://github.com/Isa-Mapo-Hackathon/neurips/issues/8), not a completed model comparison.

Orca restarted while the reviewed evaluator was running. Its recorded PID 225805 is absent and the exclusive evaluator lock is available. The synchronized suspension marker is set. No replacement evaluator, provider request, paid probe or replay was made after restart. Home direction is pending for three admitted requests with no archived response; the unchanged fail-closed guard prohibits continuation with their outstanding liabilities.

## Reconciliation and usage

There are **452 unique durable admissions**, **449 settled responses**, and **449 saved/scored records**. The HTTP audit contains 449 completed HTTP 200 records; the other three admissions have unknown dispatch/response outcomes. Five settled archives were reparsed and scored offline after interruption, without changing existing saved bytes, archives, HTTP logs or charges. Recovered durations are null rather than invented. There are no duplicate or unexpected IDs and no known HTTP-error responses.

Known responses used **1,907,379 input + 1,511,392 output = 3,418,771 tokens**. The local ledger records **USD 6.7438334 settled + USD 0.6868992 reserved = USD 7.4307326 total exposure**, under the unchanged inclusive USD 50 ceiling. All three reservations remain intact. Historical provider billing attribution/finality remains provisional; this is not a finalized invoice or the usage of unknown responses.

| Benchmark | Exact / scored | Frozen cohort | Unattempted | Unknown outcomes |
|---|---:|---:|---:|---:|
| gpqa | 5/7 | 31 | 24 | 0 |
| tablebench | 60/71 | 212 | 141 | 0 |
| livecodebench_pro | 1/8 | 34 | 26 | 0 |
| bigcodebench | 8/15 | 44 | 29 | 0 |
| dsqa | 40/65 | 192 | 127 | 0 |
| mmlu_pro | 14/22 | 84 | 62 | 0 |
| kramabench | 0/5 | 15 | 10 | 0 |
| math | 19/27 | 104 | 77 | 0 |
| gaia | 10/18 | 71 | 53 | 0 |
| scibench | 24/38 | 119 | 81 | 0 |
| databench | 47/55 | 184 | 128 | 1 |
| dabench | 19/32 | 78 | 44 | 2 |
| simpleqa_verified | 28/40 | 120 | 80 | 0 |
| alfworld | 12/22 | 78 | 56 | 0 |
| dacode | 2/22 | 71 | 49 | 0 |
| humaneval | 2/2 | 7 | 5 | 0 |

## Precise blocker

The unresolved IDs are `dabench_smolagents_0034`, `dabench_smolagents_0188`, and `databench_smolagents_0484`. Each retains a USD 0.2289664 reservation. There is no local response archive from which to recover its model answer or actual charge. Their admission timestamps, frozen prompt hashes, fixed request contract and explicit unknown status are preserved in `uncertain-calls.json`; no credentials are published. No outcome or charge is inferred from the process interruption.

The reviewed launcher will not release liabilities, retry these IDs or skip them as successes. Completing the cohort requires explicit Home direction addressing these missing outcomes. No paid restart is currently permitted. The summary's legacy `error_ids` compatibility bucket contains these three attempted-but-unscored IDs; `unknown_outcome_ids` distinguishes them, and `known_request_error_ids` is empty. `missing_ids` contains only the 992 unattempted IDs.

## Protocol, recovery and verification

The route remains exactly `zai-org/GLM-5:amazon-bedrock` through HF `https://router.huggingface.co/v1`, returning `z-ai/glm-5`. The frozen ordered 1,444 IDs, All-at-Once prompt hashes, taxonomy and pinned parser/scorer match IAM-6 PR #3. Temperature 0, output cap 8,192 and default reasoning remain unchanged. The reviewed runtime head is `80cfee9802d97890d5071416fdd736ba1922e8c5`; this evidence update does not change its admission or inference code. IAM-6 data is preserved.

`recover-orca-restart.py` records the offline recovery procedure: hold suspension and exclusive evaluator lock, validate existing records, use the reviewed `expected_record` parser/scorer/archive checks for settled entries, append only missing settled results and pin their digests, and assert identical charge accounting and preserved existing bytes. It never filters uncertainty out of the live guard or starts inference. The five recovered IDs and limitations are recorded in `orca-restart-recovery.json`; the earlier historical archive recovery is also preserved.

Published predictions omit raw response prose and prediction reasons. Original local responses/results remain intact and hashed in `publication.json`; canonical record and response digests are in `budget-ledger.json`. `verify.py` independently checks hashes, rescoring, ordered cohort partition, admissions, settlements, unknown outcomes, usage and the local budget. `interruption-handoff.json` records verified process/lock/hold state.

The reviewed ramp measured 16 ordinary remaining IDs at each width: 2.5015 saves/min at two, 3.9063 at four, and 6.9850 at eight, with actual overlap matching each width and no throttling/errors in those windows. The serial baseline was 2.4916/min over 48 IDs. Width eight was selected before interruption. Different ordered trace windows limit speed comparisons. See `reviewed-parallel-ramp.json` and `concurrency-windows.jsonl`.

Validation commands:

```sh
.venv/bin/python -m unittest discover -s whowhen_pro/iam7/tests -v
.venv/bin/python whowhen_pro/iam7/verify.py
```
