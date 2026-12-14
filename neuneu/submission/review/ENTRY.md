# Public artifacts and verification

[Report](https://huggingface.co/spaces/MapoTofu9/neuneu-c4) · [Prediction challenge](https://mapotofu9-neuneu-c4.static.hf.space/challenge.html) · [Results dataset](https://huggingface.co/datasets/MapoTofu9/neuneu-c4-results) · [Redacted replay trace](https://huggingface.co/datasets/MapoTofu9/neuneu-c4-trace) · [GitHub](https://github.com/Isa-Mapo-Hackathon/neurips/tree/main/neuneu)

Paper 2601.19831, *Neural Neural Scaling Laws*, Figure 3a. **The full result is inconclusive.** The report covers one predictor seed and six DataDecide C4 sizes. The [trace audit](TRACE-AUDIT.md) describes the dedicated rerun and the external reconstruction steps.

The paired test set covers 8,910 held-out accuracy values across 66 tasks and six available C4 sizes. Equally weighting sizes gives 1.928471 pp MAE for the released NeuNeu seed and 3.196479 pp for LC-PFN. The public 750M series stops at step 26,250. The full comparison needs other held-out settings, predictor seeds and baselines. The dedicated session replays from cached inputs and verifies the six anchors, including four reconstructed by a separate Metal process on the host. The logs document both the failed attempt and recovery. Earlier development conversations and some unsaved terminal output are unavailable. The seven native custom_tool_call events have matching results. The form may flag their format.

A separate Logistic study uses measured future Pile validation losses. On 8,778 shared targets, MAE was 1.933 pp for NeuNeu versus 2.475 pp for Logistic. The different loss source limits comparison to the paper. The session also refits the Logistic models after a recorded path correction.

## Local verification

The primary dataset archive retains its original hash. The updated Space includes the separate Logistic study. The extracted dataset scorer reproduced the reported averages. The eight offline form checks passed for code, environment, results, logs, machine-readable results, exact environment, secrets and personal data. The form samples files. These checks cannot certify complete log coverage, trace acceptance, ownership, publication or eligibility.

From the `neuneu/` directory, download the [pinned form checker](https://huggingface.co/spaces/Neurips-2026-MLIntern-Repro/neurips26-submission-form/blob/e0b3469024e9fd3032a117211775a4cda88f78f2/checks.py) and run the following. The test verifies the checker hash before loading it.

```sh
work=$(mktemp -d)
curl -fsSL https://huggingface.co/spaces/Neurips-2026-MLIntern-Repro/neurips26-submission-form/raw/e0b3469024e9fd3032a117211775a4cda88f78f2/checks.py -o "$work/checks.py"
python3.12 submission/package_review.py "$work/packages"
tar -xzf "$work/packages/space-review.tar.gz" -C "$work"
tar -xzf "$work/packages/open-artifact-review.tar.gz" -C "$work"
python3.12 tests/check_form_offline.py "$work/checks.py" "$work/space"
python3.12 "$work/open-artifact/score.py" "$work/open-artifact/data/paired.csv" "$work/open-artifact/schedule.json"
```
