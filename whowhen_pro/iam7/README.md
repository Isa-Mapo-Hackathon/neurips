# IAM-7: GLM-5 evidence and guarded continuation

**Historical first checkpoint: 0/1 observed exact-step (0%); 1,443 IDs were missing.** Current continuation authorization and guard behavior are documented in [CONTINUATION.md](CONTINUATION.md). The owner has since authorized USD 50 total and Home granted capacity; the following checkpoint account describes the original hold. This is a partial checkpoint for [issue #8](https://github.com/Isa-Mapo-Hackathon/neurips/issues/8), not a completed benchmark or a model comparison. Paid inference stopped after the first response because its projected cost materially exceeded the baseline estimate. The owner spending decision was pending at that checkpoint. Do not merge this draft as a completed evaluation.

The first ordered ID, `gpqa_debate_0067`, returned HTTP 200 with an empty visible answer and `finish_reason=length`. It exhausted the 8,192 output-token cap and is unparseable, so the pinned scorer counts it wrong. The successful response remains in the resume store and must never be retried for a better answer. There are zero request-error IDs, zero duplicates and one completed ID. The other 1,443 IDs are missing, not scored misses. GPQA has 0/1 observed with 30/31 missing; every other benchmark has zero observations. [`summary.json`](../results/iam7/summary.json) lists all missing IDs and all per-benchmark observed and cohort denominators.

## Model, route and protocol

- Native Ubuntu WSL execution; project base `75ee8a3fd1be61c9e186c03dfd255ff450bc129a`.
- Exact HF model `zai-org/GLM-5`, explicit HF router wire model `zai-org/GLM-5:amazon-bedrock`, harness argument `openai/zai-org/GLM-5:amazon-bedrock`.
- Response model `z-ai/glm-5`, matching HF's provider mapping. Both the public HF model mapping and router model catalogue listed only `amazon-bedrock` at discovery. These checks establish the advertised route and returned identity; the provider exposes no immutable serving-weight revision in the captured metadata.
- Closed-book All-at-Once; temperature 0.0 and max_tokens 8192 confirmed on the wire; no reasoning-effort override, provider-default reasoning enabled. Concurrency 1 for the probe, versus IAM-6 full-run concurrency 8.
- Same 1,444 ordered text IDs, frozen row bytes, taxonomy, all 1,444 prompt digests and 22 installed evaluator source hashes as [IAM-6 PR #3 at `1015145`](https://github.com/Isa-Mapo-Hackathon/neurips/blob/10151450651dcfe1b4032353850ab516de853819/whowhen_pro/iam6/README.md). Evaluator commit `2c0d925a224a0a207cdd9669ffed5db911d19abd`.
- Frozen dataset SHA256 `fc2036111305c6ec471fa2bc6f526edcc8338e727ab6688d6f425d448cf3177f`; ordered IDs SHA256 `4b8b4bbd21ea2e04b458727a44b6f450a6667598dcbbd0881c2b14b4820b07be`; prompt-map SHA256 `de0da5417d17189ba3bc5aff5af473e9f9a4bad13eaace2714d470b4f63b4837`.
- Advertised context 202,752 and max completion 131,072 tokens. Largest serialized prompt is 90,112 UTF-8 bytes, below context capacity with the 8,192 output reserve; exact GLM tokenizer counts were not measured offline.

The separate 500-ID experiment and five historical MATH smoke responses are excluded. IAM-6 evidence and its checkout were not modified.

## Usage, cost and hold

The sole successful request reports **6,918 input + 8,192 output = 15,110 tokens**, **$0.0331324** response cost, no cache hits and no retries. Advertised HF prices are $1/M input and $3.20/M output; the price calculation agrees with response `usage.cost`. This is a reported response cost, not an account invoice or a verified remaining balance.

Applying those prices to IAM-6's 6,159,963 input / 931,735 output tokens yielded the preflight estimate **$9.141515**. Extrapolating this one GLM-5 request gives **$47.8431856** for 1,444 requests. This is a single-trace projection, not a forecast with statistical confidence: the first GPQA debate trace is not representative, input lengths vary, GLM tokenization differs, and most of its tokens were spent without producing an answer. It is not authorization to spend that amount. Neither output-cap nor reasoning changes were made to improve the result.

The provider's nested `completion_tokens_details.reasoning_tokens` is **8,490**, which exceeds its reported `completion_tokens=8192`. We preserve the discrepancy and cannot reconcile it from the response. Cost and total usage use the top-level counts that match the reported cost; the nested count is not added again. No reasoning text is published.

Home initially authorized the existing HF account and pinned route, with no separately established numeric cap, and required a pause on a material upward projection. After this checkpoint, Home explicitly retained that hold and requested this offline draft. No additional account credits or changes were authorized. See [`authorization.json`](../results/iam7/authorization.json).

## Evidence and offline verification

[`../results/iam7/`](../results/iam7/) contains the first structured prediction, checkpoint, complete ordered/missing manifests, per-benchmark counts, sanitized HTTP metadata, provider discovery, source hashes, authorization status, provenance and checksums. [`../logs/iam7/`](../logs/iam7/) contains actual sanitized first-run, offline preparation and completed-ID resume logs. The original local response remains unchanged in the ignored run directory. Raw response and explanation fields, credentials, full prompts/trajectories, private machine paths and process IDs are excluded. The original response is exactly empty, so it can be reparsed without disclosing prose.

From the repository root, with the pinned requirements installed:

```sh
.venv/bin/python whowhen_pro/iam7/verify.py
.venv/bin/python whowhen_pro/iam7/prepare.py \
  --source whowhen-pro --destination whowhen-pro/iam7-glm5
```

`verify.py` checks file hashes, all 22 installed evaluator files, empty-response parsing and exact scoring, ID accounting, route, decoding, usage, cost and the token discrepancy. `prepare.py` verifies the release/taxonomy hashes, reconstructs the exact frozen cohort and first-trace inputs, and checks every closed-book text prompt digest. It preserves matching existing inputs and refuses to overwrite different ones. Obtain `data/text.jsonl` and `taxonomy.yaml` from the [dataset release](https://huggingface.co/datasets/Leoxx/whowhen_pro) first; their hashes are in `iam6-manifest.json`.

The completed-ID dry-run returned **0 done, 1 skipped, 0 failed** without adding an HTTP attempt. The guard and evaluator PIDs were absent and the evaluator lock could be acquired when checked; the snapshot is in `process-status.json`. The native worker was still active preparing this PR at that timestamp; its final settlement is reported separately through Orca.

## Resume command (owner approval now recorded in CONTINUATION.md)

On the original Ubuntu checkout, the retained store is `whowhen-pro/iam7-glm5/results`. It contains the one completed empty response. The following is the precise ID-resuming command for the remaining 1,443 IDs, **conditional on a new owner decision relayed by Home**:

```sh
IAM7_OWNER_CONTINUATION_APPROVED=1 \
IAM7_RUN_ROOT="$PWD/whowhen-pro/iam7-glm5" \
  .venv/bin/python whowhen_pro/iam7/execution/guarded-run.py
```

The historical hold has been superseded by the recorded USD 50 total authorization and Home capacity grant. Do not use `--no-resume`, delete the completed result, change provider/model/settings, or add credits. The launcher loads the existing HF cached credential only into process memory and pins the HF router. The exclusive lock permits one loop; the durable budget gate now stops on any uncertain response, transport failure or unaffordable request. The launcher now includes an explicit approval environment gate added for publication after the probe; that gate was not present during the historical first request. The revised guard imposes the authorized USD 50 cumulative cap before every HTTP attempt; see CONTINUATION.md for conservative bounds and restart accounting. Reconcile errors separately before any further retry because the upstream runner skips error placeholders as well as successful IDs.

A fresh clone can reproduce the offline checks but lacks the original private resume store. To transfer execution, first transfer the complete retained result store and durable budget ledger, verify IDs/scores/usage and reconcile every settled or uncertain attempt; never start a blank paid output store for the full cohort.

IAM-6's 1,070/1,444 result and the paper's reported GLM-5 67.4% Table 5 value are context for the intended future comparison. This one unparseable response cannot support a comparative accuracy conclusion. The original paper's sample IDs were not released.

## Attribution

The [Leoxx/whowhen_pro dataset](https://huggingface.co/datasets/Leoxx/whowhen_pro) is CC BY 4.0 as recorded in IAM-6. Ground-truth labels are attributed to Jiale Liu, Huajun Xi, Shaokun Zhang, Yifan Zeng, Tianwei Yue, Chi Wang, Jian Kang, Qingyun Wu and Huazheng Wang, *Who&When Pro: Can LLMs Really Attribute Failures in AI Agents?* (2026). Only selected structured labels are retained; explanatory notes and source trajectories are omitted. The pinned evaluator declares MIT and is installed as a dependency rather than vendored here.
