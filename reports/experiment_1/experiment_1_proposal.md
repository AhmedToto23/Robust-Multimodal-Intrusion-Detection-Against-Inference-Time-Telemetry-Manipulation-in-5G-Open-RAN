# Experiment 1 -- PROPOSED SCOPE (documentation only; NOT approved; NOTHING has been executed)
Prepared for review after the closure of Experiment 8. No Experiment 1 code was run, no cell file exists, no approval file exists (`configs/approvals/` contains only the Experiment 8 authorization). Nothing in this document starts, schedules or authorizes anything.

## 1. Purpose
A fair comparison of eight single-stream models on identical consecutive-window sequences, using scenario-grouped cross-validation on the 28 DEVELOPMENT scenarios only: are temporal models better than the current-window and context-averaging controls, and how do TemporalMamba and the other temporal baselines compare at matched capacity (~23k parameters)? It is a development-data comparison, not a final result: no claim about the frozen test split, no robustness claim, and no multimodal-superiority claim comes out of it.

## 2. Scope (the grid as currently coded in `experiments/experiment_1_temporal_comparison.py`)
- **Architectures (8, single-stream):** CurrentWindowMLP, FlattenedMLP, MovingAverageMLP, TemporalGRU, TemporalLSTM, TemporalTCN, TemporalTransformer, TemporalMamba. Dual-stream Mamba variants are NOT in Experiment 1 (they belong to the fusion ablation, Experiment 2) and are reported separately.
- **Inputs (3):** network (29 features), radio (32), multimodal (61). The radio-spread / UE-count probes (37 and 8 features) are Experiment 6, not Experiment 1.
- **Sequence lengths (2):** L=5 and L=10 (primary). L=20/30 are exploratory, have no benign validation sequences, and are excluded.
- **Seeds (5):** 101, 202, 303, 404, 505. **Folds (5):** scenario-grouped, fold seed 20260 (deliberately different from Experiment 8's 31415), evaluate = fold k, early-stop = fold k+1, train = the other three, one benign scenario per fold.
- **Total: 8 x 3 x 2 x 5 x 5 = 1,200 development CV fits** (the code builds exactly 1200 cells).
- **Not part of this scope:** the 240 final refits (all-development fixed-epoch refits), any frozen-test-scenario evaluation, the robustness runner and robustness experiments. Each needs its own separate approval.

## 3. Inputs and preprocessing
Frozen data read-only (`multimodal_dataset_v2.csv`, split manifest, feature metadata; SHA-256 recorded in each run's provenance). Strict gap-free 1-second sequences, causal, target = label of the final window; PortScan1-3 (2/4/2 windows) produce no sequences, so 26 development scenarios are evaluated. Median imputation and standardisation fitted on training-fold windows only; test rows are not even transformed. Parameter-matched widths (target 23,000, +-20%) are computed per input width and L; Mamba (d_model 32, 2 layers) is the unchanged anchor.

## 4. Training configuration
- **Configuration: C0 for all eight architectures** (decision of record of Experiment 8): dropout 0.1, weight decay 1e-4, lr 1e-3, applied identically to every model. Note the repository's default config gives the three MLP controls dropout 0.3; running with C0 means dropout 0.1 for them too, as in Experiment 8. This requires carrying C0 explicitly in the cells (see section 8); as coded today the 1,200 cells carry no hyper-parameter override.
- AdamW, batch 128, gradient clip 1.0, weighted BCE (pos_weight = benign/attack of the training fold), threshold fixed at 0.5. One shared early-stopping policy: min_delta_abs 1e-4, min_delta_rel 0, patience 12, no smoothing, min_epochs 1, max_epochs 100, restore the last counted improvement.

## 5. Evaluation boundaries
- **Development only.** Every fit is evaluated on its own held-out fold of development scenarios; frozen test scenarios are excluded from all rows and transformations (tested).
- **Reported:** pooled out-of-fold macro-F1, accuracy, precision, recall, attack recall, PR-AUC, balanced accuracy and FPR per (model, input, L); per-seed and per-fold results; per-scenario attack recall and benign FPR (every scenario has one class, so per-scenario macro-F1 is undefined); training time, parameters, peak memory; epoch-cap hits listed per fit.
- **Statistics:** unit = scenario. Stratified scenario-cluster bootstrap intervals and exact paired sign-flip tests on per-scenario differences, effect sizes as paired mean differences; seed variance reported separately. Fold-level macro-F1 is not used as a decision metric (the Benign3 fold has 16 benign sequences at L=10). With 5 benign development scenarios, FPR is descriptive only; no FPR generalisation claim.
- **No selection on test data; no threshold tuning; no second round of tuning** inside Experiment 1.

## 6. Resource estimate
Hardware: ONE CPU thread of the authoring sandbox (virtualised, unknown core). This is not a measurement of the user's computer, which is unknown.
- **Measured (Experiment 8, C0, multimodal, L=10, 10 fits per architecture):** mean wall seconds per fit and range below; peak process memory 783-946 MB per fit (median 830 MB; Mamba ~0.91-0.95 GB; mostly the torch import).
- **Extrapolated (not measured):** CV cost = 75 fits per (architecture, L) x measured L=10 mean; L=5 scaled by the micro-benchmark step-time ratio L5/L10 (matched widths, 61 features); network and radio inputs assumed to cost the same as multimodal. Ratios for the tiny models are timing noise but these models cost seconds either way.
| Architecture | mean s/fit (L=10, measured) | range s | L5/L10 step-time ratio | L=10 CV h (75 fits) | L=5 CV h | total CV h (mean) |
|---|---|---|---|---|---|---|
| CurrentWindowMLP | 1.5 | 0.5-3.5 | 1.21 | 0.03 | 0.04 | 0.07 |
| FlattenedMLP | 2.3 | 1.3-3.0 | 1.34 | 0.05 | 0.06 | 0.11 |
| MovingAverageMLP | 1.7 | 1.2-2.4 | 1.06 | 0.04 | 0.04 | 0.07 |
| TemporalGRU | 2.5 | 1.0-5.4 | 0.81 | 0.05 | 0.04 | 0.09 |
| TemporalLSTM | 2.3 | 1.0-6.6 | 0.98 | 0.05 | 0.05 | 0.09 |
| TemporalMamba | 68.0 | 22.9-153.6 | 0.45 | 1.42 | 0.63 | 2.05 |
| TemporalTCN | 2.7 | 1.9-5.8 | 0.84 | 0.06 | 0.05 | 0.10 |
| TemporalTransformer | 11.1 | 5.1-25.7 | 0.49 | 0.23 | 0.11 | 0.35 |
**Experiment 1 CV total: 2.9 sandbox CPU-hours (low 1.1 / mean 2.9 / high 6.5; low/high use each architecture's fastest/slowest measured fit for every fit; add +-30% timing noise).** TemporalMamba is about 70% of it. This agrees with the earlier 3.0 h estimate. The 240 refits (separate approval) would add roughly 0.7 h (rough: ~1.2 x a CV fit each).
- **Your hardware:** unknown. Measure a ratio with `python -m mamba_research.experiments.microbenchmark --quick --compare mamba_research/results/microbench/sandbox_reference_1thread.json` (~1 minute) and multiply. Wall-clock on N cores is about CPU-hours / N only if independent fits run as separate processes (each ~0.8-0.95 GB); no parallel launcher exists yet. Epoch-cap hits (about 11% of fits under C0 in Experiment 8, 5 of 10 for FlattenedMLP) are already inside the measured means.

## 7. Outstanding limitations
1. Scenario-level variance dominates: one scenario (DDOSUDP1) stays near 0.5 error under every configuration; per-scenario reporting is mandatory.
2. Seed variance: with 2 seeds in Experiment 8 the seed gap reached 0.04 (TemporalTCN); 5 seeds help but architecture rankings within about 0.02 balanced error should be treated as unresolved.
3. 9 of 80 C0 fits (L=10) hit the 100-epoch cap (FlattenedMLP 5, TemporalMamba 2, TemporalLSTM 1, TemporalTransformer 1); capped fits are not converged and may be pessimistic. FlattenedMLP's matched hidden layers (68/34 at L=5, 36/18 at L=10) are narrow for a 61*L input. Stopping on a loss plateau yields smaller-margin models.
4. C0 was tuned/selected only at multimodal L=10; its use at L=5 and on network-only/radio-only inputs is a transfer assumption. The weight-decay axis was nearly inert, so the grid says little about it; C1 (dropout 0.3) is only a secondary, pooled observation.
5. The Benign3-containing folds are noisy (16 benign sequences at L=10, 42 at L=5); early stopping in the adjacent fold shares that noise. Five benign development scenarios; FPR not generalisable.
6. Selection (Experiment 8) and Experiment 1 CV use the same 28 development scenarios (different fold seeds): mild optimism, to be stated with every number.
7. Mamba is the pure-PyTorch reference implementation, not yet compared with the official kernels (needs CUDA); torch is the +cu132 PyPI build run CPU-only; all timings are single-thread sandbox timings.
8. Cross-validation results cannot support claims about the frozen test split, robustness, or real 5G attack validity.

## 8. Implementation work required BEFORE it could run (none done; not started)
(a) Carry C0 explicitly in the 1,200 cells and apply it through the existing `apply_hp` path (so MLP controls get dropout 0.1); (b) a resumable per-cell executor with exclusive cell files, an attempts log, per-fit time and peak-memory capture, modelled on `run_experiment_8.py`; (c) analysis and verification scripts (pooled out-of-fold metrics, per-scenario tables, clustered bootstrap, paired tests, cap-hit report) written and unit-tested before any fit; (d) the Experiment 1 approval file, created only by the project owner. Tests would be re-run on the changed tree.

## 9. Decisions requested at the next review
1. Confirm the scope (8 architectures x 3 inputs x L {5, 10} x 5 seeds x 5 folds, C0 for all, development CV only).
2. Confirm that epoch-cap hits are reported, not remedied (no change to max_epochs or the stopping rule).
3. Confirm whether C1 may be run as a clearly labelled sensitivity analysis later (it would be a separate approval).
4. Provide or approve measuring a hardware ratio, and say whether parallel execution on your machine is wanted (it would require a launcher not yet written).
