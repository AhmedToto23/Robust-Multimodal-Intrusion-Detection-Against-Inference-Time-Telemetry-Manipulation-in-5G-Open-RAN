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
| trust_aware_fusion | 0.9966 | 0.9959 | 0.9992 | 0.0098 | 0.9999 | 0.0003 |

## 2. Overall Robustness Under Telemetry Manipulation (RQ4)

| attack_target | method | macro_f1 | delta_macro_f1 | recall | fpr | esr | cmia | abstain_rate | selective_macro_f1 |
|---|---|---|---|---|---|---|---|---|---|
| both | early_fusion | 0.8951 | -0.0978 | 0.9471 | 0.1382 | 0.0500 | n/a | n/a | n/a |
| both | network_only | 0.8586 | -0.1049 | 0.8956 | 0.1365 | 0.0824 | n/a | n/a | n/a |
| both | radio_only | 0.8822 | -0.1100 | 0.9072 | 0.1116 | 0.0917 | n/a | n/a | n/a |
| both | trust_aware_fusion | 0.8966 | -0.0992 | 0.9260 | 0.1010 | 0.0735 | n/a | 0.2870 | 0.9056 |
| both | uniform_late_fusion | 0.9084 | -0.0878 | 0.9312 | 0.0803 | 0.0662 | n/a | n/a | n/a |
| network | early_fusion | 0.9417 | -0.0512 | 0.9754 | 0.0912 | 0.0212 | n/a | n/a | n/a |
| network | network_only | 0.8586 | -0.1049 | 0.8956 | 0.1365 | 0.0824 | n/a | n/a | n/a |
| network | radio_only | 0.9922 | 0.0000 | 0.9978 | 0.0167 | 0.0000 | n/a | n/a | n/a |
| network | trust_aware_fusion | 0.9939 | -0.0020 | 0.9982 | 0.0129 | 0.0015 | 0.9152 | 0.0016 | 0.9942 |
| network | uniform_late_fusion | 0.9662 | -0.0299 | 0.9699 | 0.0227 | 0.0275 | n/a | n/a | n/a |
| radio | early_fusion | 0.9770 | -0.0159 | 0.9772 | 0.0119 | 0.0182 | n/a | n/a | n/a |
| radio | network_only | 0.9635 | 0.0000 | 0.9564 | 0.0044 | 0.0000 | n/a | n/a | n/a |
| radio | radio_only | 0.8822 | -0.1100 | 0.9072 | 0.1116 | 0.0917 | n/a | n/a | n/a |
| radio | trust_aware_fusion | 0.9808 | -0.0151 | 0.9790 | 0.0058 | 0.0202 | 0.8768 | 0.0408 | 0.9824 |
| radio | uniform_late_fusion | 0.9735 | -0.0227 | 0.9711 | 0.0077 | 0.0252 | n/a | n/a | n/a |

## 3. Ablation Study Summary

| ablation | clean | network | radio | both | both_abstain_rate | both_selective_f1 |
|---|---|---|---|---|---|---|
| confidence_only | 0.9971 | 0.9732 | 0.9752 | 0.9084 | 0.0154 | 0.9135 |
| dropout_only | 0.9954 | 0.9679 | 0.9702 | 0.9077 | 0.0930 | 0.9308 |
| equal_weights | 0.9959 | 0.9938 | 0.9815 | 0.9008 | 0.2566 | 0.9215 |
| full_trust | 0.9959 | 0.9939 | 0.9808 | 0.8966 | 0.2870 | 0.9057 |
| input_only_no_confidence | 0.9949 | 0.9934 | 0.9702 | 0.8774 | 0.1894 | 0.8974 |
| mahalanobis_only | 0.9951 | 0.9922 | 0.9680 | 0.8680 | 0.0000 | 0.8680 |
| mahalanobis_plus_confidence | 0.9967 | 0.9935 | 0.9818 | 0.8976 | 0.1466 | 0.9030 |
| no_disagreement_gate | 0.9959 | 0.9941 | 0.9820 | 0.8983 | 0.2870 | 0.9068 |
| no_dropout_indicator | 0.9958 | 0.9934 | 0.9801 | 0.8967 | 0.2016 | 0.8851 |
| no_dual_damping | 0.9959 | 0.9939 | 0.9782 | 0.8895 | 0.2870 | 0.9046 |
| no_per_indicator_val_norm | 0.9966 | 0.9946 | 0.9769 | 0.8884 | 0.2033 | 0.8957 |
| symmetric_disagreement_gate | 0.9959 | 0.9939 | 0.9782 | 0.8895 | 0.3531 | 0.9420 |
| tail_only | 0.9910 | 0.9732 | 0.9639 | 0.8987 | 0.0006 | 0.8987 |
| validation_stress_calibrated | 0.9957 | 0.9937 | 0.9805 | 0.8958 | 0.2933 | 0.9095 |

