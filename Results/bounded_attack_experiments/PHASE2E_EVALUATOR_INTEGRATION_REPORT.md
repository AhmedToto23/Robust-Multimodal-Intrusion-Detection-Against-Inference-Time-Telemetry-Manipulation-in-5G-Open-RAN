# Phase 2E Evaluator Integration Report

## Overall Status

**Phase 2E status: VERIFIED WITH LIMITATIONS**

**Go recommendation: NO-GO until review; stop condition requires review before test partition or full grid.**

This report covers only the requested controlled smoke test on the validation partition for a single case. No pilot run, no full robustness grid, no locked test-partition evaluation, no retraining, no checkpoint modification, no frozen config/severity/bound/seed/RNG modification, no original result modification, no attack tuning after observing attack metrics, no commit, and no push were performed.

## 1. Phase 2D Source Snapshot Verification

**Task 1 status: VERIFIED WITH LIMITATIONS**

Verification was performed by `phase2e_smoke_test/verify_phase2d_snapshot.py` before evaluator integration.

- Historical manifest: `Results/bounded_attack_experiments/PHASE2D_SOURCE_MANIFEST.csv`
- Manifest SHA-256 before verification: `3ef1738e35565aa020a11df429a488b3624c7177714ffa0eea6ec1f1e7945aaa`
- Manifest SHA-256 after verification: `3ef1738e35565aa020a11df429a488b3624c7177714ffa0eea6ec1f1e7945aaa`
- Historical manifest unchanged: `True`
- Manifest rows checked: `22`
- Hash mismatches among manifest rows: `0`
- Saved `phase2d_tests.log` hash match: `True`
- `phase2d_tests.log` SHA-256: `a32ddf8f7312bad3efa41fedc90937959ef82ce4529b83518dd08bffec0c7a5e`
- Coverage gaps: `16`

Limitation: the Phase 2D manifest does not cover all modules relevant to the production pipeline. The gaps were recorded, not silently patched into the historical manifest, in `phase2e_smoke_test/phase2d_snapshot_supplemental_manifest.csv`.

Coverage-gapped paths:

- `Results/bounded_attack_experiments/DESIGN_SPECIFICATION.md`
- `Results/bounded_attack_experiments/attack_rng.py`
- `Results/bounded_attack_experiments/evaluation_harness.py`
- `Results/bounded_attack_experiments/feature_constraints.json`
- `Results/bounded_attack_experiments/preprocessing.py`
- `Results/bounded_attack_experiments/production_data_validation.py`
- `Results/bounded_attack_experiments/tests/test_attack_rng.py`
- `Results/bounded_attack_experiments/tests/test_evaluation_harness.py`
- `Results/bounded_attack_experiments/tests/test_evaluator_interface.py`
- `Results/bounded_attack_experiments/tests/test_feature_constraints.py`
- `Results/bounded_attack_experiments/tests/test_output_pipeline.py`
- `Results/bounded_attack_experiments/tests/test_perturbations.py`
- `Results/bounded_attack_experiments/tests/test_phase2b3_remediation.py`
- `Results/bounded_attack_experiments/tests/test_phase2b_config.py`
- `Results/bounded_attack_experiments/tests/test_phase2b_executors.py`
- `Results/bounded_attack_experiments/tests/test_production_data_validation.py`

Important integrity note: `Results/bounded_attack_experiments/evaluator_interface.py` was briefly modified during implementation work and was restored exactly to the Phase 2D hash `eced580b1064899178029dc610bc1415a17e12f1a746de491a14e03cc0d311b3` before final verification. The real evaluator was added as a separate new file instead of changing the historical interface.

## 2. Real Checkpoint Evaluator Integration

**Task 2 status: VERIFIED WITH LIMITATIONS**

New implementation:

- `Results/bounded_attack_experiments/real_checkpoint_evaluator.py`
- Class: `CheckpointModelEvaluator`
- Prediction API: `dl_comparison_models.predict_logits + sigmoid`
- Input representation: `standardized_model_space_float32`
- Probability order: `["class_0", "class_1_attack"]`
- Threshold: `0.5`
- Checkpoint tensors were loaded only for the requested checkpoint during the Phase 2E smoke test.

