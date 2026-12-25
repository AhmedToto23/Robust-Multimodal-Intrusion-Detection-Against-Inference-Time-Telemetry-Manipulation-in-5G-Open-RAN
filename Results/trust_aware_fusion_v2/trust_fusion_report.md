# Trust-Aware Multimodal Fusion — Experimental Report

**Project:** *When One Sensor Lies: Robust Multimodal Intrusion Detection Against Inference-Time Telemetry Manipulation in 5G Open RAN*

> All perturbations are synthetic, label-independent stress tests in standardised feature space (`ATTACK_SEED = 20260`). Reliability estimators were fitted strictly on `train` (2,702 windows) and calibrated strictly on clean `validation` (635 windows); `test` (802 windows) was never used for fitting or tuning.

## 1. Clean-Data Performance (RQ5)

| method | accuracy | macro_f1 | recall | fpr | pr_auc | abstain_rate |
|---|---|---|---|---|---|---|
| network_only | 0.9676 | 0.9635 | 0.9564 | 0.0044 | 0.9995 | n/a |
| radio_only | 0.9936 | 0.9922 | 0.9978 | 0.0167 | 0.9984 | n/a |
| early_fusion | 0.9941 | 0.9929 | 0.9933 | 0.0038 | 0.9999 | n/a |
| uniform_late_fusion | 0.9968 | 0.9962 | 0.9957 | 0.0003 | 1.0000 | n/a |
| trust_aware_fusion | 0.9970 | 0.9964 | 0.9994 | 0.0089 | 1.0000 | 0.0000 |

## 2. Overall Robustness Under Telemetry Manipulation (RQ4)

| attack_target | method | macro_f1 | delta_macro_f1 | recall | fpr | esr | cmia | abstain_rate | selective_macro_f1 |
|---|---|---|---|---|---|---|---|---|---|
| both | early_fusion | 0.8951 | -0.0978 | 0.9471 | 0.1382 | 0.0500 | n/a | n/a | n/a |
| both | network_only | 0.8586 | -0.1049 | 0.8956 | 0.1365 | 0.0824 | n/a | n/a | n/a |
| both | radio_only | 0.8822 | -0.1100 | 0.9072 | 0.1116 | 0.0917 | n/a | n/a | n/a |
| both | trust_aware_fusion | 0.8772 | -0.1191 | 0.9125 | 0.1241 | 0.0872 | n/a | 0.0666 | 0.8884 |
| both | uniform_late_fusion | 0.9084 | -0.0878 | 0.9312 | 0.0803 | 0.0662 | n/a | n/a | n/a |
| network | early_fusion | 0.9417 | -0.0512 | 0.9754 | 0.0912 | 0.0212 | n/a | n/a | n/a |
| network | network_only | 0.8586 | -0.1049 | 0.8956 | 0.1365 | 0.0824 | n/a | n/a | n/a |
| network | radio_only | 0.9922 | 0.0000 | 0.9978 | 0.0167 | 0.0000 | n/a | n/a | n/a |
| network | trust_aware_fusion | 0.9944 | -0.0020 | 0.9987 | 0.0129 | 0.0011 | 0.9156 | 0.0000 | 0.9944 |
| network | uniform_late_fusion | 0.9662 | -0.0299 | 0.9699 | 0.0227 | 0.0275 | n/a | n/a | n/a |
| radio | early_fusion | 0.9770 | -0.0159 | 0.9772 | 0.0119 | 0.0182 | n/a | n/a | n/a |
| radio | network_only | 0.9635 | 0.0000 | 0.9564 | 0.0044 | 0.0000 | n/a | n/a | n/a |
| radio | radio_only | 0.8822 | -0.1100 | 0.9072 | 0.1116 | 0.0917 | n/a | n/a | n/a |
| radio | trust_aware_fusion | 0.9724 | -0.0240 | 0.9678 | 0.0048 | 0.0317 | 0.9051 | 0.0010 | 0.9723 |
| radio | uniform_late_fusion | 0.9735 | -0.0227 | 0.9711 | 0.0077 | 0.0252 | n/a | n/a | n/a |

## 3. Ablation Study Summary

| ablation | clean | network | radio | both |
|---|---|---|---|---|
| confidence_only | 0.9971 | 0.9734 | 0.9745 | 0.9059 |
| dropout_only | 0.9952 | 0.9676 | 0.9700 | 0.9076 |
| equal_weights | 0.9967 | 0.9944 | 0.9766 | 0.8937 |
| full_trust | 0.9964 | 0.9944 | 0.9724 | 0.8772 |
| input_only_no_confidence | 0.9953 | 0.9933 | 0.9697 | 0.8695 |
| mahalanobis_only | 0.9944 | 0.9915 | 0.9666 | 0.8623 |
| mahalanobis_plus_confidence | 0.9967 | 0.9936 | 0.9715 | 0.8778 |
| no_disagreement_gate | 0.9965 | 0.9945 | 0.9736 | 0.8809 |
| no_dropout_indicator | 0.9963 | 0.9940 | 0.9727 | 0.8781 |
| symmetric_disagreement_gate | 0.9964 | 0.9944 | 0.9724 | 0.8772 |
| tail_only | 0.9898 | 0.9721 | 0.9619 | 0.8948 |
| validation_stress_calibrated | 0.9967 | 0.9944 | 0.9767 | 0.8826 |

## 4. Inference Latency Benchmark (CPU, single-thread, RQ5)

