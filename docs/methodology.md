# Methodology: Trust-Aware Multimodal Fusion

This document describes what is implemented in `trust_fusion.py` and `07_trust_aware_fusion.ipynb`, and reports numbers from the CSV files in `Results/trust_aware_fusion/`.

**Notebook name.** The work specification calls the defence notebook `06_trust_aware_fusion.ipynb`. In the repository it is `07_trust_aware_fusion.ipynb`, because `06` is the attack notebook. Some text inside notebook 07 still uses the old name.

**Statements in notebook 07 that need care.** The notebook is kept as run. Its "18 saved checkpoints" are 18 files that hold 90 trained models. Its ablation heading calls the dropout indicator "essential"; the results show that removing it changes each mean by at most 0.0012 and matters mainly for complete dropout of the radio block (0.964 to 0.926).

## 1. Question

Can trust-aware adaptive fusion reduce the effect of inference-time telemetry manipulation compared with standard multimodal fusion?

## 2. Data, split and base models

- Unit of analysis: a 1-second window. Network and radio telemetry are aligned by UTC second only. No packet-to-UE correspondence is claimed.
- Features: 29 network and 32 radio (61 for early fusion).
- Split: by scenario, from `Results/split_manifest.csv`. Train 2,702 windows (22 scenarios), validation 635 (6), test 802 (7). The test set has 573 attack and 229 benign windows.
- Preprocessing: the saved training median imputation and standardisation. `z` below is a standardised feature vector.
- Models: saved checkpoints for 6 architectures (MLP, 1D CNN, LSTM, GRU, residual MLP, FT-Transformer), 3 inputs (network, radio, both) and 5 seeds (101, 202, 303, 404, 505). Nothing is retrained. The notebook checks that each checkpoint reproduces its saved test probabilities within 1e-6 and excludes any that do not.

Compared systems: network-only, radio-only, early fusion (one model on all features), uniform late fusion (0.5/0.5) and trust-aware fusion.

## 3. Threat model

22 synthetic, label-independent perturbations (attack seed 20260), applied in standardised feature space to every test window, targeting the network block, the radio block, or both.

| Family | Settings |
|---|---|
| Gaussian noise | σ = 0.1, 0.25, 0.5, 1.0 |
| Positive bias, negative bias (25% of features) | ±0.5, ±1, ±2 |
| Scaling (25% of features) | ×0.5, ×2, ×4 |
| Feature corruption (replaced by random values) | 10%, 25%, 50% of features |
| Partial dropout (set to training median) | 25%, 50% of features |
| Complete dropout | 100% of features |
| Combined noise, bias and corruption | low, medium, high |

The proposal also lists gradual sensor drift, stale-data replay, and corruption levels of 5–30% of observations. These are **not implemented**.

## 4. Trust estimation

One estimator per modality, fitted on clean training data.

### 4.1 Raw indicators (F = number of features)

| Indicator | Definition |
|---|---|
| Mahalanobis | sqrt((z − μ)ᵀ Σ⁻¹ (z − μ) / F), with μ and Σ⁻¹ from Ledoit-Wolf shrinkage |
| Tail | mean of the k largest \|z_j − med_j\| / s_j, k = ceil(0.15 F); s_j is a robust scale (floor 0.1) |
| Dropout | Σ_j h_j u_j / Σ_j u_j, where h_j = 1 if \|z_j − imputed median_j\| ≤ 1e-4 |
| Confidence | H(p) = −p log₂p − (1 − p) log₂(1 − p) |

The dropout weight is u_j = −ln p_j, with p_j = (training matches of feature j + 1) / (n + 2). Features that often equal their median therefore count for little.

The confidence indicator is the entropy of a single prediction. It does not measure instability under repeated or perturbed predictions.

### 4.2 Anomaly score and trust

For each indicator, with q and s taken from its clean training distribution:

    e = max(0, (raw − q) / s)

