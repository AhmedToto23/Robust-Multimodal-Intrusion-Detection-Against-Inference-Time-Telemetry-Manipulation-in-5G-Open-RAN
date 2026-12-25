# Payload-feature ablation (experiment P1, 2026-12-25)

Classical models with and without `tcp_payload_mean`, on the folds and settings of notebooks 08 and 09. Intact data only; no manipulation. Produced by `tools/run_payload_ablation.py`.

| File | Content |
|---|---|
| `runs.csv` | 252 fits with confusion counts |
| `scenarios.csv` | accuracy per scenario |
| `single_feature_rules.csv` | best one-threshold rule per feature, chosen on training data |
| `config.json` | settings and library versions |

## Findings

1. **Control.** With the feature, 110 of 126 runs repeat the stored error counts exactly. The rest, all tree models, differ by at most 2.3% of windows (PortScan: 2 of 8). The cause was not investigated; a different library version is likely.
2. **Official split.** Five of six model and input combinations are unchanged within 0.002 recall. Network-only gradient boosting falls from macro-F1 0.994 to 0.870, because it misses 90 of 100 windows of DDOSTCP1.
3. **Unseen attacks.** Several results drop sharply: multimodal random forest 0.805 to 0.374 (DoS unseen), multimodal gradient boosting 0.742 to 0.527 (DDoS unseen), network gradient boosting 300 to 4 of 362 windows (TCP DoS unseen).
4. **Benign holdouts.** Mean false-positive rate stays below 0.7% in both variants.

## Limits

One seed per model. All benign data still come from one day, so high scores without the feature do not prove that attack behaviour was learned. The `no_DDoS` fold is identical to the 2025-04-03 date fold. Deep models were not retrained.
