# IAM-6: All-at-Once text evidence

**1,070 / 1,444 exact-step matches (74.0997%).** This completes the All-at-Once baseline requested in [#2](https://github.com/Isa-Mapo-Hackathon/neurips/issues/2) / [IAM-6](https://linear.app/isa-and-mapo/issue/IAM-6). It is a new text-only sample, not the paper's multimodal Table 5 cohort or a paired comparison with Step-by-step. The accuracy here is a trace-weighted exact count, not the upstream leaderboard's per-framework average.

All 1,444 final IDs are present once, with zero failed requests, duplicate IDs, unexpected IDs, or missing usage. One empty response (`scibench_dylan_0023`, 8,192 output tokens) is unparseable and counts wrong. Five additional records have error-mode parser warnings but parsed step coordinates. Reported successful-response usage is **6,159,963 input + 931,735 output = 7,091,698 tokens**.

| Benchmark | Exact / denominator | Accuracy | Input tokens | Output tokens |
|---|---:|---:|---:|---:|
| gpqa | 24/31 | 77.42% | 321,372 | 30,469 |
| tablebench | 187/212 | 88.21% | 536,927 | 111,969 |
| livecodebench_pro | 19/34 | 55.88% | 203,152 | 43,336 |
| bigcodebench | 37/44 | 84.09% | 176,288 | 37,988 |
| dsqa | 130/192 | 67.71% | 1,257,018 | 107,499 |
| mmlu_pro | 81/84 | 96.43% | 307,480 | 46,429 |
| kramabench | 5/15 | 33.33% | 65,734 | 15,653 |
| math | 90/104 | 86.54% | 539,800 | 82,830 |
| gaia | 54/71 | 76.06% | 272,712 | 52,987 |
| scibench | 96/119 | 80.67% | 785,842 | 95,147 |
| databench | 147/184 | 79.89% | 461,523 | 87,604 |
| dabench | 56/78 | 71.79% | 219,024 | 49,960 |
| simpleqa_verified | 81/120 | 67.50% | 414,828 | 63,245 |
| alfworld | 35/78 | 44.87% | 299,172 | 42,868 |
| dacode | 22/71 | 30.99% | 277,919 | 58,832 |
| humaneval | 6/7 | 85.71% | 21,172 | 4,919 |

## Evidence coverage and sanitization

Results are under [`../results/iam6/`](../results/iam6/) and actual run logs under [`../logs/iam6/`](../logs/iam6/).

- `predictions.jsonl`: all 1,444 scored predictions in sampled order, keyed by trace ID; structured prediction fields, scoring ground truth, scores, timestamps, durations and usage retained.
- `ordered_ids.txt`, `manifest.json`, `preserved_subset_500_ids.txt`: ordered cohort, release/output checksums, and unchanged separate 500-ID manifest.
- `summary.json`: overall and per-benchmark denominators, accuracy, usage, missing/failure/duplicate/parse-warning IDs and retry counts.
- `http-attempts.jsonl`: all 1,468 sanitized actual HTTP attempts. Exactly one HTTP 200 per final ID; one historical 402, 21 rate limits (429), and two transport interruptions. The successful run had 23 SDK retry attempts, plus the explicit retry after billing was fixed. `historical-402.json` preserves the failed placeholder, excluded from final skip/scoring logic.
- `scorer-tests.jsonl`, `scorer-alternates.json`, `prompt-validation.json`, `installed-source-verification.json`: all 1,444 scorer round-trip checks, accepted-alternates check, prompt checks, and hashes of 22 installed evaluator source files matching the pinned upstream source.
- Logs retain actual progress, rates, failures, final totals, first success, original 402, full dry-run, scorer checks and completed-resume check. The initial default scorer discovery failure for absent multimodal `pixelcraft` is included alongside the passing text-scoped checks.
- `publication.json`: explicit field exclusions and original evidence hashes. `checksums.json`: hashes of every published evidence file, log and helper except itself.

Raw model responses, model explanation fields (`prediction.reason`), ground-truth explanatory notes, full prompts/trajectories, duplicate checkpoint copies, private paths/hostnames and process metadata are excluded. No private reasoning text or credential values are included. Logs only replace the local artifact root with `<RUN_ROOT>` remove ANSI color escapes, and normalize trailing blank lines. All retained prediction fields and all sanitized logs were compared against the originals before publication. Original local artifacts remain unchanged. Because raw prose is excluded, this package supports independent rescoring, not re-parsing of the original raw responses.

The five historical MATH smoke rows already in this repository remain separate (4/5; 48,868 input / 6,814 output tokens). Two IDs overlap the new cohort, as recorded in the manifest; smoke usage is not added to these totals. The successful first retry was copied into the final store and skipped by the full run: it is counted once. Non-success attempts provided no token usage, so the totals cannot include unreported provider work before transport interruptions and are not invoice totals.

## Offline verification

Run from the repository root. The first command uses only Python's standard library; `--rescore` also needs the pinned evaluator.

```sh
python3 whowhen_pro/iam6/verify.py
python3.11 -m venv .venv
.venv/bin/pip install -r whowhen_pro/requirements.txt
.venv/bin/python whowhen_pro/iam6/verify.py --rescore
```

Verification checks file hashes, all IDs/order, exact counts, per-benchmark totals, token usage, parser warnings, the historical failure, actual request settings, retry outcomes and exactly one successful response per final ID. With `--rescore`, it recomputes every stored score from the retained labels using the pinned authors' scorer.

## Reconstruct inputs without duplicating the dataset

The run used Python 3.11.15, project `75ee8a3fd1be61c9e186c03dfd255ff450bc129a`, and authors' evaluator `2c0d925a224a0a207cdd9669ffed5db911d19abd`. Dataset: [Leoxx/whowhen_pro](https://huggingface.co/datasets/Leoxx/whowhen_pro), release `data/text.jsonl`, 6,257 rows, SHA256 `51403bfd1b6570d0a9f8e62d25a50aa62504cb1264c33a3627ead893b7e2dd51`. Taxonomy SHA256 `f5d77edee84622e025519c31404a5b741ff4e008171392e35df0cceebd41d140`.

Download those two files into a local release directory, for example `whowhen-pro/release/data/text.jsonl` and `whowhen-pro/release/taxonomy.yaml`. The reconstruction script rejects any checksum change. No moving upstream branch is trusted without hash verification.

```sh
.venv/bin/python whowhen_pro/iam6/reconstruct.py \
  --source whowhen-pro/release --destination whowhen-pro/iam6-replay/frozen
.venv/bin/python whowhen_pro/iam6/prepare_prompts.py --run-root whowhen-pro/iam6-replay
.venv/bin/python -m whowhen_eval.run \
  --model openai/openai/gpt-oss-120b:deepinfra --modality text \
  --temperature 0 --max-tokens 8192 \
  --data-root whowhen-pro/iam6-replay/frozen --out whowhen-pro/iam6-replay/results --dry-run
```

Reconstruction samples release-ordered rows with Python 3.11 `random.Random(0).sample(rows,1444)`, verifies every ordered ID, and preserves the original row bytes. Frozen text SHA256: `fc2036111305c6ec471fa2bc6f526edcc8338e727ab6688d6f425d448cf3177f`; ordered IDs SHA256: `4b8b4bbd21ea2e04b458727a44b6f450a6667598dcbbd0881c2b14b4820b07be`. Existing destinations are never overwritten.

## Recorded execution and optional replay

No inference was performed to prepare this publication. The completed run used closed-book All-at-Once, model argument `openai/openai/gpt-oss-120b:deepinfra`, temperature 0, output cap 8192, no reasoning-effort override, and full-run concurrency 8. Every logged request confirms the wire model `openai/gpt-oss-120b:deepinfra`, temperature 0.0 and max_tokens 8192 at the Hugging Face router.

`execution/launch.py`, `execution/guarded-run.py` and `execution/instrumentation/sitecustomize.py` are portable versions of the actual execution helpers. The HTTP instrumentation is unchanged. The launcher replaces a local cache-token loader with `OPENAI_API_KEY` supplied by the environment; `IAM6_RUN_ROOT` replaces the machine-specific directory. The guard initializes the attempt log for fresh replay directories. Its lock and stop-on-401/402/403 behavior are retained. These scripts execute the installed authors' module; they do not replace its evaluation logic.

For a separately authorized paid replay, supply the HF credential through the environment without storing it in a tracked file. After the offline steps above:

```sh
export IAM6_RUN_ROOT="$PWD/whowhen-pro/iam6-replay"
# OPENAI_API_KEY must already be supplied through the environment.
.venv/bin/python whowhen_pro/iam6/execution/guarded-run.py
```

The exact historical sequence was a one-ID probe, a 402 stop, a separately stored retry after billing was resolved, then a full run seeded only with that successful row. Full-run log: 1,443 done, 1 skipped, 0 failed. Final offline resume check: 0 done, 1,444 skipped, 0 failed. Do not blindly resume a directory containing failed placeholders: the upstream runner skips any stored ID, including errors. Preserve failed attempts separately and seed only successful IDs into a clean final output directory; do not use `--no-resume` on existing outputs. The guard may leave interrupted in-flight IDs missing on a refusal; reconcile by ID before resuming. Unparseable successful answers stay in the denominator as wrong rather than being retried for a better score.

## Release terms and attribution

The [dataset card](https://huggingface.co/datasets/Leoxx/whowhen_pro/blob/main/README.md) declares **CC BY 4.0**, checked December 10, 2026. Retained ground-truth labels are attributed to Jiale Liu, Huajun Xi, Shaokun Zhang, Yifan Zeng, Tianwei Yue, Chi Wang, Jian Kang, Qingyun Wu and Huazheng Wang, *Who&When Pro: Can LLMs Really Attribute Failures in AI Agents?* (2026). See the [paper](https://arxiv.org/abs/2607.09996) and [CC BY 4.0 license](https://creativecommons.org/licenses/by/4.0/). The label selection and omitted explanatory notes are the modifications in this package; source trajectories are not redistributed.

The [pinned evaluator metadata](https://github.com/ag2ai/whowhen_pro/blob/2c0d925a224a0a207cdd9669ffed5db911d19abd/pyproject.toml) declares MIT. It is installed as a dependency rather than vendored here. The original benchmark release's upstream source/material terms continue to apply; this evidence package does not relicense them.
