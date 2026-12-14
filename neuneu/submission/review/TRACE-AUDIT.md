# Trace audit

## [Dedicated rerun](https://huggingface.co/datasets/MapoTofu9/neuneu-c4-trace)

One dedicated Codex CLI session spans three turns. Its three prompts match the replay instructions exactly. All nine visible assistant messages matched the separate CLI event stream. This trace contains no owner chat. The filtered export has 33 native records, seven tool calls and seven results with no unmatched IDs, no clipping markers and no privacy pattern hits. Its SHA-256 is `b1aebfc7b4b6e858ec4ac55745766f9f1aa3c2cd9021b7423d257a6b01f35912`. The public copy removes local paths and session, message and turn identifiers. It retains tool call IDs to match each request to its result. The raw original stays private.

The six shell commands exited 0, 1, 0, 0, 1 and 0. The [replay helpers](../space/trace-replay/README.md) and [execution logs](../space/logs/index.html) document both recoveries. The first failed command attempted Metal at 150M. Four larger anchors were rebuilt by a separate local host process, then independently verified inside the session. The other failure was a schedule path error in the offline Logistic wrapper. Its complete error output was captured before the corrected retry.

We verified six schedule and anchor fingerprints, the [8,910-row CSV](../open-artifact/data/paired.csv) and all seven Logistic evidence files byte for byte. The independent scores matched. The updated Space links 170 logs, including 43 recovered historical logs and 32 from the dedicated reconstruction and forecast run. Uncaptured historical output remains unavailable.

The public form's optional tool-name heuristic misses native Codex custom tool calls. The export preserves their original names. The trace covers the new replay from cached inputs, with external host work disclosed. Organizer acceptance is unconfirmed.

## Earlier runs

An earlier inference-only run returned a timing utility error after completing the forecasts. A fresh run with working timing permissions reproduced all rows. [Timing error](logs/timing-permission-failure.log) · [Successful run](logs/dedicated-rerun.log) · [Metrics](rerun-metrics.json)

The public trace covers the dedicated reconstruction and forecast replay. It excludes earlier sessions, setup, downloads and unsaved historical output.
