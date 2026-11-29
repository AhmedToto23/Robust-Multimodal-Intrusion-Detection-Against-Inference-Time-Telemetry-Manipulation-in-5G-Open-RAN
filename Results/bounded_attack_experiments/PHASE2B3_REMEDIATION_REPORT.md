# Phase 2B.3 Remediation Report

## 1. Scope and restrictions

This remediation is confined to `Results/bounded_attack_experiments/`. No frozen configuration, severity, attack-definition file, dataset, checkpoint, notebook, legacy result, prior audit report, or file outside this directory was modified. No training, checkpoint tensor load, inference, pilot, probability generation, test-label-driven tuning, commit, or push was performed.

Phase 2B.1 remains complete and unchanged. This report records Phase 2B.3 attack-executor remediation only.

## 2. Frozen preprocessing and feature spaces

`preprocessing.py` was added as the single adapter around the frozen deep-learning preprocessing artifact at `Results/deep_learning_comparison/feature_names_and_preprocessing.json`.

Confirmed from source and artifacts:

- Checkpoint inputs are standardized z-scores.
- Median imputation is fitted on training rows only.
- Standardization uses ddof=0 and is fitted on training rows only.
- Inverse preprocessing is `z * scale + mean`.
- Checkpoint input arrays are float32.
- Frozen feature order must match the Phase 2B registry exactly.

Implementation:

- `AttackInput.feature_space` accepts only `raw` or `model`.
- `execute_attack()` rejects any other value before validation.
- Raw inputs are copied unchanged into the raw attack domain.
- Model-space inputs are inverted to raw using frozen median/mean/scale before attack generation.
- Feature-space-inverse restoration snaps semantically integer-valued raw features back to integers, because float32 standardized values cannot preserve exact large integers bit-for-bit.
- All attacks, constraints, repairs, and raw-domain validation run in raw space.
- `AttackResult.values` contains standardized float32 model inputs.
- `AttackResult.raw_values` contains the attacked raw-domain arrays.
- Model-output validation checks block/shape preservation, float32 dtype, finite values, and standardisation round-trip.

Returned arrays now satisfy:

- `values`: standardized z-scores for checkpoint consumption.
- `raw_values`: raw attacked values for semantic validation and reportability.
- `output_feature_space`: `standardized_zscore`.
- `attack_domain`: `raw`.

The round-trip tolerance is relative `1e-3`. It is applied to numerical reconstruction checks only; it does not change attack parameters, bounds, severities, or frozen preprocessing parameters.

## 3. Executor semantics corrected

Confirmed and fixed:

- C01/C03 config feature subsets are now mapped to actual block column indices. Previously, a subset such as `('burst_cv', 'tcp_payload_mean', 'udp_len_mean')` could be applied to positional columns `pkts`, `bytes`, and `mean_len`.
- C04 no longer rounds continuous derived means. Integer-valued raw features remain integer-valued; means remain float-valued.
- C05 retains four-share semantics only: `tcp_frac + udp_frac + icmp_frac + other_frac == 1`. `gtp_frac` is a separate encapsulation-related feature and is not forced into a five-share sum constraint.
- Integer semantics are enforced from registry `data_type == "int64"` plus the known semantic network integer set.
- C09 records integer-valued features and promotion metadata explicitly.
- Report-derived radio statistics now carry `selected_features` for recomputed `min`, `mean`, `std`, and `max` columns, so recomputed columns appear in modified-feature provenance.

## 4. Radio report filtering and C12 alignment

Fixed:

- C07, C08, C10, and C12 now use `_target_radio_records()` so report-level radio rows are restricted to target `sample_ids["radio"]` before recomputation.
- Extra report rows for windows outside the paired sample set are excluded and counted in `radio_report_filter`.
- Missing target windows fail explicitly.
- C12 drift progress is computed from unique targeted radio windows, not duplicated report rows.
- C10 records targeted KPI subset provenance and modified window IDs.

`validate_multimodal_alignment()` no longer treats `paired_sample_ids` as sufficient evidence. It now requires independent mapping evidence from `radio_records` and checks:

- unique IDs and positive sample counts;
- disjoint network/radio IDs;
- exact row-by-row paired IDs;
- radio window/scenario/timestamp mapping evidence;
- network and radio scenario IDs;
- network and radio order IDs;
- explicit radio-mapping verification flag;
- scenario agreement;
- within-scenario relative order consistency;
- missing, ambiguous, duplicate, or contradictory metadata as `unverified` or failed.

Production-data assumptions made explicit by this implementation:

- Each target radio window must have exactly one scenario label and one timestamp in `radio_records`.
- Scenario labels may require normalization.
- Network and radio IDs must be unique and disjoint for C12.
- Paired IDs must match the row order exactly.
- Radio timestamps must preserve within-scenario relative order.
- These assumptions are validated before execution; they are not silently trusted.

Production end-to-end alignment remains unverified by design because no pilot or production attack execution was run.

## 5. RNG domain separation

