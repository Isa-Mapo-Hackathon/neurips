# NeurIPS 2026 Paper Reproductions

Team workspace for the [NeurIPS 2026 ML Intern Reproductions hackathon](https://huggingface.co/Neurips-2026-MLIntern-Repro).

## Candidate papers

| Paper | Research question |
|---|---|
| [Who&When Pro](https://arxiv.org/abs/2607.09996) | Can execution logs reveal which agent caused a task to fail and at which step? |
| [AutoSaddler](https://arxiv.org/abs/2608.23041) | Can changes to an agent's tools and workflow, guided by logs from failed runs, improve its success rate on new tasks? |
| [CALI](https://arxiv.org/abs/2601.23026) | Can we identify the cause of an anomaly and tell whether it stems from a measurement error or a change in the system itself? |
| [C-GRPO](https://arxiv.org/abs/2611.05591) | Can varying the number of answers sampled per math problem reduce the total number of training samples while preserving accuracy? |
| [Neural Neural Scaling Laws (NeuNeu)](https://arxiv.org/abs/2601.19831) | How accurately can early training data predict a model's performance on downstream tasks later in training? |
| [Rational Tuning of LLM Cascades](https://arxiv.org/abs/2501.09345) | With 30 or fewer labeled examples, can modeling a cascade's errors probabilistically pick better escalation thresholds than Bayesian optimization, giving a better error vs. cost tradeoff? |
| [ProSearch](https://arxiv.org/abs/2610.41396) | When a search must meet several constraints at once, does reranking the top 100 candidates improve retrieval quality (nDCG@10) over first-stage retrieval alone? |

## Completed runs

- [Who&When Pro IAM-6: 1,444-trace All-at-Once text baseline](whowhen_pro/iam6/README.md) — scored predictions, manifests, sanitized logs, retry history, and offline verification.
