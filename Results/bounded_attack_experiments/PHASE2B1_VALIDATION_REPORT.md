# Phase 2B.1 Validation Report

## 1. Scope and restrictions

This validation is confined to `Results/bounded_attack_experiments/`. No original notebook, dataset, checkpoint, legacy result, or prior audit report was modified. No pilot was executed, no model inference was run, no model was trained, no checkpoint tensor was loaded, and no commit or push was made.

## 2. Evaluation case validation

`evaluation_harness.py` now validates `EvaluationCase` against the frozen configuration registry before use. It rejects unknown configurations, severity IDs not owned by the configuration, condition IDs not owned by the configuration, condition/model modality mismatches, target-block mismatches, joint `multimodal:both` conditions on non-C12 configurations, unknown architectures, unknown model seeds, unknown realizations, inconsistent evaluation IDs, and non-frozen master seeds.

The master-seed exception is explicit and test-only: `EvaluationCase.test_only_master_seed=True` permits a non-frozen non-negative master seed, and `build_evaluation_id()` appends `testseed{master_seed}` so the resulting ID is distinct from the frozen grid. The normal harness never generates this exception. A regression test verifies the flag, the distinct ID, and serialization of the flag.

Follow-up hardening uses exact type checks: `type(master_seed) is int` in `HarnessConfig`, `build_evaluation_id()`, `EvaluationCase`, and the execution-path guard; `type(test_only_master_seed) is bool` in `EvaluationCase` and the execution-path guard. A true test-only flag with the frozen seed is rejected. `generate_attack()` and `execution_manifest()` reject test-only cases before attack execution or manifest publication, and provenance collectors reject test-only metadata.

## 3. Multimodal alignment validation

`attack_executors.py` now provides `validate_multimodal_alignment()`. For C12 inputs it checks:

- unique network and radio sample IDs;
- positive sample counts;
- presence of both network and radio blocks;
- explicit `paired_sample_ids`;
- exact row-by-row pairing of network IDs, radio IDs, and `paired_sample_ids`;
- network/radio scenario agreement using normalized scenario labels, including scenario IDs derived from radio window records or encoded IDs;
- within-scenario ordering using explicit row indices or encoded window timestamps;
- empty, missing, or ambiguous metadata as `unverified` rather than silently accepted.

`ExecutionHarness.validate_alignment()` delegates to this validator, and C12 `_validate_input()` rejects execution when alignment checks fail or remain unverified. Synthetic tests cover correct pairing, reversed radio order, one mismatched radio ID, incorrect scenario assignment, duplicate IDs, empty inputs, and missing pairing metadata.

## 4. Flat provenance completeness

The prior flat `attack_metadata.csv` representation reduced RNG provenance to the first stream and bound provenance to the first bound source. It now also emits deterministic complete dictionaries:

- `rng_stream_count`;
- `rng_streams_json`;
- `bound_source_record_count`;
- `bound_source_records_json`.

The legacy representative fields (`rng_seed`, `rng_preimage`, `bound_source`, `confidence_class`) remain for compatibility but are no longer the only provenance representation. The complete nested provenance in `attack_provenance.json` is unchanged. Tests verify that all C12 streams and bound-source records round-trip through CSV with sorted keys and exact dictionary equality.

Follow-up hardening requires `rng_streams` and `bound_source_records` to be mappings with mapping-valued entries before serialization in `collect_attack_metadata()` and `collect_attack_provenance()`. Missing required provenance keys and empty `rng_streams` now raise explicit errors instead of being recorded as complete.

## 5. Condition ownership and manifest agreement

Configuration-level conditions are authoritative. `HarnessConfig.conditions` was removed, and `evaluation_harness.py` expands cases only from `AttackConfig.model_conditions`. The execution manifest records `condition_source: "AttackConfig.model_conditions"`, `conditions` from the frozen configs, and `expanded_conditions` from generated cases. The harness raises if declared and expanded conditions disagree.

A regression test confirms that manifest declared conditions, expanded case conditions, and configuration-owned conditions are the same set. No unused condition is reported as used.

Follow-up hardening makes `execution_manifest()` raise `ValueError` when `len(cases) != valid_count`; it no longer records a false `case_count_matches_valid_count` Boolean. The Boolean field remains an informational invariant that can only be `True` after the explicit check passes.

## 6. Serialized configuration integrity

`phase2b_config.py` now runs `validate_config_integrity()` when loading configs and when deserializing via `AttackConfig.from_dict()`. It rejects string-encoded sequences, duplicate feature/severity/condition entries, duplicate stream namespaces and derived suffixes, invalid feature group reconstruction, overlapping network/radio feature groups, unsupported or incorrectly typed features, incorrect target blocks, condition/target/modality disagreements, invalid C12 joint-condition usage, invalid C12 network feature groups, invalid C12 radio KPI groups, invalid severity keys/counts, changed evaluation counts or family labels, invalid RNG families, and any serialized config that differs from the frozen registry.

Regression tests cover duplicate features, duplicate severities and conditions, unsupported features, incorrect modality, inconsistent target block, invalid C12 feature groups, and tampering against the frozen registry.

## 7. Modified files

- `attack_executors.py`: multimodal alignment validator, new `AttackInput` alignment fields, C12 execution rejection.
- `evaluation_harness.py`: stricter `EvaluationCase`, explicit test-only seed override, alignment delegation, complete flat metadata, condition-owned manifest.
- `phase2b_config.py`: cached frozen config lookup and serialized/config-load integrity validation.
- `tests/phase2b_test_utils.py`: synthetic radio scenario and row-index metadata.
- `tests/test_evaluation_harness.py`: case-negative tests, alignment tests, seed-override and exact-type tests, test-only execution-path exclusion tests, manifest count mismatch tests, malformed/missing provenance tests, metadata and manifest tests.
- `tests/test_phase2b_config.py`: serialized config integrity tests.
- `tests/test_output_pipeline.py`: C12 flat-provenance CSV round-trip test.
- `PHASE2B1_VALIDATION_REPORT.md`: this report.

## 8. Tests and commands

Compile command, run from `Results/bounded_attack_experiments`:

`python -m compileall -q .`

Result: no output, `OK`.

Test command, run from `Results/bounded_attack_experiments`:

`python -m unittest discover -s tests -v`

Result: `84` tests, `0` failures, `0` errors, `OK`.

The suite covers all prior Phase 2B tests plus the new Phase 2B.1 validation, alignment, provenance round-trip, manifest agreement, serialized-config integrity, exact seed/flag type, test-only execution-path exclusion, manifest count mismatch, and malformed/missing provenance checks.

## 9. Verification status

- Actual multimodal alignment on frozen production inputs: **not verified end-to-end**. Dataset schema and radio-mapping validation were previously `VERIFIED`, and synthetic per-case alignment correctness/rejection is now unit-tested, but no pilot, inference, or production attack execution was run.
- Complete flat RNG and bound-source provenance: **verified** for synthetic C12 metadata and CSV round-trip. Nested provenance remains unchanged and complete.
- Manifest versus cases agreement: **verified**; declared and expanded conditions are config-owned and equal.
- Frozen evaluation count: **unchanged and verified as `10,950`** by the existing count and manifest tests.
- Exact seed/flag typing and test-only production-path exclusion: **verified** by focused unit tests.
- Malformed/missing provenance rejection: **verified** by focused unit tests.
- Checkpoint safety: no checkpoint tensor was loaded; no inference or training was performed.

## 10. Remaining unverified

End-to-end alignment and provenance behavior during the actual pilot remains unverified by design. Production execution, model inference, probability generation, and checkpoint tensor access were intentionally not performed.
