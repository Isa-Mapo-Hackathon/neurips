# Continuation controls — paused for admission-race re-review

Home's hold `msg_5fc447bc5147` is active. The native WSL evaluator exited after draining its admitted calls. There are 380 saved/scored IDs, 250 exact-step matches, USD 5.7019458 settled in the local ledger and zero outstanding liability. The suspension marker remains present. No serial fallback, replacement evaluator or paid request is permitted until Home explicitly clears re-review. Passing tests does not clear that gate.

Owner e638 previously authorized continuing the exact existing route under USD 50 cumulative local-ledger accounting, including all earlier charges and uncertain liabilities. Historical provider billing attribution remains provisional. Home later authorized the bounded-concurrency implementation; see [CONCURRENCY.md](CONCURRENCY.md). No model, provider, input, prompt, scorer, temperature, reasoning setting or output-token cap changed.

The launcher rejects CLI overrides and run-root relocation. It verifies the exact original retained `gpqa_debate_0067` bytes and its successful HTTP response with a wrong score before credentials or provider requests. Every later saved record is also validated against its response archive, frozen ground truth, pinned parser/scorer and durable record digest before skipping. Missing or altered records fail closed; settled-but-unsaved responses require explicit offline recovery, never rebilling. The exclusive evaluator lock spans all work and draining.

SQLite WAL with FULL synchronous commits stores integer nanodollars and a unique attempt for each trace ID. Before sending, an atomic transaction includes all settled charges, all outstanding bounds and the new USD 0.2289664 bound in its USD 50 ceiling check. Only tickets belonging to this live transport may overlap, to a hard maximum of eight. Startup refuses any outstanding liability. Responses are archived and fsynced before settlement; scored records are serialized, fsynced and pinned. Successful siblings are preserved even when another call fails.

The actual HTTP send always disables redirects. Non-200 responses, transport interruption, unknown usage/cost or changed model/pricing preserve their full reservation and stop admission. SDK retries cannot rebill an attempted ID. The per-request bound assumes the advertised 202,752-token input context and 8,192 requested output cap at USD 1/M and USD 3.20/M respectively; startup and responses verify those assumptions. Client accounting is not a final provider invoice.

## Admission and synchronized pause

**A committed reservation is the admission boundary.** The transport acquires its thread mutex, then the cross-process `admission.lock`, then checks the suspension marker immediately before reserving. The external pause command acquires the same file lock and durably writes the marker. Once pause returns, later reservations are forbidden; calls admitted before that boundary may finish and archive their responses. The pause command does not claim that draining is already complete.

```sh
.venv/bin/python whowhen_pro/iam7/execution/pause.py 'Home hold; explicit re-review clearance required'
```

Do not bypass this synchronized command with an unsynchronized marker write during future execution. Do not delete the ledger, initialization marker, archives, result files or suspension marker. A restart additionally requires verified old-process exit, exclusive evaluator-lock acquisition, complete retained-record reconciliation and explicit Home clearance. No paid restart is currently authorized.

The regression deterministically holds the admission mutex, queues a caller with no reservation, sets suspension, then releases the mutex. Before the fix it sent HTTP; after the fix it creates neither a reservation nor a dispatch. Separate checks prove both reservation and durable pause writing hold the same file lock. All 31 offline tests pass, including bounded concurrency, budget races, duplicate IDs, redirects, uncertainty, drain and crash/archive recovery. Tests use local HTTP boundaries and make no paid requests.

```sh
.venv/bin/python -m unittest discover -s whowhen_pro/iam7/tests -v
.venv/bin/python whowhen_pro/iam7/verify.py
```

The first historical interruption recovered `kramabench_smolagents_0068` from its already-paid archive; unknown duration remains null. This latest drain needed no recovery and preserved every completed response. Evidence: `admission-hold-reconciliation.json`, `summary.json`, `budget-ledger.json`, and the sanitized admission-race red/green logs.