Checkpoint used:

- Path: `Models/deep_learning/comparison/network_mlp.pt`
- SHA-256: `cc736ce0eecb4375ef2b1ac8c129a48d42d12fd6b7c95227150766fc3590af8a`
- Modality: `network`
- Architecture: `mlp`
- Requested model seed: `101`
- Available seeds recorded in checkpoint descriptor: `[101, 202, 303, 404, 505]`
- Model run count: `5`
- Feature count: `29`
- Input shape during smoke test: `(635, 29)`
- Output shape during smoke test: `(635, 2)`

Descriptor validation confirmed:

- Checkpoint format version and modality are valid.
- Architecture matches the requested case.
- Requested seed exists in checkpoint runs and seeds.
- Feature names and feature count match preprocessing/static configuration.
- Threshold is finite.
- Loaded checkpoint path and SHA-256 are recorded in `metadata["loaded_checkpoints"]`.

Limitation: only the requested checkpoint was exercised. Other checkpoints and modalities remain unverified.

## 3. Evidence Generator and Controlled Smoke Test

**Task 3 status: VERIFIED WITH LIMITATIONS**

Selected case:

- Config: `C01`
- Severity: `s10`
- Severity value: `0.1`
- Realization: `r01`
- Modality: `network`
- Condition: `network:network`
- Architecture: `mlp`
- Model seed: `101`
- Master seed: `20260`
- Partition: `validation`
- Execution/evaluation ID: `C01__network_network__s10__r01__mlp__network__101`
- Validation rows: `635`

A `ProductionAttackInputBuilder(partition="validation")` was used. The builder partition was validated before use. No saved validation reference prediction file exists; existing saved prediction artifacts were test-only and were not used.

### Clean evaluator equivalence

**Clean equivalence status: VERIFIED WITH LIMITATIONS**

Evidence in `phase2e_smoke_test/clean_prediction_equivalence.json`:

- Reference source: in-session `dl_comparison_models.predict_proba` on validation raw rows
- Reference API: `dl_comparison_models.predict_proba`
- Evaluator API: `dl_comparison_models.predict_logits + sigmoid`
- Sample count: `635`
- Sample IDs match: `True`
- Row index match: `True`
- Probability shape match: `True`
- Maximum absolute probability difference: `2.220446049250313e-16`
- Difference at or below `1e-6`: `True`
- Exact probability agreement: `False`
- Exact class agreement: `1.0`
- Threshold decision agreement: `1.0`
- Checkpoint descriptor validated: `True`

Limitation: equivalence was checked against a generated in-session reference from the existing production API, not a saved validation reference prediction file.

### Attack smoke execution

**Attack smoke status: VERIFIED WITH LIMITATIONS**

The first attempt failed before any attack metric was observed due to `NameError: name 'EvaluationCase' is not defined. Did you mean: 'EvaluationHarness'?`; this was a runner import mistake and was fixed.

The next attempt failed production validation with `radio_stat_ordering: False` because the full builder input contained a radio block with production NaNs while the selected case was network-only. No attack metric was used to tune the attack. The Phase 2E runner was changed to project the validation builder input to the network block only for `harness.generate_attack(...)`.

Projection recorded in `phase2e_summary.json`:

`network-only projection of the validation partition supplied by ProductionAttackInputBuilder; no radio block transformed or evaluated`

Attack provenance from `attack_provenance.json`:

- Modified records: `635`
- Modified features: `["burst_cv", "udp_len_mean"]`
- Requested perturbation fraction: `0.5`
- Realized perturbation fraction: `0.6666666666666666`
- RNG streams: `["subset__network", "direction__network"]`
- Raw validation ok: `True`
- Model validation ok: `True`
- Paired sample order match: `True`
- Attack tuning performed: `False`

Raw validation checks all passed, including `radio_stat_ordering: True` after the network-only projection. Model validation checks all passed, including `dtype_is_checkpoint_float32`, `finite_standardized_values`, and `network_model_roundtrip`.

### Metrics

