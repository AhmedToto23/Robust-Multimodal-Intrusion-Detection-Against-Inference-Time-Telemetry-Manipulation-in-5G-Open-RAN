# Experiment 1 -- review brief (DOCUMENTATION ONLY; supplements `experiment_1_proposal.md`)
**Status: Experiment 1 is NOT approved. Nothing has been executed for it.** No approval file for it exists (`configs/approvals/` contains only the closed Experiment 8 authorization), no fit was started, no hardware benchmark was run, no parallel job was launched, and no final refit, frozen-test evaluation or robustness work was done. The frozen repository was not modified and no Git command was used.
This brief is a NEW file. `experiment_1_proposal.md`, `experiment_8_closure_record.md`, `POST_RC2_ADDITIONS_SHA256SUMS.txt`, RC2, the completed Experiment 8 run and its verification/executor-change records are preserved byte-for-byte. Experiment 8 stays closed: **C0 is the primary selection for all eight architectures**; C1 is only the pre-defined secondary comparison, and any C1 sensitivity analysis is deferred to a separate decision (it is not part of this review).

## 1. Clarifications to the preserved proposal (it is not edited; these are errata/qualifications)
1. Its timing table puts measured and extrapolated quantities in one table. Section 3 below separates them; only Table A is a measurement.
2. It says PortScan1-3 produce no sequences. PortScan1 is a frozen-TEST scenario; the 26 development scenarios evaluated at L=10 exclude only PortScan2 and PortScan3 (and the same two are expected to be too short at L=5; not yet checked by running anything for L=5 in this design).
3. "Architecture rankings within about 0.02 balanced error should be treated as unresolved" is a rule of thumb from the Experiment 8 seed gaps, not a computed threshold.
4. "Epoch-cap hits ... are already inside the measured means" holds only for the measured configuration (multimodal, L=10, C0, fold seed 31415); cap behaviour at L=5, on network/radio inputs, or on Experiment 1's folds (fold seed 20260) is unknown.
5. The refit figure (about 0.7 h) is a rough heuristic extrapolation, not a measurement, and is outside Experiment 1's proposed scope.
6. Its decision item 3 asks about a later C1 sensitivity run; per the latest instruction that is deferred to a separate decision and removed from this review's agenda.

## 2. Proposed scope (unchanged from the proposal; restated for convenience)
Development CV only: 8 single-stream architectures x 3 inputs (network 29 / radio 32 / multimodal 61) x L in {5, 10} x 5 seeds (101-505) x 5 scenario-grouped folds (fold seed 20260) = 1,200 fits; C0 for all; approved shared stopping policy; metrics and statistics as in the proposal. Dual-stream models, final refits, test evaluation and robustness are out of scope.

## 3. Timing: measured vs extrapolated (1 CPU thread of the authoring sandbox; NOT your computer)
### Table A -- MEASURED (Experiment 8, configuration C0, multimodal 61 features, L=10, fold seed 31415, seeds 101/202; 10 fits per architecture)
| Architecture | fits | mean wall s/fit | range s | mean epochs | epoch-cap hits (100) | peak RSS MB (median / max) |
|---|---|---|---|---|---|---|
| CurrentWindowMLP | 10 | 1.5 | 0.5 - 3.5 | 43 | 0 of 10 | 776 / 776 |
| FlattenedMLP | 10 | 2.3 | 1.3 - 3.0 | 84 | 5 of 10 | 777 / 777 |
| MovingAverageMLP | 10 | 1.7 | 1.2 - 2.4 | 55 | 0 of 10 | 777 / 777 |
| TemporalGRU | 10 | 2.5 | 1.0 - 5.4 | 29 | 0 of 10 | 787 / 788 |
| TemporalLSTM | 10 | 2.3 | 1.0 - 6.6 | 35 | 1 of 10 | 800 / 800 |
| TemporalMamba | 10 | 68.0 | 22.9 - 153.6 | 46 | 2 of 10 | 935 / 946 |
| TemporalTCN | 10 | 2.7 | 1.9 - 5.8 | 18 | 0 of 10 | 807 / 807 |
| TemporalTransformer | 10 | 11.1 | 5.1 - 25.7 | 43 | 1 of 10 | 815 / 817 |
These are the only timings measured under the current design (matched widths + approved stopping rule + C0). Timing noise in this sandbox is about +-30%. Under C0, 9 of 80 fits hit the epoch cap.
### Not measured at all under the current design
L=5 (any architecture); network-only and radio-only inputs; seeds 303-505; Experiment 1's own folds (fold seed 20260); any parallel execution; any hardware other than this sandbox thread. The older pilot timings (24 fits) used pre-matching widths and the pilot stopping rule, so they are not comparable and are not used below.
### Table B -- EXTRAPOLATED sandbox CPU-hours for the 1,200 CV fits (assumptions A1-A4)
A1: network and radio inputs cost the same as multimodal; A2: each (architecture, L) has 75 fits = 3 inputs x 25; A3: epochs and cap behaviour as in Table A; A4: L=5 cost = L=10 cost x the micro-benchmark step-time ratio L5/L10 (matched widths, 61 features; a stored sandbox result, no new benchmark; noisy, and meaningless for the tiny models) -- or, as an upper bound, equal to L=10 (ratio 1.0).
| Architecture | L=10 CV h (75 x measured mean) | L5/L10 ratio (A4) | L=5 CV h (ratio) | L=5 CV h (upper bound, ratio 1.0) | total h (ratio) | total h (upper bound) |
|---|---|---|---|---|---|---|
| CurrentWindowMLP | 0.03 | 1.21 | 0.04 | 0.03 | 0.07 | 0.06 |
| FlattenedMLP | 0.05 | 1.34 | 0.06 | 0.05 | 0.11 | 0.10 |
| MovingAverageMLP | 0.04 | 1.06 | 0.04 | 0.04 | 0.07 | 0.07 |
| TemporalGRU | 0.05 | 0.81 | 0.04 | 0.05 | 0.09 | 0.10 |
| TemporalLSTM | 0.05 | 0.98 | 0.05 | 0.05 | 0.09 | 0.10 |
| TemporalMamba | 1.42 | 0.45 | 0.63 | 1.42 | 2.05 | 2.83 |
| TemporalTCN | 0.06 | 0.84 | 0.05 | 0.06 | 0.10 | 0.11 |
| TemporalTransformer | 0.23 | 0.49 | 0.11 | 0.23 | 0.35 | 0.46 |
**Extrapolated CV total, mean fit times: 2.9 h (A4 ratio) to 3.8 h (L=5 = L=10); using every architecture's fastest/slowest measured fit: 1.1-6.5 h (ratio) / 1.5-8.6 h (upper bound), before +-30% timing noise.** TemporalMamba is the bulk. An earlier, independent extrapolation (`compute_estimate_exp1.md`, pilot-calibrated, before Experiment 8) gave about 3.0 h (2.5-3.7); both are extrapolations and neither is a measurement of Experiment 1.
### Unknown
Wall-clock on your hardware and the speed-up from parallel processes (about 0.8-0.95 GB per process measured). No ratio has been measured; the optional one-minute benchmark command exists in the proposal and has NOT been run.

