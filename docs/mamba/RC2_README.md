# mamba_research -- Temporal multimodal Mamba for 5G Open RAN intrusion detection (isolated from the frozen project)

Status: **release candidate; no experiment grid has been run** (a 24-fit development-only pilot and 2 development-only diagnostics exist under `results/`). Awaiting approval for Experiments 8 and 1. See `reports/release_audit_report.md`, `reports/corrective_stage_report.md`.
Working title (not a novelty claim): *Trust-Aware Temporal Multimodal Mamba for Robust 5G Open RAN Intrusion Detection*. The word "trust-aware" is not used for any model here.

Rules: the frozen repository is read-only (set `MAMBA_REPO_ROOT`); no Git operations; test scenarios untouched until `configs/approvals/final_test.approved` exists; experiments are dry runs unless approved.

```
export MAMBA_REPO_ROOT=/path/to/Robust-Multimodal-Intrusion-Detection-Git
python -m unittest discover -s mamba_research/tests -t .          # run from the directory that contains mamba_research/
python -m mamba_research.experiments.experiment_1_temporal_comparison   # dry run
```
Layout: `data/` sequences, folds, preprocessing, validators; `models/` reference Mamba + baselines + fusion; `training/`; `robustness/` temporal synthetic perturbations + pre-registration; `experiments/`; `tests/`; `results/` (one new directory per run, never overwritten); `reports/`.