q is the 0.90 quantile (0.95 for dropout). s is IQR / 1.349, with fallbacks to MAD, standard deviation, then 1. Large values are compressed: e' = e if e ≤ 10, else 10 + ln(1 + e − 10).

    A = 0.35 e'_mahalanobis + 0.25 e'_tail + 0.25 e'_dropout + 0.15 e'_confidence

    β_eff = β (1 + γ |P_N − P_R|),   γ = 1
    T_N = exp(−β_eff A_N),   T_R = exp(−β_eff A_R)

Disagreement between modalities only sharpens an existing anomaly. If A = 0, trust stays 1.

## 5. Fusion and abstention

    P_F = (π_N T_N P_N + π_R T_R P_R) / (π_N T_N + π_R T_R + ε),   π_N = π_R = 1,  ε = 1e-8

If both weights are practically zero, P_F is the plain mean of P_N and P_R. A window is **uncertain** if T_N < τ_unc and T_R < τ_unc. The forced decision (P_F ≥ 0.5) is always produced and is what the main metrics use. Selective metrics score only the windows not marked uncertain.

## 6. Calibration

The main method uses clean validation data only, separately for each architecture and seed.

1. q95 = max(95th percentile of A_N, 95th percentile of A_R, 0.15).
2. β = −ln(0.75) / q95, limited to [0.35, 3.0].
3. Compute T_N and T_R on validation with β_eff.
4. τ_unc = 0.85 × (1st percentile of max(T_N, T_R)), limited to [0.05, 0.45].

### Calibration hit its limits

Counted in `validation_calibration_summary.csv` (30 runs):

| Parameter | Runs at a limit |
|---|---|
| β at the lower limit 0.35 | **30 of 30** |
| τ_unc at the upper limit 0.45 | **16 of 30** (CNN 5, LSTM 5, GRU 4, FT-Transformer 2) |
| τ_unc at the lower limit 0.05 | 0 of 30 |

The unclipped β would have been about 0.08–0.09. In practice β is a fixed value of 0.35 set by the limit, not a value learned from validation, and should be described that way.

Settings are stored in `trust_config.yaml`. Its `beta` and `tau_unc` entries are starting values that calibration replaces.

## 7. Ablation and sensitivity

Ablations change the indicator weights or γ and reuse the β and τ_unc of the full method (no recalibration).

| Variant | Weights (Mahalanobis, tail, dropout, confidence), γ | Clean | Network | Radio | Both |
|---|---|---|---|---|---|
| Full | 0.35, 0.25, 0.25, 0.15; 1 | 0.9961 | 0.9940 | 0.9829 | 0.9075 |
| No disagreement gate | same; 0 | 0.9961 | 0.9943 | 0.9838 | 0.9083 |
| No dropout indicator | 0.45, 0.35, 0, 0.20; 1 | 0.9960 | 0.9938 | 0.9817 | 0.9071 |
| No confidence | 0.40, 0.30, 0.30, 0; 1 | 0.9950 | 0.9932 | 0.9743 | 0.8930 |
| Mahalanobis only | 1, 0, 0, 0; 1 | 0.9946 | 0.9927 | 0.9716 | 0.8808 |
| Tail only | 0, 1, 0, 0; 1 | 0.9896 | 0.9718 | 0.9613 | 0.8937 |
| Dropout only | 0, 0, 1, 0; 1 | 0.9956 | 0.9688 | 0.9713 | 0.9050 |
| Confidence only | 0, 0, 0, 1; 1 | 0.9976 | 0.9742 | 0.9789 | 0.9121 |
| Validation-stress calibrated | β, γ chosen on attacked validation data | 0.9960 | 0.9943 | 0.9833 | 0.9068 |

Values are mean macro-F1 (`ablation_results.csv`). The validation-stress variant uses 6 attacks on validation data (seed 90901) and is not the main method.

The disagreement gate gives no measurable benefit. There is no separate ablation that switches off only the network or only the radio trust estimator.

Sensitivity sweeps over β and τ_unc use one seed per architecture **on the test set**. They are descriptive only and must not be used to choose values.

### Version 2: per-modality calibration (comparison only)

Version 1, described above, is the main method. Version 2 is a later variant by Hesham Kamh from the branch `hopes-and-prayers`. It calibrates one β per modality, applies the disagreement term only to the more anomalous modality, and lowers τ_unc.

