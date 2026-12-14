# Can a Mac Mini reconstruct the NeuNeu training inputs?

**Decision — keep the single-seed submission.** The M6 Mini with 16 GiB unified memory can reconstruct a training prefix. The current sequential workflow would miss the deadline even under an optimistic prefix-only scenario. Seek existing loss caches or trained predictors before paying for new training.

## Measured on December 13, 2026

We used [DCLM-Baseline 90M at step 7,500, default seed](https://huggingface.co/allenai/DataDecide-dclm-baseline-90M/tree/09d5cebfc8ca2b66af1e4099dcfecdd87d36fb9f) and WebOrganizer shard 141. The base model seed is distinct from the predictor training seed. No C4 accuracy, loss or model weights entered this benchmark. [Appendix A](https://arxiv.org/pdf/2601.19831v3) reserves C4 for evaluation and samples random spans during predictor training. This prefix tests throughput only.

| Phase | Measurement |
| --- | ---: |
| Download and verify model and config | 498,041,197 bytes in 9.78 s |
| Local setup and input checks | 0.71 s |
| Precompute word mapping | 5.15 s |
| Load model and compute losses on Metal | 60.23 s |
| Convert and save 256,000 finite word losses | 0.018 s, 1,024,128 bytes |
| Local reconstruction before CPU check | 66.11 s |
| Full process including CPU check, excluding download | 67.59 s |
| macOS peak memory footprint | 6.74 GiB |
| Peak resident set / sampled Metal allocation | 1.32 GiB / 3.74 GiB |

Memory measures overlap. The model loader emitted an hf_olmo/olmo compatibility warning. The existing [loss routine](../../c4-series/anchor.py) sets the checkpoint normalization epsilon explicitly. CPU and Metal agreed on the first document within 0.000103 nats maximum absolute error over 1,023 valid positions, with one matching terminal NaN. This checks device consistency under the same loader. We lack an independent author loss reference for DCLM.

The existing conversion uses original document ranges against concatenated losses capped at 1,024 tokens per document. Computing 362,933 positions from 624 documents covered 498 mapping ranges. Validate full-shard boundary handling before any training. The word prefix stays outside Git.

## Capacity scenario

[Grid](grid.txt) columns are size, positive default branch count, last step, step-7500 revision and safetensors bytes, from the six public DCLM-Baseline model repositories. Branch presence does not ensure matching accuracy scores. Applying those 218 checkpoints to all 24 training datasets gives 5,232 checkpoint passes. The paper does not specify this exact grid.

- At the measured 90M load and forward rate for every size, one fixed prefix per checkpoint takes 87.5 hours serially. Actual larger models generally cost more.
- Scaling this phase by 7,232,576 / 362,933 token positions suggests about 20 minutes per 90M full shard or 72.7 days at that rate for all sizes. Scaling includes model load, which is fixed, and ignores changes in padding and throughput. This is a scenario, not a measured full-shard runtime.
- Transferring every checkpoint once at the sampled per-size weight sizes implies 12.02 TB cumulative traffic. Streaming avoids storing all weights. Keeping all raw float32 losses would require 151.4 GB before word conversion, exceeding the 108 GiB free at start.
- These projections exclude network time, downstream score alignment, predictor training and retries. Caches can be shared by all five predictor seeds. No cloud spend or predictor training occurred.

## Repeat locally

Use the [pinned environment](../../submission/space/README.md) with R set to the author checkout at e57a940682c4f8bccf0137ac41bde39a82dbb6d8. Run from the `neuneu/` directory with Python 3.12, assertions enabled and Metal available. The benchmark reuses the existing tokenizer and shard when present. The download timer covers checkpoint files only.

```sh
export PYTHONPATH="$PWD/c4-series:$R"
P="$R/.venv/bin/python"
B=$(mktemp -d)
D="$B/shared"
"$P" benchmarks/iam34/prepare.py "$B" "$D"
/usr/bin/time -l "$P" -u benchmarks/iam34/measure.py "$B" "$D"
"$P" benchmarks/iam34/estimate.py
```

The estimate reads the committed [metrics](metrics.json). Compare a fresh run in `$B/metrics.json` with the [original process log](run.log) and [download receipt](download.json).
