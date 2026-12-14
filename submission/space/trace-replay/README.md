# Local trace replay helpers

These files are the actual driver scripts used for the dedicated trace. For a new public-data run, use the [Space instructions](../README.md). These helpers assume previously downloaded inputs. They contain no chat or session export.

The run used the two archives from an earlier local revision. SHA-256 digests were `30f66f01d1837cb9b72dd5976b43129b6d20a5abd5a6e8d7bee464bd32f7fec8` for the Space and `3d2792acefd2306086baec188de104c274383b5289238954a309b1447a14f9d8` for the dataset. The new logs were added later. Their archive checks therefore refer to the earlier archives.

## Inputs

Use a new working directory with the scripts here at its root, the two extracted directories named `space` and `open-artifact`, and the following folders or symlinks under `inputs`.

| Name | Contents |
| --- | --- |
| author | Pinned NeuNeu checkout, seed-0 checkpoint, 300M anchor and Python environment |
| lc | LC-PFN model.pt and its env/bin/python |
| small | 90M and 300M model directories, neox tokenizer and shard 141 arrays under shard |
| large | Four larger checkpoints, each under SIZE/SIZE |
| align | SIZE/alignment.json for six sizes plus 300M/anchor.npy from the authors |
| parquet | ppl.parquet and four training score shards named as in the source receipts |

The launch directory and input links are local. No public release should include those directories. The offline Logistic script reads cached file metadata from the pinned source receipts and the schedule from the extracted Space. The model, optimizer and scoring logic are unchanged.

## Execution sequence

Run `bash rerun-local.sh prepare` to verify the inputs and run the CPU control. Then run `bash rerun-local.sh anchors` to rebuild 90M on CPU and the four larger models on Metal. The 300M anchor comes from the release. On a machine where Metal is accessible these two commands suffice for preprocessing.

In the recorded session the second command stopped at the first Metal call. The Mini ran `bash metal.sh` separately on the host with combined driver output saved to `logs/metal-driver.log`. The dedicated session ran `inputs/author/.venv/bin/python -u check-anchors.py` to wait for that host run and check every anchor digest. These recovery steps apply only to that failure. The host process has separate logs and was outside the native Codex tool stream.

After the hashes match, run `bash rerun-local.sh predict` and `bash rerun-local.sh logistic` to regenerate the paired CSV, independently score it and check both alternative Logistic fits against the recorded summary. Exact comparisons are specific to the measured environment.

The first offline Logistic invocation looked for the schedule one directory too high. Its [stderr and stdout](../logs/reconstruction/logs/fit-path-failure.log) were saved before correcting the path and retrying. The bundled offline script contains the correction. The terminal driver redirects Python output to files, so the failed fit returned no text directly to the terminal.