Frozen RNG specs, design version, namespaces, master seed, family labels, severity IDs, realization IDs, and evaluation counts were not changed.

To isolate KPI/purpose-specific decisions without altering frozen stream preimages:

- `_rng()` still derives the frozen base stream from `make_seed_spec()`.
- When `kpi` or `purpose` is supplied, it derives a child generator from the frozen base stable seed.
- Child streams are recorded under `rng_streams` with `derivation: "domain_separated_child_of_frozen_stream"`, `purpose`, `kpi`, `child_seed`, and `parent_stream`.
- C07/C08 use separate report-row-subset and perturbation-direction streams per KPI.
- C10 uses a KPI-subset stream.
- C12 uses per-KPI row-subset streams and a separate joint sign-coupling stream.

Evaluation metadata still does not affect RNG or attack values. Model seed and architecture still do not affect attack realization.

## 6. Repair and validation scope

Relationship repair is now limited to records actually modified by the attack:

- `_modified_record_set` and `_modified_window_ids` identify attacked records/windows.
- `min <= mean <= max` projection is applied only to attacked records.
- Unattacked pre-existing violations are not silently repaired.
- Repairs record `before`, `after`, `reason`, and `bound_source`.
- Bounds prefer `bound_source_records` from the attack record; otherwise training empirical min/max is used.
- Support notes state whether repairs were required only on attacked records or whether no repairs were needed.

Expanded raw validation now checks:

- blocks and shapes;
- registry and frozen feature order;
- sample IDs;
- declared feature space and raw attack domain;
- no new infinities;
- no unpermitted missing values;
- integer semantics;
- untouched cells remain unchanged;
- no new puschSnr saturation introduced;
- network protocol/share/tcp-flag relationships;
- radio min/mean/max ordering;
- raw preprocessing round-trip.

Expanded model validation checks standardized dtype, finite values, shapes, and model-space round-trip.

No currently known unit-test failures remain.

## 7. Modified files

- `attack_executors.py`: feature-space pipeline, raw/model conversion, preprocessing metadata, validation, RNG child streams, report filtering, repair scoping, config-index fix, integer/C04/C05/C09/C10/C12 semantics, alignment validator.
- `preprocessing.py`: new frozen preprocessing adapter and round-trip audit.
- `tests/phase2b_test_utils.py`: synthetic radio IDs/timestamps updated to avoid cross-block duplicate IDs and preserve relative ordering.
- `tests/test_phase2b_executors.py`: raw-domain assertions migrated to `raw_values`.
- `tests/test_phase2b3_remediation.py`: new focused Phase 2B.3 tests.
- `PHASE2B3_REMEDIATION_REPORT.md`: this report.

## 8. Tests and commands

Compile command, run from `Results/bounded_attack_experiments`:

`python -m compileall -q .`

Result: no output; compile succeeded.

Test command, run from `Results/bounded_attack_experiments`:

`python -m unittest discover -s tests -v`

Result: `94` tests, `0` failures, `0` errors, `OK`.

Focused new tests cover:

- frozen preprocessing source/order/float32/round-trip;
- raw and model feature-space equivalence in the raw attack domain;
- ambiguous feature-space rejection;
- C12 paired IDs without independent evidence rejection;
- C12 reversed relative ordering rejection from report records;
- report-row filtering of extra windows;
- per-KPI child RNG stream provenance;
- relationship repair scoping to attacked records;
- C05 four-share semantics and unchanged `gtp_frac`;
- integer semantics for C01/C04.

## 9. Verification status

- Frozen preprocessing adapter: **verified** by source inspection, registry-order checks, round-trip tests, and finite float32 model-output validation.
- Raw attack domain with standardized checkpoint output: **verified** by synthetic raw/model execution tests.
- C12 independent mapping evidence: **verified on synthetic inputs** for acceptance and rejection cases.
- Report filtering: **verified on synthetic inputs** for extra-window exclusion.
- RNG domain separation: **verified** by metadata and determinism tests; frozen stream preimages remain unchanged.
- Repair scoping: **verified** by focused test covering attacked versus unattacked records.
- C05 four-share semantics: **verified**; no five-share constraint introduced.
- Integer/boolean semantics: **verified** in raw-domain tests and full executor validation.
- Full unit suite: **verified**, `94/94 OK`.
- Checkpoint safety: no checkpoint tensor loaded; no inference or training performed.

## 10. Remaining unverified and not performed

- Actual multimodal alignment and report filtering on frozen production inputs during a pilot: **not verified end-to-end** by design.
- Model probability outputs, attack success rates, robustness curves, and evaluation metrics: **not generated**; Phase 2C was not started.
- Frozen configuration, severity grid, evaluation count `10,950`, master seed, and RNG design version: **unchanged**.
- No unresolved unit-test failure is known at the end of this remediation.

Production execution must still validate real radio mapping evidence before C12 runs. Standardized float32 values are not treated as exact raw values; raw semantic validation is always performed before conversion to checkpoint input.
