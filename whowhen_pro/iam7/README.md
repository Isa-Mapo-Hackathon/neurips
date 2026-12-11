> Current execution update: owner e638 cleared continuation under the USD 50 cumulative local-ledger ceiling, and Home subsequently authorized bounded concurrency in the same evaluator. See [CONCURRENCY.md](CONCURRENCY.md). The counts and suspension narrative below describe the preserved historical eight-response snapshot; final publication is pending. Historical provider billing remains provisional.

# IAM-7: GLM-5 partial evidence — paused for re-review

**4/8 observed exact-step matches (50%); 1,436 of 1,444 IDs remain missing.** Paid inference is suspended by Home pending Doug's re-review of the execution guards. This is a partial checkpoint for [issue #8](https://github.com/Isa-Mapo-Hackathon/neurips/issues/8), not a completed evaluation or a comparative model result. Do not merge it as a completed benchmark.

Eight HTTP 200 responses are accounted for, with zero duplicate IDs, zero request-error IDs and zero outstanding/uncertain liability. The first response (`gpqa_debate_0067`) was empty at the 8,192-token cap and remains scored wrong without rebilling. During Home's urgent pause, the in-flight eighth response settled and was archived after its evaluation coroutine was cancelled. It was then reparsed and scored offline from `responses/8.json`, with no provider request. Its duration is explicitly unavailable (`null`), and its timestamp comes from the request audit. All previously saved result bytes were preserved.

## Counts and cost

Successful responses report **41,996 input + 43,173 output = 85,169 tokens** and **USD 0.1801496** cost, including the original USD 0.0331324. Unresolved reserved liability is **USD 0**. The owner's **USD 50 total** authorization remains subject to Home's current suspension; unused budget does not authorize restart before re-review is relayed. This is provider-reported response cost, not an account invoice or remaining-credit check.

| Benchmark | Exact / observed | Frozen cohort | Missing |
|---|---:|---:|---:|
| gpqa | 0/1 | 31 | 30 |
| tablebench | 1/1 | 212 | 211 |
| livecodebench_pro | 0/1 | 34 | 33 |
| bigcodebench | 1/1 | 44 | 43 |
| dsqa | 0/1 | 192 | 191 |
| mmlu_pro | 2/2 | 84 | 82 |
| kramabench | 0/1 | 15 | 14 |
| math | 0/0 | 104 | 104 |
| gaia | 0/0 | 71 | 71 |
| scibench | 0/0 | 119 | 119 |
| databench | 0/0 | 184 | 184 |
| dabench | 0/0 | 78 | 78 |
| simpleqa_verified | 0/0 | 120 | 120 |
| alfworld | 0/0 | 78 | 78 |
| dacode | 0/0 | 71 | 71 |
| humaneval | 0/0 | 7 | 7 |

[`summary.json`](../results/iam7/summary.json) provides every missing/completed ID, parser warnings, per-benchmark token usage and cost. Unparseable successful responses count as wrong among observed results; missing IDs are not counted as scored misses. Cohort accuracy remains null until all 1,444 IDs are accounted for with scored responses.

## Exact model and frozen inputs