Metrics in `phase2e_smoke_test/metrics.json`:

| Metric | Clean | Attacked | Difference attacked - clean |
|---|---:|---:|---:|
| Macro F1 | 0.9883699633699634 | 0.9883699633699634 | 0.0 |
| Attack recall | 0.9868995633187773 | 0.9868995633187773 | 0.0 |
| Benign FPR | 0.0 | 0.0 | 0.0 |

Confusion matrix was identical for clean and attacked:

- TN: `177`
- FP: `0`
- FN: `6`
- TP: `452`

Additional paired-prediction inspection from `paired_predictions.csv`:

- Rows: `635`
- Maximum absolute attack-class probability change: `0.0068170571709369465`
- Mean absolute attack-class probability change: `0.0006979861742917611`
- Rows with changed threshold decision: `0`

Limitation: this is a single-case, single-realization, validation-only smoke test. It is not an efficacy result and must not be generalized to the robustness grid.

## 4. Full Test Suite

**Unit test status: VERIFIED**

Final full suite run from `Results/bounded_attack_experiments`:

- Command: `python -m unittest discover -s tests -v`
- Tests: `102`
- Result: `OK`
- `phase2e_unit_tests.log` SHA-256: `6bba92ab06909bd0094e2ea6bf9fd05cbdb76cea279d3fa254d2c4146791d22f`

## 5. Reproducibility Artifacts

Directory: `Results/bounded_attack_experiments/phase2e_smoke_test/`

Primary artifacts:

- `phase2d_source_snapshot_verification.json`
- `phase2d_snapshot_supplemental_manifest.csv`
- `phase2d_source_manifest_copy.csv`
- `phase2e_source_manifest.csv`
- `phase2e_execution.log`
- `phase2e_unit_tests.log`
- `commands.txt`
- `environment.json`
- `smoke_test_selection.json`
- `dataset_hashes.json`
- `evaluator_descriptor.json`
- `clean_prediction_equivalence.json`
- `clean_predictions.csv`
- `sample_order_validation.json`
- `attack_provenance.json`
- `attack_validation.json`
- `paired_predictions.csv`
- `metrics.json`
- `phase2e_summary.json`
- `run_phase2e_smoke_test.py`
- `verify_phase2d_snapshot.py`

Key artifact hashes:

| Artifact | SHA-256 |
|---|---|
| `phase2e_execution.log` | `994fc8b34eb9640e312e1c44fa61e631eea276eccc6266cb08180528af045e84` |
| `phase2e_unit_tests.log` | `6bba92ab06909bd0094e2ea6bf9fd05cbdb76cea279d3fa254d2c4146791d22f` |
| `phase2e_summary.json` | `8f8c7192ce41df86ab2ac6158d986d852c37fa8a255f4d4b8b5dd322059fccfa` |
| `clean_prediction_equivalence.json` | `9003652adfa2d161da4f17598ad2a627f73803a765817df5bea03c8b889c2dc2` |
| `paired_predictions.csv` | `577bc939ee92b2c3a21749a7387af704b1a9aa5ce5392caac673bb93e849797d` |
| `attack_provenance.json` | `29bb7167d6ed632399f34231dc5de9af2ae95c9b978782aa43bf790a8635de91` |
| `metrics.json` | `0a17582a5ca757dc93cdc2ab7a287e895b8044d9b6df34ef64fd2734a6b01229` |
| `evaluator_descriptor.json` | `2825dde3f4edc4bad86fa13cfb0de14f06972af7356e3f7ac750e4d9276f04ac` |

## 6. C12/Radio Evidence

**C12/Radio evidence status: UNVERIFIED**

The requested controlled smoke case was `C01` with `network:network`, so no C12/Radio case was executed. No C12/Radio artifact was fabricated or inferred. Existing Phase 2C/Phase 2D radio evidence was left unchanged.

## 7. Stop Decision

**Decision: STOP. NO-GO until review.**

The Phase 2E smoke test completed with limitations, but the stop condition requires review before any locked test-partition evaluation or full robustness grid. Do not proceed to the full experiment set until the Phase 2E evidence is reviewed and explicitly approved.
