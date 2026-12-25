# Experimental protocol (pre-specified; nothing run yet)

**Evidence categories used in all reports:** [E] existing frozen-project evidence; [N] new results from this work; [H] hypothesis; [L] literature-supported claim. At present there are no [N] results.

## Model selection (CV on development scenarios)
28 development scenarios (frozen train + validation), K=5 scenario-grouped folds (`data/folds.py`, seed 20260). Each fold has exactly one benign scenario; attack scenarios are spread by family key.
Fold k: evaluate = fold k, early-stop = fold k+1, train = remaining three folds. Imbalance: `pos_weight = n_benign/n_attack` of the training fold; class counts per fold are reported.
Because the Benign3 fold has only 42 / 16 benign sequences at L=5 / 10, **pooled out-of-fold predictions and per-scenario tables are the primary summaries, not fold-averaged macro-F1.**
Early stopping monitors the early-stop fold loss. Final models: refit on all development scenarios, fixed epochs = median best epoch of that cell's CV folds, no early stopping, preprocessing refit on development data.
The frozen test split (7 scenarios) is touched only by `run_final_cell` after `final_test.approved` exists: never for architecture, hyper-parameter, threshold (fixed 0.5), length selection or early stopping.

## Experiments (see experiments/*.py; dry runs only so far)
1 temporal comparison (8 models x network/radio/multimodal x L{5,10} x 5 seeds x 5 folds = 1,200 CV fits); 2 fusion ablation (early vs late vs adaptive); 3 robustness (pre-registered, below);
4 length: L=20/30 exploratory; 5 few-shot (optional, disabled); 6 UE-count confounding; 7 one-second-gap sensitivity.

## Experiment 6: UE-count confounding (investigation, not an assumption)
Feature sets: (1) full 61; (2) network 29 + radio means 8 = 37 (radio std/min/max removed); (3) radio means only (8) -- interpretation note: "multimodal input using only radio KPI means" is ambiguous; if it
means network + radio means it is identical to (2), so (3) is implemented as radio-only means to give a distinct probe, and (2) covers network + means; (4) network only (29).
Complementary diagnostic (planned, not yet implemented): predict `ue_count` / `radio_n_ue_reporting` from each set with scenario-grouped CV to quantify how much UE-count information each set carries.
Interpretation rule: similar performance without spread columns -> no evidence of reliance; drop only when spread removed -> consistent with (not proof of) a UE-count shortcut.

## Statistics
Unit = scenario. Report per seed, per scenario, mean +- SD over seeds, stratified scenario-cluster bootstrap intervals (coarse with 7 test clusters; benign FPR has one cluster -> no interval is meaningful), exact paired sign-flip tests over scenarios (minimum attainable p = 2/2^n), effect sizes (mean paired difference, d_z). Seeds capture initialisation variance only. No significance claim from window counts; no FPR generalisation from Benign4.

## Robustness
Synthetic standardised-feature perturbations only (see `robustness/temporal_attacks.py`); not physical attacks. Pre-registered table: `configs/robustness_preregistration.csv`, summary in `reports/robustness_preregistration.md`. Hypotheses [H]: temporal state may help against short manipulation, may be vulnerable to persistent manipulated history, may or may not recover -- none is assumed; HiSPA-type state poisoning in language models is literature context, not evidence for telemetry.


## Addendum (corrective stage)
Capacity: the 7 baselines/controls are parameter-matched to ~23k (analytic counts only); Mamba is the anchor; dual-stream models reported separately. Early stopping: one policy for all models (abs min_delta 1e-4, patience 12, no smoothing, <=100 epochs). Seeding: models are seeded before construction. Regularisation: Experiment 8 protocol (`regularization_protocol.md`) is proposed, unapproved. Final-refit epochs: `training/final_epochs.py` from CV records only.
