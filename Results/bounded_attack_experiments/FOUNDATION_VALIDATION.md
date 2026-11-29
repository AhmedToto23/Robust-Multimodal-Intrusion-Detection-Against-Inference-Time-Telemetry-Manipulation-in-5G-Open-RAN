# Phase 2A Foundation Validation

Validation date: 2026-11-26  
Design version: `phase2a.v1`  
Validation scope: foundation artifacts only; no inference and no model evaluation were run.

## Artifacts validated

| Path | Role |
|---|---|
| `DESIGN_SPECIFICATION.md` | Frozen 12-configuration pilot design |
| `feature_constraints.json` | 61-feature raw-domain constraint registry |
| `attack_rng.py` | Versioned domain-separated attack RNG utility |
| `perturbations.py` | Generic bounded perturbation primitives |
| `tests/test_attack_rng.py` | RNG determinism and domain-isolation tests |
| `tests/test_feature_constraints.py` | Registry schema, bound, and design-freeze tests |
| `tests/test_perturbations.py` | Primitive correctness and invalid-input tests |

## Constraint registry validation

- Registry schema: `phase2a.feature_constraints.v1`.
- Feature counts: `29` Network, `32` Radio, `61` total.
- Every feature has source derivation, preprocessing method, empirical training range, documented constraints, algebraic relationships, evidence references, confidence class, and limitations.
- Training ranges come only from checkpoint `feature_ranges_train_raw`; full-dataset observed ranges were not substituted.
- All empirical ranges satisfy `min <= p01 <= p99 <= max`.
- `pkts` is registered as `documented_hard_plus_empirical` and retains the documented `pkts > 0` constraint.
- All 32 Radio features are marked `flag_only_plus_empirical`, and every Radio feature records that plausibility flags are not physical limits.
- `puschSnr == 63.5` is registered as a saturation code and is excluded from every `puschSnr_*` statistic.
- Report-level recomputation is marked supported only where `radio_clean.csv` source rows and window mapping are available.

## RNG validation

- Seed derivation is versioned with `phase2a.v1`.
- Seed components are: master seed, fixed domain tag, family, configuration, severity, realization, modality, target block, stream namespace, and design version.
- Tested properties:
  - identical specifications produce identical seeds and draws;
  - seeds remain in `[0, 2**32)`;
  - every domain component changes the derived seed;
  - design-version changes alter the derived seed;
  - `model_seed` and `architecture` inputs are rejected;
  - unsupported stream namespaces are rejected;
  - metadata records every component and explicitly records exclusions for labels, predictions, architecture, and model seed.
- Type-aware normalization prevents collisions between strings, integers, booleans, floats, and `None`.

## Perturbation primitive validation

Validated primitives and checks:

- `bounded_additive`: lower/upper clipping, unselected-value preservation, metadata for selected features and modified records.
- `bounded_multiplicative`: non-negative factors, clipping, integer preservation, dtype preservation.
- `integer_preserving_perturbation`: rounding for integer-source semantics.
- `bounded_missingness`: NaN assignment, integer-to-float promotion when required, metadata for affected records.
- `fraction_clip_projection`: `[0,1]` clipping with explicit NaN handling.
- `protocol_share_normalization`: Dirichlet blending, clipping, renormalization, and sum-to-one validation.
- `tcp_flag_consistency_check`: detects values above `tcp_frac` and flag sums above `tcp_frac`.
- `min_mean_max_ordering_check`: detects `min > mean` and `mean > max` violations.
- `radio_statistics_from_records`: recomputes count/mean/std/min/max from report-level records with `ddof=0` and excludes pusch saturation.
- `validate_feature_order`: rejects feature-order mismatches.
- Invalid lower/upper bounds and missing required report columns raise errors.

## Test execution

Command:

```powershell
python -m unittest discover -s "Results\bounded_attack_experiments\tests" -v
```

Result:

```text
Ran 25 tests
OK
```

Module totals:

- `test_attack_rng.py`: 8 passed.
- `test_feature_constraints.py`: 6 passed.
- `test_perturbations.py`: 11 passed.

## Workspace isolation

`git status --short` showed only untracked paths:

```text
06_inference_time_telemetry_attacks.ipynb
06_inference_time_telemetry_attacks_final.ipynb
06_inference_time_telemetry_attacks_reviewed.ipynb
Results/attack_audit/
Results/bounded_attack_experiments/
Results/inference_time_attacks/
```

No tracked file was modified. No commit or push was performed. No model checkpoint, dataset, preprocessing artifact, original attack result, or audit report was overwritten.

## Not validated in this phase

- No model inference or attack evaluation was executed.
- No dataset-wide attack transform was applied.
- No Radio report-level attack executor was run on production data.
- No multimodal fusion comparison, seed comparison, significance test, or robustness conclusion was produced.
- Physical realism and protocol validity remain out of scope.

## Readiness decision

The foundation is internally consistent and ready for the next implementation step: attack executors and an evaluation harness that consume `feature_constraints.json`, use `attack_rng.py` for all randomness, call only `perturbations.py` primitives for value changes, and emit complete attack metadata. Any future claim must preserve the registered bound-source classes and state that Radio plausibility flags and training ranges are not physical limits.
