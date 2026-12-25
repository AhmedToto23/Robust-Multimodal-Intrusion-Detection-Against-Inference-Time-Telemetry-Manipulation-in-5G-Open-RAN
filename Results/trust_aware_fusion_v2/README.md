# Trust-aware fusion, version 2 (comparison only)

**The main method of the paper is version 1 in `Results/trust_aware_fusion/`.** This folder keeps a later variant by Hesham Kamh so that it can be reported as an ablation.

The files are unchanged copies from commit `95629fd` on the branch `hopes-and-prayers`. Only `trust_fusion.py` was renamed, to `trust_fusion_v2.py`. The large ablation table, the sensitivity and latency tables, the figures and the notebook stay on that branch.

## What differs from version 1

- one decay rate per modality, set from the 95th percentile of the clean validation anomaly
- the disagreement term acts only on the more anomalous modality
- a lower abstention threshold

## Notes for readers

- Mean macro-F1 with both streams manipulated is 0.8772, against 0.9075 for version 1. The paired comparison is in `docs/evidence/VERIFICATION.md`.
- The new disagreement term gives the same fused score as the old one, because the score depends only on the ratio of the two trust values. `tests/test_trust_fusion.py` checks this.
- The Wilcoxon p-values in `trust_fusion_report.md` treat 132 architecture and manipulation pairs as independent. They all use the same seven scenarios, so the paper does not use them.
- Version 2 was designed after the test results of version 1 were known. Do not use this test set to tune either version further.
