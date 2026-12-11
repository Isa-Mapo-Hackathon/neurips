> Current execution update: owner e638 cleared continuation under the USD 50 cumulative local-ledger ceiling, and Home subsequently authorized bounded concurrency in the same evaluator. See [CONCURRENCY.md](CONCURRENCY.md). The counts and suspension narrative below describe the preserved historical eight-response snapshot; final publication is pending. Historical provider billing remains provisional.

# Continuation controls — paid admission currently suspended

The owner approved **USD 50 total**, including the original **USD 0.0331324**, leaving at most **USD 49.9668676** at authorization. Home then explicitly granted IAM-7 capacity to this same WSL worker. No credits or account changes are authorized. Home subsequently suspended all paid admission pending Doug re-review; the budget authorization does not override that suspension. Eight responses are now saved/scored, and 1436 IDs remain missing.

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

Eighteen offline tests pass, including an end-to-end coordinator test with the real pinned evaluator and an in-memory HTTP boundary. The tests verify reservation exists before the mocked send, the retained wrong ID is skipped, only the next ordered ID is saved, and the exact original bytes are preserved. The missing-store/override regression first failed seven cases at the credential boundary before the fix. See `../results/iam7/guard-verification.json` and `../logs/iam7/guard-tests.log`. Tests make no provider request; the end-to-end test requires the hash-pinned local release and otherwise reports a skip.

Only after Home explicitly relays re-review approval and the suspension marker is cleared under that authority, from the original checkout:

```sh
IAM7_OWNER_CONTINUATION_APPROVED=1 \
IAM7_RUN_ROOT="$PWD/whowhen-pro/iam7-glm5" \
  .venv/bin/python whowhen_pro/iam7/execution/guarded-run.py
```

`IAM7_STOP_AFTER=1` may be added to stop after the first newly saved response for the required checkpoint; it changes only run length. It cannot override model, settings, cohort, output or resume behavior. `progress.json` reports completed/missing counts, actual spend and reserved liability after each saved response. Never delete/reset `budget.sqlite3`, `budget.initialized`, HTTP logs or retained results; never start a second evaluator.

## Re-review fixes and verified pause

Home's pause occurred with seven saved results and an eighth request in flight. SIGINT cancelled the serial coroutine, the already-running HTTP thread archived and settled the eighth response, then the process exited. The lock is available. Offline reconciliation recovered `kramabench_smolagents_0068` from its existing archive; all eight results were validated with the pinned parser/scorer. Actual spend is USD 0.1801496 and outstanding liability is zero. No ninth admission occurred. Historical exact transport-level redirect hops were not captured; eight guarded admissions and eight settlements are evidenced, without claiming a retroactive exact lower-level dispatch count.

The actual `httpx.Client.send` invocation now forces `follow_redirects=False`, overriding both client defaults and caller kwargs. A 3xx is an uncertain attempt: its reservation stays durable and no retry/restart is allowed. The regression uses a redirect-enabled client and caller; it proves exactly one mock transport dispatch and a blocked restart.

Before skipping any settled ID, archived response content is reparsed with the pinned parser and scored against the frozen ground truth. Model, framework, benchmark, protocol, usage, error state and the full saved prediction must match. A durable canonical saved-record digest also detects metadata changes. Future response hashes are part of the settled ledger audit; legacy archives are checked against preserved metadata and pinned during offline reconciliation. Missing or altered archives/results stop before credentials or provider preflight. A crash after settlement but before saving requires explicit offline recovery, never rebilling.

The `PAID_INFERENCE_SUSPENDED` marker is checked by both launcher and transport gate before reservation/send. It remains present. Passing tests does not clear it or authorize paid continuation.

Offline recovery performed here:

```sh
.venv/bin/python whowhen_pro/iam7/reconcile.py \
  --run-root whowhen-pro/iam7-glm5 --recover-missing
```

This command makes no model request, acquires the evaluator lock, requires the suspension marker, verifies input/source hashes, preserves existing result bytes and reconciles ledger charges. It records an interrupted response's unknown duration as null rather than inventing one. Evidence: `pause-status.json`, `reconciliation.json`, `budget-ledger.json`, `rereview-tests.log` and `guard-verification.json`.