| architecture | early_fusion_us_per_window | trust_scoring_us_per_window | trust_fusion_total_us_per_window | overhead_vs_early_ratio | trust_overhead_vs_late_pct | stream_early_us_mean | stream_trust_total_us_mean | stream_trust_total_us_p95 |
|---|---|---|---|---|---|---|---|---|
| mlp | 2.06 | 2.11 | 5.70 | 2.77 | 58.82 | 212.56 | 623.14 | 689.91 |
| cnn | 40.47 | 2.50 | 42.47 | 1.05 | 6.26 | 395.53 | 777.22 | 849.81 |
| lstm | 59.04 | 2.23 | 65.51 | 1.11 | 3.53 | 451.01 | 895.45 | 978.62 |
| gru | 77.23 | 2.59 | 66.13 | 0.86 | 4.08 | 1484.55 | 1958.95 | 2199.41 |
| resmlp | 2.89 | 2.36 | 7.81 | 2.70 | 43.17 | 388.50 | 981.26 | 1251.10 |
| ft_transformer | 398.33 | 2.17 | 348.54 | 0.87 | 0.63 | 709.66 | 1381.28 | 1535.69 |

## 5. Per-Modality Validation Calibration Summary

| architecture | val_q95_anomaly_net | val_q95_anomaly_rad | val_scale_net | val_scale_rad | beta_base | beta_net_calibrated | beta_rad_calibrated | beta_calibrated | tau_unc_raw | tau_unc_calibrated | val_q_alpha_trust_net | val_q_alpha_trust_rad | clean_val_trust_net_mean | clean_val_trust_rad_mean | clean_val_weight_net_mean | clean_val_weight_rad_mean | clean_val_abstain_rate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| cnn | 3.3174 | 1.3503 | 3.3174 | 1.3503 | 0.6931 | 0.2093 | 0.5135 | 0.3614 | 0.1801 | 0.1801 | 0.3158 | 0.2119 | 0.8563 | 0.9365 | 0.4763 | 0.5237 | 0.0000 |
| ft_transformer | 3.1817 | 1.5945 | 3.1817 | 1.5945 | 0.6931 | 0.2179 | 0.4408 | 0.3293 | 0.2177 | 0.2177 | 0.3261 | 0.2670 | 0.8753 | 0.9314 | 0.4836 | 0.5164 | 0.0000 |
| gru | 3.1861 | 1.5352 | 3.1861 | 1.5352 | 0.6931 | 0.2176 | 0.4585 | 0.3380 | 0.2148 | 0.2148 | 0.3935 | 0.2527 | 0.8704 | 0.9322 | 0.4813 | 0.5187 | 0.0000 |
| lstm | 3.1818 | 1.3859 | 3.1818 | 1.3859 | 0.6931 | 0.2178 | 0.5023 | 0.3601 | 0.1871 | 0.1871 | 0.3954 | 0.2202 | 0.8699 | 0.9308 | 0.4823 | 0.5177 | 0.0000 |
| mlp | 3.2095 | 1.9144 | 3.2095 | 1.9144 | 0.6931 | 0.2160 | 0.3622 | 0.2891 | 0.2798 | 0.2798 | 0.3961 | 0.3291 | 0.8743 | 0.9253 | 0.4848 | 0.5152 | 0.0000 |
| resmlp | 3.2030 | 1.9122 | 3.2030 | 1.9122 | 0.6931 | 0.2164 | 0.3643 | 0.2903 | 0.2746 | 0.2746 | 0.3764 | 0.3283 | 0.8699 | 0.9226 | 0.4842 | 0.5158 | 0.0000 |

## 6. Paired Statistical Tests

| attack_target | baseline | n_pairs | delta_macro_f1_mean | delta_macro_f1_ci95_lo | delta_macro_f1_ci95_hi | wilcoxon_p_macro_f1 | wins_f1 | ties_f1 | losses_f1 | delta_esr_mean | delta_esr_ci95_lo | delta_esr_ci95_hi | wilcoxon_p_esr |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| network | early_fusion | 132 | 0.0527 | 0.0398 | 0.0665 | 0.0000 | 94 | 0 | 38 | -0.0201 | -0.0268 | -0.0143 | 0.0000 |
| network | uniform_late_fusion | 132 | 0.0281 | 0.0203 | 0.0372 | 0.0000 | 81 | 0 | 51 | -0.0265 | -0.0356 | -0.0190 | 0.0000 |
| radio | early_fusion | 132 | -0.0047 | -0.0092 | 0.0003 | 0.0000 | 31 | 0 | 101 | 0.0134 | 0.0065 | 0.0201 | 0.0000 |
| radio | uniform_late_fusion | 132 | -0.0011 | -0.0089 | 0.0070 | 0.0080 | 45 | 2 | 85 | 0.0065 | -0.0023 | 0.0158 | 0.0000 |
| both | early_fusion | 132 | -0.0179 | -0.0293 | -0.0077 | 0.0001 | 43 | 4 | 85 | 0.0373 | 0.0179 | 0.0592 | 0.0000 |
| both | uniform_late_fusion | 132 | -0.0311 | -0.0393 | -0.0235 | 0.0000 | 24 | 6 | 102 | 0.0210 | 0.0100 | 0.0322 | 0.0000 |

## 7. Limitations

* Only 35 scenarios exist in total; the test partition contains 1 benign scenario (229 benign windows, 573 attack windows), so test FPR resolution is 1/229.
* Test scenario `PortScan1` contains only 2 windows, so unweighted scenario averages weight it equally with 229-window scenarios; window-weighted summaries should be reported alongside scenario-unweighted summaries.
* Capture date/session is confounded with class in the underlying dataset; scenario-based splitting does not eliminate session confounding.
* All manipulations are synthetic stress tests in standardised space and are not validated physical 5G O-RAN attacks.
* When BOTH sensors are severely corrupted simultaneously, no honest modality remains to recover ground truth; the uncertainty fallback is intended to abstain rather than force an unreliable prediction.