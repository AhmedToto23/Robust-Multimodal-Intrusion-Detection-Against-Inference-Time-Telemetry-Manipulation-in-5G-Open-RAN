# Experiment status

"Evidence" names the record that supports the result. Checks marked V are recomputed by `tools/verify_results.py`.

| Experiment | Status | Evidence |
|---|---|---|
| Classical baselines, three inputs | Complete, V | `Results/baseline_results.csv`, `*_test_predictions.csv`, `Results/Models/` |
| Deep comparison, 90 runs | Complete, V; all 90 checkpoints reproduce their clean predictions | `Results/deep_learning_comparison/` |
| Inference-time manipulation, 3,300 evaluations | Complete, V from stored confusion counts. The per-window table (256 MB) is not in Git. | `Results/inference_time_attacks_release/`, `Results/attack_audit/` |
| Individual and simultaneous manipulation | Complete, V (same records) | as above |
| Trust-aware fusion, ablations | Complete, V | `Results/trust_aware_fusion/` |
| Trust-aware fusion, version 2 (per-modality calibration) | Complete, V; reported as an ablation, not as the main method | `Results/trust_aware_fusion_v2/` |
| Confounding and unseen-group diagnostics | Complete; committed outputs, not rerun | `Results/diagnostics/`, `Results/temporal_diagnostics/` |
| Fusion under unseen attack groups | Complete; committed outputs, not rerun | `Results/trust_fusion_shift/` |
| Payload-feature ablation (P1), 252 fits | Complete, V; classical models on intact data only | `Results/payload_ablation_v1/` |
| Bounded-attack framework | **Never run as an experiment.** Design, unit tests and small validation-only smoke tests exist. Its own final report says NO-GO. | `Results/bounded_attack_experiments/PHASE2H_INFRASTRUCTURE_REPORT.md` |
| Mamba RC1 / RC2 | Documents, checksums and test logs only; the archives are not in Git | `docs/mamba/`, `manifests/` |
| Mamba Experiment 8, 400 fits | Complete and closed, V in part | `reports/experiment_8/` |
| Mamba Experiment 1, 1,200 fits | **Proposed only** | `reports/experiment_1/` |

Notebook 07 used to write `trust_fusion_results_summary.csv`, `ablation_results_per_seed.csv` and `trust_fusion_report.md`, and its saved outputs still show these names. The committed files, and the notebook code since 2026-12-25, use the names `defense_results.csv`, `ablation_results.csv` and `research_results.md`; the values match the per-seed records.