- Native Ubuntu WSL; project base `75ee8a3fd1be61c9e186c03dfd255ff450bc129a`.
- HF model `zai-org/GLM-5`; explicit wire model `zai-org/GLM-5:amazon-bedrock`; harness argument `openai/zai-org/GLM-5:amazon-bedrock`. Returned model `z-ai/glm-5` matches the HF provider mapping. The captured provider metadata does not expose an immutable serving-weight revision.
- Closed-book All-at-Once, temperature 0.0, max_tokens 8192, provider-default reasoning with no override; serial continuation. The runner calls the unchanged pinned authors' `evaluate_one` and scorer. Budget safety deliberately stops on uncertain responses instead of automatically retrying them.
- Same 1,444 ordered text IDs, frozen row bytes, taxonomy, all prompt digests and 22 installed evaluator source hashes as [IAM-6 PR #3 at `1015145`](https://github.com/Isa-Mapo-Hackathon/neurips/blob/10151450651dcfe1b4032353850ab516de853819/whowhen_pro/iam6/README.md). Evaluator commit `2c0d925a224a0a207cdd9669ffed5db911d19abd`.
- Frozen dataset SHA256 `fc2036111305c6ec471fa2bc6f526edcc8338e727ab6688d6f425d448cf3177f`; ordered IDs SHA256 `4b8b4bbd21ea2e04b458727a44b6f450a6667598dcbbd0881c2b14b4820b07be`; prompt-map SHA256 `de0da5417d17189ba3bc5aff5af473e9f9a4bad13eaace2714d470b4f63b4837`.
- Advertised context 202,752 tokens, provider max completion 131,072; requested cap remains 8,192. Largest serialized prompt is 90,112 UTF-8 bytes. Exact GLM tokenizer counts were not measured offline; budget reservations use the entire advertised input context rather than a token estimate.

The 500-ID experiment and five historical MATH smoke records are excluded. IAM-6 results and its checkout were not modified. IAM-6's 1,070/1,444 result and the paper's reported GLM-5 67.4% Table 5 figure are context only; eight observations cannot support an accuracy comparison, and the original paper's sample IDs were not released.

## First checkpoint and token discrepancy

The original 0/1 checkpoint cost USD 0.0331324. It projected naively to **USD 47.8431856** across 1,444 requests, versus **USD 9.141515** if GLM-5 had matched IAM-6 usage. That single GPQA trace was not representative; the estimate was not a statistically reliable forecast. The owner subsequently authorized USD 50 cumulative, then Home paused the continuation for guard re-review.

The first response reports `reasoning_tokens=8490` despite `completion_tokens=8192`. This provider discrepancy is preserved, not silently repaired. Accounting uses the top-level input/output counts matching the reported cost and never adds nested reasoning tokens again. No reasoning prose is published.

## Verification, recovery and resumability

```sh
.venv/bin/python -m unittest discover -s whowhen_pro/iam7/tests -v
.venv/bin/python whowhen_pro/iam7/verify.py
.venv/bin/python whowhen_pro/iam7/prepare.py \
  --source whowhen-pro --destination whowhen-pro/iam7-glm5
```

The verifier checks published hashes, all 22 installed source hashes, the original empty-response parse, independent rescoring of all eight predictions, ordered ID accounting, usage, cost and the USD 50 ledger. Preparation verifies release/taxonomy hashes, reconstructs exact frozen inputs and checks every prompt digest; matching inputs are retained and different existing inputs are rejected. Obtain the release `data/text.jsonl` and `taxonomy.yaml` from the [dataset](https://huggingface.co/datasets/Leoxx/whowhen_pro) first. The end-to-end offline test needs this local release; it reports a skip if unavailable.

The **18 passing offline tests** cover retained-record/override rejection, pre-send durable reservations, uncertainty across restarts, duplicate billing prevention, exactly one transport dispatch on a redirect with restart blocked, changed later records/archives, and crash-between-settlement-and-save recovery. Actual preserved responses were reparsed and rescored offline. `reconciliation.json` records eight validated results and the single recovered ID; it confirms zero new provider requests and unchanged HTTP-log bytes.

[`CONTINUATION.md`](CONTINUATION.md) describes the guards, budget bounds and conditional resume command. **Do not restart now.** The durable `PAID_INFERENCE_SUSPENDED` marker blocks both the launcher and pre-request transport gate until Home explicitly relays re-review approval. The evaluator process has exited and its exclusive lock is available; `process-status.json` is a checked snapshot, not a claim that this agent's native worker has already settled.

## Evidence scope and limitations

[`../results/iam7/`](../results/iam7/) contains ordered sanitized predictions, exact-step counts, missing/error IDs, original and continuation checkpoints, HTTP metadata, provider discovery, source/prompt hashes, durable ledger export and saved-record/archive digests. [`../logs/iam7/`](../logs/iam7/) contains actual sanitized execution, interruption, resume and verification logs. Original outputs and full HTTP recovery archives remain local and unchanged; no credentials, raw response prose, model reasons, full prompts/trajectories, explanatory ground-truth notes or private machine paths are published.

The historical eight HTTP admissions/settlements are recorded, but lower-level redirect hops were not instrumented, so the exact historical transport-dispatch count cannot be reconstructed. No excess charges were found. The revised actual send explicitly disables redirects; a 3xx retains the full reservation and blocks restart. Newly received archive bytes are hashed into the settled audit; historical archives were validated against their preserved response IDs, models, usage, parser/scorer outputs, then pinned with durable digests. This validates retained evidence, not independently authenticated provider provenance.

Saved-result validation now runs before any ID is skipped: it compares every later result with its archived response and the pinned scorer, and checks the durable record/archive digest. A missing result after settlement stops admission and requires explicit offline recovery; it is never silently rebilled. Keep the complete results, response archives, HTTP logs, `budget.sqlite3`, initialization marker and suspension marker together. A fresh clone does not contain this private resume state and must not start a blank paid run.

## Attribution

The [Leoxx/whowhen_pro dataset](https://huggingface.co/datasets/Leoxx/whowhen_pro) is CC BY 4.0 as recorded in IAM-6. Ground-truth labels are attributed to Jiale Liu, Huajun Xi, Shaokun Zhang, Yifan Zeng, Tianwei Yue, Chi Wang, Jian Kang, Qingyun Wu and Huazheng Wang, *Who&When Pro: Can LLMs Really Attribute Failures in AI Agents?* (2026). Selected structured labels are retained; explanatory notes and source trajectories are omitted. The pinned evaluator declares MIT and is installed as a dependency rather than vendored here.
