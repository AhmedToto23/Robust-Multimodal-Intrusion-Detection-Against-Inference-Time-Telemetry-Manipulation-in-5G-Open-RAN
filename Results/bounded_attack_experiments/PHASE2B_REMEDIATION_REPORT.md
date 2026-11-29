# Phase 2B Remediation Report

## 1. Scope and restrictions

This remediation is confined to `Results/bounded_attack_experiments/`. No original notebook, checkpoint, dataset, legacy result, or prior audit report was modified. No pilot was executed, no model inference was run, no model was trained, and no checkpoint tensor was loaded. No commit or push was made.

## 2. C12 configuration serialization

`phase2b_config.py` now parses and serializes C12 as joint feature groups. The exact network features are `pkts`, `bytes`, `tcp_payload_mean`, and `udp_len_mean`; the exact radio KPIs are `rsrq`, `pcmax`, and `pucchSnr`, each with `mean`, `std`, `min`, and `max` derived statistics.

`AttackConfig.as_dict()` emits `network_features` and `radio_features` in addition to the frozen fields. `AttackConfig.from_dict()` requires both groups, requires exact group union with `features`, and rejects overlapping groups. Network features are validated against the network registry and radio-derived features against the radio registry.

## 3. C12 executor consumption

`attack_executors.py` derives C12 network feature indices and radio KPI lists from the serialized `AttackConfig`, rather than from executor-local literals. The executor checks that serialized radio features match the configured KPI/derived-suffix product. Paired network/radio sample IDs, within-scenario ordering, sign coupling through the correlation stream, report-level KPI recomputation, and RNG namespaces remain unchanged.

Regression tests confirm that a round-tripped config produces identical C12 values and RNG metadata, and that narrowing the serialized network feature set changes the selected feature set accordingly.

## 4. Condition and modality semantics

Conditions are interpreted as `model_modality:target_block`, not as attack families to be crossed with every model modality. Valid examples are `network:network`, `radio:radio`, `multimodal:network`, `multimodal:radio`, and `multimodal:both`.

`evaluation_harness.py` now derives `modality` from the condition, so invalid pairs such as `radio:radio` with a `network` model are never generated. `EvaluationCase.__post_init__()` rejects invalid manually constructed cases, invalid architecture/model-seed/realization values, joint conditions on non-C12 configurations, and inconsistent evaluation IDs.

## 5. Evaluation count calculation

The valid grid is calculated from configuration conditions, severities, six architectures, five model seeds, and five realizations. It is `10,950` cases. The frozen Cartesian grid is calculated as conditions × architectures × three modalities × model seeds × severities × realizations, giving `32,850` cases. The `21,450` audit estimate was not hardcoded or reused.

The execution manifest records both counts, the `21,900` invalid Cartesian combinations, and `case_count_matches_valid_count`. The frozen per-configuration expected evaluation values are preserved unchanged.

## 6. Evaluation IDs and metadata

`build_evaluation_id()` creates a unique ID from configuration, condition, severity, realization, architecture, modality, and model seed. `EvaluationCase.evaluation_id` is an alias of `execution_id`, and `execute_attack()` accepts evaluation ID and evaluation metadata as non-seed metadata only.

`_base_metadata()` separates `evaluation_id` from `attack_execution_id`. `collect_attack_metadata()` uses the evaluation ID exactly as `run_identifier`. Tests verify that adding or changing evaluation metadata does not alter attack values or any RNG stream.

## 7. Provenance preservation

`collect_attack_provenance()` deep-copies the complete attack metadata, adds the evaluation case, and adds a `provenance_complete` view containing all RNG streams, bound-source records, severity, configuration ID, target block, realization, and design version.

For C12, tests confirm that network and radio subset streams, the network direction stream, and the radio correlation stream are all retained. Bound-source records remain nested and complete rather than being reduced to the first stream or first bound.

## 8. Production data validation

`production_data_validation.py` validates the frozen CSV schemas and row counts for `split_manifest.csv`, `network_clean.csv`, `radio_window_features_v2.csv`, `radio_clean.csv`, and `multimodal_dataset_v2.csv`. It also checks manifest/multimodal ID agreement, manifest-to-network coverage, normalized scenario agreement, and radio-window ID scenario prefixes.