## 4. Inference Latency Benchmark (CPU, single-thread, RQ5)

| architecture | early_fusion_us_per_window | trust_scoring_us_per_window | trust_fusion_total_us_per_window | overhead_vs_early_ratio | trust_overhead_vs_late_pct | stream_early_us_mean | stream_trust_total_us_mean | stream_trust_total_us_p95 |
|---|---|---|---|---|---|---|---|---|
| mlp | 2.95 | 3.31 | 7.68 | 2.60 | 75.87 | 211.32 | 628.20 | 681.15 |
| cnn | 36.95 | 2.42 | 40.36 | 1.09 | 6.38 | 308.59 | 803.50 | 907.08 |
| lstm | 60.71 | 2.39 | 65.26 | 1.07 | 3.80 | 406.87 | 934.54 | 1065.81 |
| gru | 74.44 | 2.29 | 63.10 | 0.85 | 3.77 | 1586.85 | 2045.54 | 2672.75 |
| resmlp | 2.81 | 2.20 | 7.47 | 2.66 | 41.71 | 389.75 | 984.82 | 1099.24 |
| ft_transformer | 380.70 | 2.27 | 321.64 | 0.84 | 0.71 | 709.36 | 1373.93 | 1509.82 |

## 5. Per-Modality Validation Calibration Summary

| architecture | val_q95_anomaly_net | val_q95_anomaly_rad | val_scale_net | val_scale_rad | val_u_mahal_net | val_u_mahal_rad | val_u_tail_net | val_u_tail_rad | val_u_dropout_net | val_u_dropout_rad | val_u_conf_net | val_u_conf_rad | beta_base | beta_net_calibrated | beta_rad_calibrated | beta_calibrated | tau_unc_raw | tau_unc_calibrated | val_q_alpha_trust_net | val_q_alpha_trust_rad | clean_val_trust_net_mean | clean_val_trust_rad_mean | clean_val_weight_net_mean | clean_val_weight_rad_mean | clean_val_abstain_rate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| cnn | 0.4007 | 0.6807 | 0.4007 | 0.6807 | 9.0863 | 1.8531 | 2.6124 | 2.4763 | 1.0000 | 1.0000 | 7.4265 | 1.0000 | 0.2877 | 0.7317 | 0.4228 | 0.5772 | 0.5658 | 0.5658 | 0.6489 | 0.5875 | 0.9068 | 0.9651 | 0.4839 | 0.5161 | 0.0000 |
| ft_transformer | 0.3515 | 0.7396 | 0.3515 | 0.7396 | 9.0863 | 1.8531 | 2.6124 | 2.4763 | 1.0000 | 1.0000 | 1.0765 | 1.7560 | 0.2877 | 0.8185 | 0.3927 | 0.6056 | 0.5100 | 0.5100 | 0.6611 | 0.5845 | 0.9082 | 0.9616 | 0.4844 | 0.5156 | 0.0003 |
| gru | 0.4292 | 0.7120 | 0.4292 | 0.7120 | 9.0863 | 1.8531 | 2.6124 | 2.4763 | 1.0000 | 1.0000 | 2.0343 | 1.8019 | 0.2877 | 0.6939 | 0.4127 | 0.5533 | 0.5352 | 0.5352 | 0.6268 | 0.5899 | 0.9145 | 0.9623 | 0.4863 | 0.5137 | 0.0003 |
| lstm | 0.3514 | 0.7343 | 0.3514 | 0.7343 | 9.0863 | 1.8531 | 2.6124 | 2.4763 | 1.0000 | 1.0000 | 1.5320 | 1.0330 | 0.2877 | 0.8187 | 0.3964 | 0.6075 | 0.5578 | 0.5578 | 0.6491 | 0.5905 | 0.9035 | 0.9617 | 0.4835 | 0.5165 | 0.0009 |
| mlp | 0.4257 | 0.6037 | 0.4257 | 0.6037 | 9.0863 | 1.8531 | 2.6124 | 2.4763 | 1.0000 | 1.0000 | 1.2013 | 6.3689 | 0.2877 | 0.6772 | 0.4769 | 0.5770 | 0.5521 | 0.5521 | 0.6602 | 0.5679 | 0.9157 | 0.9599 | 0.4879 | 0.5121 | 0.0000 |
| resmlp | 0.3928 | 0.6226 | 0.3928 | 0.6226 | 9.0863 | 1.8531 | 2.6124 | 2.4763 | 1.0000 | 1.0000 | 2.4291 | 7.2681 | 0.2877 | 0.7434 | 0.4621 | 0.6027 | 0.5595 | 0.5595 | 0.6222 | 0.5768 | 0.9066 | 0.9611 | 0.4845 | 0.5155 | 0.0000 |