## 4. Unresolved CONFIGURATION issues (none is treated as resolved)
1. **C0 versus repository defaults.** C0 = dropout 0.1, weight decay 1e-4, lr 1e-3 for every model, as in Experiment 8. The repository default gives the MLP controls dropout 0.3; Experiment 1's 1,200 cells as coded carry no override, so they would NOT currently be C0 for those three models.
2. **Epoch-cap hits.** About 18% of Experiment 8 fits (71 of 400; 9 of 80 under C0) did not converge within 100 epochs, FlattenedMLP most (5 of 10 under C0). Whether to report only, or to change max_epochs / the stopping rule, has not been decided; no change has been made and none is assumed.
3. **Transfer of C0.** Selected at multimodal L=10 only; its use at L=5 and on network-only / radio-only inputs is an untested transfer assumption. Seed variability (two seeds in Experiment 8, gaps up to 0.04) and scenario-only uncertainty in the selection rule are limitations of that selection.
4. **Matched widths vary with input and L.** FlattenedMLP is forced to narrow hidden layers (68/34 at L=5, 36/18 at L=10 for 61 features).
5. **Selection/evaluation overlap.** Experiment 8 and Experiment 1 use the same 28 development scenarios with different fold seeds; Experiment 1 CV scores will be mildly optimistic.
6. **Fold noise.** The Benign3-containing folds have 16 (L=10) / 42 (L=5) benign sequences.
7. **Hardware ratio and parallelism** undecided (see section 3).
8. **C1 sensitivity analysis:** deferred to a separate decision.

## 5. Unresolved IMPLEMENTATION issues (read from the current code; none has been addressed)
1. **No Experiment 1 executor suitable for the sandbox or for long runs.** The only execution path, `common.run_cells`, is single-process and not resumable (one new run directory, one JSONL), so a 1,200-fit run could not complete within the ~300 s tool-call limit and an interruption would lose the run. A resumable executor like `run_experiment_8.py` does not exist for Experiment 1.
2. **C0 not carried by the cells** (`Cell.hp` is empty for all 1,200); the `apply_hp` mechanism exists but Experiment 1 does not use it.
3. **Latency measurement is on by default** in `run_cv_cell(device_latency=True)`, adding cost per fit; `run_cells` does not turn it off, and it records no per-fit peak memory.
4. **No Experiment 1 analysis or verification scripts**: pooled out-of-fold metrics, per-scenario tables, clustered bootstrap, paired scenario tests across models, cap-hit report, completeness/uniqueness check.
5. **No parallel launcher.**
6. **Tests:** the approval-file test allows only the Experiment 8 approval, so an Experiment 1 approval would require a deliberate test update; no tests exist for the Experiment 1 executor/analysis because they do not exist.
7. **Packaging:** RC2 predates the post-RC2 documents and this brief; any new release candidate has not been built.

## 6. Reviewer inputs needed (nothing is assumed)
Confirm scope; decide how cap hits are handled; confirm C0-only for Experiment 1 (C1 deferred); say whether a hardware ratio and parallel execution are wanted (each would be a separate, explicitly approved action); and approve or reject the implementation work in section 5 before any execution is considered.
