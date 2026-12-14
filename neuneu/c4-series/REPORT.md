# Six-size C4 forecast comparison

Across all six public DataDecide C4 sizes, released seed-0 NeuNeu scored **1.9285 pp MAE** and LC-PFN scored **3.1965 pp** with equal weight per size. The difference was **1.2680 pp** across 8,910 target observations. NeuNeu had lower MAE in 337 of 396 task/size pairs, with 0 ties. The independently recomputed scores are in [the six-size summary](evidence/six-size-summary.json).

| C4 size | Context + future per task | Last context step | Targets (66 tasks) | NeuNeu MAE, pp | LC-PFN MAE, pp | NeuNeu task wins |
|---|---:|---:|---:|---:|---:|---:|
| 90M | 5 + 16 | 7,500 | 1,056 | 1.9216 | 3.6029 | 59 |
| 150M | 7 + 23 | 8,750 | 1,518 | 1.8237 | 3.2306 | 58 |
| 300M | 8 + 28 | 10,000 | 1,848 | 2.0274 | 3.2192 | 56 |
| 530M | 9 + 32 | 11,250 | 2,112 | 1.9387 | 3.1433 | 58 |
| 750M | 5 + 16 | 6,250 | 1,056 | 1.7391 | 3.0593 | 60 |
| 1B | 6 + 20 | 15,000 | 1,320 | 2.1203 | 2.9236 | 46 |

Pooling all individual targets gives 1.9387 pp for NeuNeu and 3.1859 pp for LC-PFN. It gives greater weight to sizes with longer held-out trajectories. Both methods used exactly the same observed accuracies and target keys within every size.

### Four newly reconstructed settings

| Size | Anchor revision | Unscored default revisions | Last scored step | ARC-Easy smoke MAE, NeuNeu / LC-PFN (pp) |
|---|---|---|---:|---:|
| 150M | [b61dd5478](https://huggingface.co/allenai/DataDecide-c4-150M/tree/b61dd5478385356647536bb847bca8829150849d) | 38,157 | 37,500 | 2.1309 / 2.2299 |
| 530M | [176b8778e](https://huggingface.co/allenai/DataDecide-c4-530M/tree/176b8778e7891f8d269bd21ae33cd8fbee98645d) | 52,500, 53,750, 55,000, 56,250, 57,500, 57,776 | 51,250 | 1.0194 / 2.2750 |
| 750M | [9da6e0091](https://huggingface.co/allenai/DataDecide-c4-750M/tree/9da6e0091d6b626465ab8483d17be86165772c01) | 30 later branches, 27,500 to 63,589 | 26,250 | 1.7400 / 2.0772 |
| 1B | [911e51e32](https://huggingface.co/allenai/DataDecide-c4-1B/tree/911e51e32f2f38a2cc08cff8fd76e10305450e80) | 55,000, 60,000 | 69,369 | 0.7681 / 2.1383 |

Each size had all 66 task names, and all public score steps had corresponding model revisions. Step zero was excluded from context and targets at every size. The 750M series stops at 26,250 because the public accuracy series ends there. Predicting beyond that point would provide no observed target for MAE.

### Local resource use

| Size | Anchor weights (GB) | Download (s) | Anchor reconstruction (s) | Anchor peak RSS / macOS footprint (GB) | Full NeuNeu / LC-PFN (s) |
|---|---:|---:|---:|---:|---:|
| 150M | 0.76 | 17.78 | 71.14 | 1.26 / 7.70 | 13.13 / 1.06 |
| 530M | 2.39 | 58.44 | 159.46 | 0.83 / 9.17 | 17.55 / 0.99 |
| 750M | 3.03 | 61.27 | 187.99 | 0.97 / 9.66 | 9.01 / 1.01 |
| 1B | 5.12 | 110.19 | 282.70 | 0.97 / 11.60 | 11.16 / 1.00 |

The runs used one local model at a time. Each new anchor required 362,933 LM token positions. NeuNeu received 256,000 word probabilities derived from the resulting losses. LC-PFN used the prefix accuracies and step schedule. Model-specific manifests, hashes, raw predictions, exclusions, score tables and stage logs sit under `evidence/<size>`. [Methods and replay commands](METHOD.md)

### What the result supports

The published C4 panel reports 1.92 pp for NeuNeu and 3.29 pp for LC-PFN. At the displayed precision this reconstruction gives 1.93 and 3.20 pp. The original C4 inclusion manifest and LC-PFN version remain unverified, and the NeuNeu panel aggregates five predictor seeds. This experiment verifies the paired comparison for one predictor seed and the observable six-size C4 subset. Figure 3a also requires DCLM, Pythia and OLMo-Hybrid settings, Logistic, BNSL, NoLoss and Average baselines, and the neural seed variation. Its overall claim remains inconclusive. [Figure 3a](https://arxiv.org/html/2601.19831v3#S2.F3)