## 6. Paired Statistical Tests

| attack_target | baseline | n_pairs | delta_macro_f1_mean | delta_macro_f1_ci95_lo | delta_macro_f1_ci95_hi | wilcoxon_p_macro_f1 | wins_f1 | ties_f1 | losses_f1 | delta_esr_mean | delta_esr_ci95_lo | delta_esr_ci95_hi | wilcoxon_p_esr |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| network | early_fusion | 132 | 0.0522 | 0.0394 | 0.0661 | 0.0000 | 93 | 0 | 39 | -0.0197 | -0.0264 | -0.0140 | 0.0000 |
| network | uniform_late_fusion | 132 | 0.0277 | 0.0198 | 0.0366 | 0.0000 | 81 | 0 | 51 | -0.0261 | -0.0352 | -0.0186 | 0.0000 |
| radio | early_fusion | 132 | 0.0037 | -0.0003 | 0.0088 | 0.1708 | 49 | 0 | 83 | 0.0019 | -0.0049 | 0.0073 | 0.0000 |
| radio | uniform_late_fusion | 132 | 0.0073 | 0.0004 | 0.0148 | 0.5481 | 53 | 3 | 76 | -0.0050 | -0.0130 | 0.0029 | 0.0307 |
| both | early_fusion | 132 | 0.0015 | -0.0069 | 0.0102 | 0.3488 | 56 | 4 | 72 | 0.0235 | 0.0051 | 0.0438 | 0.0000 |
| both | uniform_late_fusion | 132 | -0.0118 | -0.0160 | -0.0081 | 0.0000 | 26 | 5 | 101 | 0.0073 | 0.0007 | 0.0141 | 0.0000 |

## 7. Limitations

* Only 35 scenarios exist in total; the test partition contains 1 benign scenario (229 benign windows, 573 attack windows), so test FPR resolution is 1/229.
* Test scenario `PortScan1` contains only 2 windows, so unweighted scenario averages weight it equally with 229-window scenarios; window-weighted summaries should be reported alongside scenario-unweighted summaries.
* Capture date/session is confounded with class in the underlying dataset; scenario-based splitting does not eliminate session confounding.
* All manipulations are synthetic stress tests in standardised space and are not validated physical 5G O-RAN attacks.
* When BOTH sensors are severely corrupted simultaneously, no honest modality remains to recover ground truth; the uncertainty fallback is intended to abstain rather than force an unreliable prediction.