Radio mapping is independently verified from report-level records, including scenario/timestamp agreement with `radio_window_id`. `radio_mapping_verified=True` is no longer trusted by itself; executor validation calls the independent validator and rejects `UNVERIFIED` mappings.

## 9. Checkpoint and evaluator interface

`evaluator_interface.py` statically inspects the 18 frozen checkpoints, the run configuration, preprocessing feature order, and model source markers. It confirms six architectures × three modalities = 18 checkpoint files and five seeds per checkpoint = 90 model runs. The source statically exposes seed-keyed runs through `ckpt["runs"][seed]` and `ckpt["primary_seed"]`.

`StaticCheckpointEvaluator` resolves an evaluation case to the expected checkpoint descriptor and explicitly blocks inference. `StubModelEvaluator` supplies deterministic synthetic probabilities for tests. No checkpoint tensor was loaded and no `torch` or `tensorflow` module was imported by the test suite.

## 10. Output pipeline

`output_pipeline.py` writes only to `Results/bounded_attack_experiments/pilot_results/` or a subdirectory of it. It initializes the declared outputs, writes atomic CSV/JSON/JSONL updates through temporary files and `os.replace`, tracks completed evaluation IDs for resume, records failures in a failure ledger, and stores complete nested provenance in `attack_provenance.json`.

Probability-level output is disabled by default and recorded as `probability_output_enabled: false` in the manifest. No probability CSV is produced. Pipeline tests use temporary directories inside `pilot_results/` and clean them up.

## 11. RNG invariants

The attack RNG domain remains frozen. Seed preimages still include design version, family, configuration ID, severity, realization, modality, target block, and stream namespace. Architecture and model seed remain excluded. Evaluation IDs, evaluation metadata, case metadata, and provenance additions are not seed inputs.

Tests verify repeated executions are identical, realizations differ, all RNG domain components change the seed, and model/architecture fields are excluded.

## 12. Test suite

The suite contains 63 tests. It covers configuration parsing, C12 serialization and dispatch, condition semantics, case validation, evaluation counts, evaluation IDs, non-seed metadata, shared realizations across model dimensions, nested provenance, production dataset schemas, independent radio mapping validation, static checkpoint inventory, evaluator stubs, output atomicity, resume, failure recording, and output-path containment.

Command used:

`python -m unittest discover -s "Results\bounded_attack_experiments\tests" -v`

Result: `63` tests, `0` failures, `0` errors, `OK`.

## 13. Verification status by category

Implemented and unit-tested: C12 serialization, C12 executor consumption, semantic case expansion, evaluation IDs, metadata separation, provenance collection, production mapping rejection, evaluator interface, and output pipeline.

Statically inspected: checkpoint filenames, run configuration, feature order, model source seed access, and frozen dataset schemas. Checkpoint tensors were not loaded.

Synthetic-data validated: all twelve attack executors, C12 joint behavior, deterministic RNG behavior, evaluation metadata invariance, invalid case/mapping rejection, and pipeline writes.

Not production-validated: model probabilities, attack efficacy, real checkpoint inference, realized robust accuracy, and any finalized pilot result. No pilot was run.

## 14. Ambiguities and limitations

The frozen design describes the grid as `90 saved model runs × n_conditions × n_severities × R`, while also defining conditions that already name the model modality. This produces a frozen Cartesian count of `32,850` and a condition-consistent semantic count of `10,950`. The remediation preserves the frozen configuration and expected-evaluation fields while recording both counts rather than silently overwriting the design.

The checkpoint files are one per modality/architecture; static source inspection shows five seed-keyed runs inside each checkpoint. The internal tensors were not loaded, so this remains a static finding rather than production validation.

## 15. Conclusion

The static audit failures addressed here are remediated in code and covered by regression tests. The implementation is ready for a separately authorized production-validation phase. No pilot result is claimed, and no production attack/evaluation output should be interpreted as complete until the deferred checkpoint adapter is explicitly authorized and executed against validated inputs.