| Manipulated | Version 1 | Version 2 | Scenarios where version 2 is better |
|---|---|---|---|
| None | 0.9961 | 0.9964 | - |
| Network | 0.9940 | 0.9944 | 4 of 7 |
| Radio | 0.9829 | 0.9724 | 4 of 7 |
| Both | 0.9075 | 0.8772 | 0 of 7 |

It was designed after the test results of version 1 were known, so the comparison is exploratory. The new disagreement term gives the same fused score as the old one; the drop comes from the per-modality β. Records: [`Results/trust_aware_fusion_v2/`](../Results/trust_aware_fusion_v2/README.md).

## 8. Metrics

Accuracy, precision, recall, F1, macro-F1, ROC-AUC, PR-AUC, false-positive and false-negative rate, change from clean, abstention rate and selective macro-F1. Also:

- ESR (evasion success rate): share of attack windows detected on clean data that are missed after manipulation.
- CMIA: share of windows where the manipulated modality gets the lower trust (single-modality attacks only).
- Latency per window on a single CPU thread.

## 9. Summary of results

Mean macro-F1 over architectures, seeds and attacks:

| Condition | Early fusion | Uniform late | Trust-aware | Trust-aware abstention |
|---|---|---|---|---|
| Clean | 0.9929 | 0.9962 | 0.9961 | 0.4% |
| Network attacked | 0.9417 | 0.9662 | 0.9940 | 0.8% |
| Radio attacked | 0.9770 | 0.9735 | 0.9829 | 13.0% |
| Both attacked | 0.8951 | 0.9084 | 0.9075 | 56.0% |

- Trust-aware fusion helps under network attacks (7 of 7 test scenarios). The small mean gain under radio attacks is not consistent: over early fusion it appears in 2 of 6 architectures. See `docs/evidence/VERIFICATION.md`.
- It does not help the forced decision when both are attacked. It abstains on more than half of the windows there.
- On clean data its false-positive rate is 1.09%, against 0.03% for uniform late fusion.

## 10. Limitations

- **7 test scenarios, only 1 of them benign.** The false-positive rate rests on one benign scenario, and windows within a scenario are not independent.
- **5 seeds.** Seeds vary model training, not the data.
- **UTC-second alignment only.** The clocks may differ by a few seconds. No packet-to-UE correspondence.
- **Synthetic attacks in standardised feature space.** They are not validated physical attacks. No claim of real-world 5G/O-RAN robustness is made.
- **Session confounding.** All benign data comes from one capture date (`Results/diagnostics/summary.md`), and a single network feature separates the classes on the official test split.
- **Unseen attack superfamilies.** Detection degrades sharply when DoS or DDoS is left out of training, with or without trust-aware fusion. Uniform late fusion has the higher recall in both cases (`Results/trust_fusion_shift/summary.md`).

## 11. Reproducibility caveats

- The committed folder holds `defense_results.csv`, `ablation_results.csv` and `research_results.md`. Until 2026-12-25 notebook 07 saved the same tables as `trust_fusion_results_summary.csv`, `ablation_results_per_seed.csv` and `trust_fusion_report.md`; the files were probably renamed by hand, which the team should confirm. The notebook code now uses the committed names. Its saved outputs are from the earlier run and still show the old names.
- `trust_config.yaml` was checked field by field against the values previously hard-coded in the notebook. The notebook was first re-executed end to end after the change on 2026-12-25: all confusion counts are equal, some ROC-AUC and PR-AUC values differ by up to 0.0087 (`docs/evidence/R1_NOTEBOOK07_RERUN.md`).
- A partial run in a different environment (PyTorch 2.5.1 CPU with MKL; the repository records 2.15.0+cpu) showed probability differences up to 3.115e-06, above the notebook's 1e-6 tolerance. At that tolerance 87 of 90 checkpoints pass. In the locked environment (`requirements-lock.txt`) all 90 pass with 1, 4 and 6 CPU threads; the largest difference is 2.2e-07 (`docs/evidence/MODEL_REPRODUCTION.md`).
- `trust_config.yaml` adds a dependency on **PyYAML**.
