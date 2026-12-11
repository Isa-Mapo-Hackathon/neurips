# Authorized continuation and guard verification

The owner approved **USD 50 total**, including the original **USD 0.0331324**, leaving at most **USD 49.9668676** at authorization. Home then explicitly granted IAM-7 capacity to this same WSL worker. No credits or account changes are authorized. This supersedes the initial cost hold; it does not imply the 1,444-ID evaluation is complete.

Doug's retained-response finding is fixed in `execution/launch.py`. The launcher rejects every CLI override, checks the exact retained `gpqa_debate_0067` response bytes in the selected `results/openai_zai-org_GLM-5_amazon-bedrock/gpqa.jsonl`, and requires that its successful HTTP outcome still has no request error and a wrong exact-step score. Missing, changed or duplicated retained records fail before credential loading or provider requests. Run-root relocation is rejected to prevent accidentally starting a new accounting history. The single evaluator lock is held through preflight, all requests and result persistence.

`execution/continue_run.py` processes frozen IDs serially, skipping every already-saved success. It calls the unchanged pinned authors' `evaluate_one`, so prompt, parser/scorer, temperature 0, cap 8192 and default reasoning remain unchanged. It persists each saved/scored result before advancing. The HTTP guard is imported and installed explicitly; an optional `sitecustomize` import can no longer silently disable it. HTTP responses are durably saved locally before successful charges are settled; response prose is not published. A crash between receipt and saving a scored record blocks continuation until local recovery, rather than rebilling the ID.

## Durable ceiling

`budget.sqlite3` uses SQLite WAL, FULL synchronous commits and integer nanodollars. It seeds the original USD 0.0331324 charge and records a durable reservation **before every HTTP send**, including SDK retry attempts. A persistent initialization marker prevents a missing database from silently resetting the budget. Startup requires settled ledger IDs and saved result IDs to agree.

Each request reserves **USD 0.2289664**: the provider's entire 202,752-token context at USD 1/M input, plus the requested maximum 8,192 output tokens at USD 3.20/M. This intentionally avoids relying on an estimated tokenizer count and over-reserves input. The bound assumes the advertised context/output limits and prices are honored; the public catalogue is rechecked on startup and each response's top-level usage, returned model and reported charge must agree with those limits and prices. Unexpected usage or pricing stops execution and retains the reservation. Provider misbilling beyond an advertised hard bound cannot be prevented by a client-side ledger.

Only a completely accounted HTTP 200 releases unused reserved liability. Transport failures, non-200 responses (including 429), missing/changed cost metadata or interrupted calls leave their full reservation intact. Any outstanding or uncertain reservation blocks all subsequent requests, including SDK retries and restarts. This is deliberately stricter than automatic retrying. Settled trace IDs cannot be billed again. A request is refused when actual charges plus reserved liability plus the next conservative bound would exceed USD 50; the run may stop below USD 50 even if a smaller realized charge might have fit.

The provider's first-response reasoning-token discrepancy remains preserved. Accounting uses top-level input/output tokens and their matching reported cost, never adds nested reasoning tokens a second time, and never silently drops uncertain liability.

## Offline evidence and running

```sh
.venv/bin/python -m unittest discover -s whowhen_pro/iam7/tests -v
.venv/bin/python whowhen_pro/iam7/verify.py
```

Sixteen offline tests pass, including an end-to-end coordinator test with the real pinned evaluator and an in-memory HTTP boundary. The tests verify reservation exists before the mocked send, the retained wrong ID is skipped, only the next ordered ID is saved, and the exact original bytes are preserved. The missing-store/override regression first failed seven cases at the credential boundary before the fix. See `../results/iam7/guard-verification.json` and `../logs/iam7/guard-tests.log`. Tests make no provider request; the end-to-end test requires the hash-pinned local release and otherwise reports a skip.

From the original checkout, with Home's reservation and owner approval in effect:

```sh
IAM7_OWNER_CONTINUATION_APPROVED=1 \
IAM7_RUN_ROOT="$PWD/whowhen-pro/iam7-glm5" \
  .venv/bin/python whowhen_pro/iam7/execution/guarded-run.py
```

`IAM7_STOP_AFTER=1` may be added to stop after the first newly saved response for the required checkpoint; it changes only run length. It cannot override model, settings, cohort, output or resume behavior. `progress.json` reports completed/missing counts, actual spend and reserved liability after each saved response. Never delete/reset `budget.sqlite3`, `budget.initialized`, HTTP logs or retained results; never start a second evaluator.
