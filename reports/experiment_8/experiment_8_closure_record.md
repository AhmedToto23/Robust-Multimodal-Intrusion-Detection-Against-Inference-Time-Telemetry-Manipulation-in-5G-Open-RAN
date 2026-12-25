# Experiment 8 -- closure record
**Status: CLOSED.** The completed run, the pre-registered selection rule, the verification results, the executor-change log and the release archive (`release_candidate_2/`, `mamba_research_release_candidate_2.zip`) are preserved unchanged; this file and `experiment_1_proposal.md` are new additions made after that release and are not part of it (their hashes: `POST_RC2_ADDITIONS_SHA256SUMS.txt`). Preservation was re-checked at closure: RC2 manifest verifies (938 entries), the archive hash equals its recorded value, the live run directory equals its RC2 copy, and `experiment_8_results.md`, `experiment_8_executor_changes.md`, `experiment_8_analyst_notes.md`, `run_experiment_8.py` and `regularization_selection.py` are byte-identical to RC2.

## 1. Decision of record (PRIMARY): C0 for all eight architectures
The pre-registered per-architecture rule (keep C0 unless an alternative has lower balanced scenario error AND a paired improvement above 2 stratified-cluster-bootstrap standard errors) selected **C0 = dropout 0.1, weight decay 1e-4, lr 1e-3 for every one of the eight single-stream architectures**. No alternative cleared the bar for any architecture.
| Architecture | primary selection | E under C0 | SD across 2 seeds | abs. seed gap | best alternative (gain over C0, in SE units) |
|---|---|---|---|---|---|
| CurrentWindowMLP | **C0** | 0.0226 | 0.0059 | 0.0084 | C1: gain 0.0044 (1.70 SE) |
| FlattenedMLP | **C0** | 0.0090 | 0.0016 | 0.0022 | C1: gain 0.0024 (1.42 SE) |
| MovingAverageMLP | **C0** | 0.0165 | 0.0007 | 0.0011 | C1: gain 0.0019 (0.56 SE) |
| TemporalGRU | **C0** | 0.0309 | 0.0172 | 0.0243 | C4: gain 0.0036 (1.55 SE) |
| TemporalLSTM | **C0** | 0.0221 | 0.0037 | 0.0052 | C3: gain 0.0072 (1.97 SE) |
| TemporalMamba | **C0** | 0.0222 | 0.0033 | 0.0046 | C1: gain 0.0033 (1.37 SE) |
| TemporalTCN | **C0** | 0.0633 | 0.0282 | 0.0399 | C3: gain 0.0245 (1.53 SE) |
| TemporalTransformer | **C0** | 0.0450 | 0.0019 | 0.0027 | C1: gain 0.0178 (1.46 SE) |
(Error E: class-balanced scenario error, mean over 2 seeds; SD is across the two seeds' own E values. The best alternative is the one with the highest gain/SE ratio; none reaches 2.)

## 2. Secondary comparison only: C1 as a common configuration
The pre-defined secondary rule (architecture-averaged scenario errors, same 2-SE criterion) selects C1 (dropout 0.3, wd 1e-4, lr 1e-3): architecture-averaged E 0.0289 -> 0.0221, gain 0.0068, bootstrap SE 0.0028 (2.4 SE). It is reported as a secondary, pooled comparison; it is **not** the decision of record, was not pre-registered as the primary decision, and does not override C0. Its gain is non-negative for all eight architectures but individually below 2 SE for each. C2 is nearly inert and C4 bundles three changes, so the grid cannot say which single factor, if any, matters.

## 3. Epoch-cap hits: 71 of 400 fits (17.8%) reached the 100-epoch maximum under the approved stopping rule
- By configuration: {'C0': 9, 'C1': 7, 'C2': 9, 'C3': 25, 'C4': 21}. Learning rate 3e-4 (C3, C4): 46 of 160 (28.8%); learning rate 1e-3 (C0-C2): 25 of 240 (10.4%).
- By architecture (all configurations): {'FlattenedMLP': 32, 'TemporalMamba': 11, 'TemporalTransformer': 7, 'MovingAverageMLP': 7, 'CurrentWindowMLP': 6, 'TemporalLSTM': 5, 'TemporalGRU': 3}. FlattenedMLP reached the cap in 32 of its 50 fits (64%).
- Under the selected C0: **9 of 80 fits** hit the cap: {'FlattenedMLP': 5, 'TemporalMamba': 2, 'TemporalLSTM': 1, 'TemporalTransformer': 1}. 15 fits in total had their best epoch exactly at 100.
- A capped fit is not a converged fit: its reported error may be pessimistic. The stopping policy was not changed (any change needs separate approval); non-finite losses: none.

## 4. Seed variability
Only two seeds (101, 202) were used. Across the 40 architecture x configuration cells the median absolute difference between the two seeds' E was 0.0061 (max 0.0399) and the median SD was 0.0043 (max 0.0282). Under C0 the seed gap was as large as 0.0399 (TemporalTCN, E = 0.0633) and 0.0243 (TemporalGRU, E = 0.0309), i.e. the same size as or larger than the largest single-architecture gain of any alternative over C0 (0.0245). The two-seed design therefore cannot distinguish small configuration effects from seed noise for the noisiest architectures; the SE in the selection rule resamples scenarios only and does not include seed variance explicitly.

## 5. Limits on transferring configurations outside the grid
The study evaluated 8 single-stream architectures, multimodal 61-feature input, L=10, 26 development scenarios (PortScan2/3 are too short for sequences), 5 benign scenarios in total, fold seed 31415, 5 configurations. Using C0 anywhere else is a **transfer assumption, not a tested result**: other sequence lengths (L=5; the exploratory L=20/30), network-only / radio-only / 37- / 8-feature inputs (their matched widths differ), the dual-stream models (not in the grid at all), other folds, and the frozen test scenarios. No configuration is claimed universally optimal. Selection and later CV evaluation share the same 28 development scenarios, so later CV scores for C0 are mildly optimistic relative to the untouched test split. One scenario (DDOSUDP1, error ~0.52-0.55 under every configuration) dominates the residual error and is unaffected by the grid.
