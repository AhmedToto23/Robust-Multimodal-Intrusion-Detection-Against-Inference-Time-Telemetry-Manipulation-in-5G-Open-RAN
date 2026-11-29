# Phase 2B Implementation Report

## Scope

Phase 2B is implemented only under `Results/bounded_attack_experiments/`. The Phase 2A frozen artifacts were inspected and left unchanged. No model checkpoint was loaded, no inference was run, no full pilot was launched, and no research conclusion was produced.

New implementation files:

- `Results/bounded_attack_experiments/phase2b_config.py`
- `Results/bounded_attack_experiments/attack_executors.py`
- `Results/bounded_attack_experiments/evaluation_harness.py`
- `Results/bounded_attack_experiments/tests/phase2b_test_utils.py`
- `Results/bounded_attack_experiments/tests/test_phase2b_config.py`
- `Results/bounded_attack_experiments/tests/test_phase2b_executors.py`
- `Results/bounded_attack_experiments/tests/test_evaluation_harness.py`

## Frozen Design Loader

`phase2b_config.py` parses `DESIGN_SPECIFICATION.md` and validates it against `feature_constraints.json`. It loads exactly C01 through C12 and rejects changes to the frozen grid, severity counts, family labels, RNG families, feature support, and expected evaluation counts.

| Config | Family | Feature target | Severity IDs | Expected evaluations |
| --- | --- | --- | --- | ---: |
| C01 | `bounded_additive` | network empirical bounds | `s05`, `s10`, `s20` | 2,700 |
| C02 | `bounded_additive` | radio flag/empirical intersection | `s05`, `s10`, `s20` | 2,700 |
| C03 | `bounded_multiplicative` | network counts and volumes | `f050`, `f075`, `f125`, `f200` | 3,600 |
| C04 | `bounded_multiplicative` | radio positive statistics | `f050`, `f075`, `f125`, `f200` | 3,600 |
| C05 | `protocol_share` | four network protocol shares | `c08`, `c04`, `c02` | 2,700 |
| C06 | `tcp_flag_consistency` | five TCP flag fractions | `u25`, `u50`, `u75` | 2,700 |
| C07 | `radio_kpi_recompute` | MCS/pcmax report-level recomputation | `d1`, `d2`, `d4` | 2,700 |
| C08 | `radio_kpi_recompute` | BLER/puschSnr report-level recomputation | `d005`, `d010`, `d020` | 2,700 |
| C09 | `feature_missingness` | all 29 network features | `frac10`, `frac25`, `frac50` | 2,700 |
| C10 | `feature_missingness` | radio KPIs with recomputation | `k2`, `k4`, `k6` | 2,700 |
| C11 | `bounded_drift` | four network drift features | `s05`, `s10`, `s20` | 2,700 |
| C12 | `bounded_drift` | joint network/radio drift | `s05`, `s10`, `s20` | 1,350 |

Total: 32,850 evaluations.

The loader explicitly parses C09 `fracNN` levels as fractions (`frac10 -> 0.10`) and C08 paired BLER/puschSnr severities from the frozen design.

## Data Interfaces

Feature order and feature support come from `Results/deep_learning_comparison/feature_names_and_preprocessing.json` through `feature_constraints.json`. The registry provides:

- network feature order: 29 features
- radio feature order: 32 features
- multimodal order: network order followed by radio order
- training-only empirical min/max bounds
- documented hard constraints
- flag-only plausibility ranges
- `constraint_confidence`
- puschSnr saturation code `63.5`
- recomputation support flags

Radio report-to-window mapping was verified from repository headers:

- `Radio Dataset/radio_clean.csv`: `scenario`, `timestamp_s`, `radio_window_id`, `ue_id`, and source KPI columns.
- `Radio Dataset/radio_window_features_v2.csv`: `scenario`, `timestamp_s`, `radio_window_id`, and derived `*_mean`, `*_std`, `*_min`, `*_max` columns.
- `Multimodal Datasets/multimodal_dataset_v2.csv`: `window_id`, `radio_window_id`, and the model feature columns.
- `Results/split_manifest.csv`: authoritative `row_index`, `sample_id`, `scenario`, and `partition`.

`AttackInput` requires `radio_mapping_verified=True`, a report-level `radio_records` DataFrame, and explicit mapping column names before any radio recomputation executor runs. Recomputation groups reports by `radio_window_id` and uses `std_ddof=0`. puschSnr saturation is excluded from every statistic.

## Executors

`attack_executors.py` exposes `execute_attack(config_id, severity_id, realization_id, attack_input, ...)` and `EXECUTOR_MAP` for C01 through C12.

Common behavior:

- Copies input arrays before perturbation.
- Validates block presence, shapes, sample IDs, feature order, paired joint IDs, radio mapping, and drift ordering metadata.
- Draws all randomness through `attack_rng.py` with explicit stream namespaces.
- Records RNG seed metadata, seed preimages, excluded inputs, primitive records, bound source records, confidence classes, requested/realized perturbation fractions, validation status, and support notes.
- Does not accept model seed or architecture arguments.
- Preserves block sets, shapes, feature order, and sample IDs in the returned `AttackResult`.
- Restores documented network and radio `min <= mean <= max` ordering by bounded projection where primitive perturbations would otherwise violate those hard constraints; repairs are recorded in metadata.

Family-specific behavior:

- C01/C02 use bounded additive perturbations over training empirical or radio flag/empirical intersection bounds.
- C03/C04 use bounded multiplicative perturbations and preserve integer count/MCS/pcmax/pucchSnr fields where required.
- C05 uses Dirichlet-blended protocol share normalization over the four targeted shares. The frozen-design conflict with unchanged `gtp_frac` is recorded; global five-share consistency is not enforced.
- C06 uses Dirichlet allocation under the TCP-flag cap and checks `sum(flags) <= tcp_frac` and each flag `<= tcp_frac`.
- C07/C08 modify report-level source KPI rows under flag-only bounds, exclude all-zero uplink windows for C07 ulMcs, exclude puschSnr saturation for C08, then recompute radio statistics.
- C09/C10 introduce NaN missingness and record introduced versus pre-existing missing cells and integer-to-float promotion. C10 excludes puschSnr saturation from missingness.
- C11 uses within-scenario `row_index` progress for network drift.
- C12 requires explicit `paired_sample_ids`, uses within-scenario `row_index` progress for network drift and within-scenario `timestamp_s` progress for radio drift, and shares a correlation stream for radio sign coupling.

## Evaluation Harness

`evaluation_harness.py` provides the scaffold for the 32,850-case grid:

- 12 configurations
- 6 architectures
- 3 modalities
- 5 model seeds
- 5 realizations
- frozen model conditions from `DESIGN_SPECIFICATION.md`

It defines output schemas for:

- `attack_metadata.csv`
- `evaluation_metrics.csv`
- `per_scenario_metrics.csv`
- `realization_summary.csv`
- `execution_manifest.json`

`ModelEvaluationInterface` and `MetricAggregationInterface` are abstract hooks only. The harness contains no checkpoint loading, preprocessing fitting, prediction call, metric computation on real data, or inference path.

## Bound Interpretation

The implementation records provenance for every bound used:

- Documented hard/algebraic constraints are treated as hard checks.
- Radio flag-only checks are recorded as `F` and are not physical limits.
- Training empirical ranges are recorded as `E` and are not physical limits.
- Intersection bounds are derived from flag-only and empirical sources and are also not physical limits.
- No invented bounds are introduced for unsupported raw-domain features.
