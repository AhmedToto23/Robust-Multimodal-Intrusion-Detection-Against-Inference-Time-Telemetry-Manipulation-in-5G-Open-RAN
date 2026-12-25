# Regularisation study protocol (PROPOSED -- not approved, not run)
> Companion note on interpretation and limits: `regularization_study_note.md`.

## Why (evidence from the 24 pilot fits, development data only, pre-matching widths) [N]
- Near-zero training loss is universal: median train loss at the restored epoch 9e-4; median early-stop-fold validation loss 2.4e-2, i.e. a train/validation loss ratio of ~15 (range 0.5-79). In absolute terms the loss gap is small.
- The meaningful gap is **scenario-level**: on dev evaluation fold 0 (L=10) every model is perfect on 4 of 5 scenarios but TCP2 accuracy ranges 0.07-0.79 across models, and TemporalMamba gives 0.75 (seed 101) vs 0.10 (seed 202). The early-stop-fold loss does not see this (fold 1's early-stop loss reaches 9e-6). So the loss on one early-stop fold is a weak guide to cross-scenario generalisation and seed variance is large.
- TCN and Transformer reach their best validation loss at epochs 1-4 (train loss still 0.03-0.28), then validation loss rises 2-5x: they start overfitting to training scenarios almost immediately. Pilot dropout was 0.1 for temporal models and 0.3 for the MLP controls (an uncontrolled difference).
These are diagnostics of a few fits; they motivate the study but do not establish causes.

## Design (identical for every architecture; development data only)
Architectures: the 8 single-stream models (matched widths, recommended stopping rule). Input multimodal (61), L=10. Folds: scenario-grouped CV with a different fold seed (31415) than Experiment 1 (20260). Seeds: 2 (101, 202). No final refits, no test scenarios, no robustness.
| Config | dropout | weight decay | lr |
|---|---|---|---|
| C0 baseline | 0.1 | 1e-4 | 1e-3 |
| C1 | 0.3 | 1e-4 | 1e-3 |
| C2 | 0.1 | 1e-2 | 1e-3 |
| C3 | 0.1 | 1e-4 | 3e-4 |
| C4 | 0.3 | 1e-2 | 3e-4 |
`dropout` is set explicitly on every model (including the MLP controls, whose pilot default was 0.3). Budget: 5 x 8 x 5 folds x 2 seeds = **400 CV fits**. Other regularisers (label smoothing, input noise, augmentation, width/depth changes) are out of scope.

## Selection rule (fixed in advance; `training/regularization_selection.py`, unit-tested)
Scenario error = FPR (benign) or 1-recall (attack), averaged over seeds. Score E = 0.5*mean(benign errors) + 0.5*mean(attack errors); unit = scenario. Per architecture keep C0 unless another config has lower E **and** its paired improvement over C0 exceeds 2 stratified-cluster-bootstrap SEs; among qualifying configs the lowest E wins. Measured false-selection rate under pure noise: 1/40 (a 1-SE rule: ~40%, which is why it was rejected). Selection is per architecture from the same grid with the same budget (equal tuning effort). **Approved by the project owner:** per-architecture selection is the decision of record; a single common configuration is reported as a SECONDARY comparison, defined before any result exists as follows: apply the identical rule to the architecture-averaged per-scenario errors (same 2-SE paired stratified-cluster-bootstrap criterion against C0). Experiment 8 is approved as pre-registered (8 architectures x 5 configurations x 5 folds x seeds 101/202, multimodal, L=10, fold seed 31415, 400 development-only CV fits); neither the grid nor the selection rule may change after results are seen. The selected configuration is **not** claimed to be universally optimal and is **transferred without independent tuning** to other sequence lengths, feature groups and (for the dual-stream models, which are not in the grid) to other architectures.
The chosen configuration is then frozen before Experiment 1. Because the study and Experiment 1 use the same 28 development scenarios (different fold partitions), later CV scores of tuned configurations are mildly optimistic; the frozen test split stays untouched and this caveat will be stated.

## Budget estimate (sandbox CPU, unmeasured for lr 3e-4)
TemporalMamba: 30 fits at ~70 s (C0-C2) + 20 fits at ~140-210 s (C3-C4 assume 2-3x more epochs) = 1.4-1.8 h. Seven other models ~24 s per (config, fold, seed) set x 50 = 0.34 h, +~0.1 h for the lr 3e-4 configs. **Total ~2 sandbox CPU-hours (range 1.5-3).**
