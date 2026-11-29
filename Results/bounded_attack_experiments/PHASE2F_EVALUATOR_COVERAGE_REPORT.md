# Phase 2F — Evaluator Coverage and Smoke-Test Remediation Report

## 1. Overall Status

**Phase 2F overall status: VERIFIED WITH LIMITATIONS**

**Recommendation: NO-GO until independent review and explicit approval.**

This phase covered validation data only. No test-partition evaluation, full robustness grid, additional attack configuration, attack tuning, retraining, checkpoint modification, frozen design change, original publication-result change, commit, or push was performed. No attack was executed in Phase 2F. A successful Network-only validation smoke test does not prove Radio or multimodal evaluator correctness.

## 2. Phase 2E Projection Audit

**Status: VERIFIED WITH LIMITATIONS**

The Phase 2E runner previously used an inline `dataclasses.replace()` block to remove radio-related fields after the full builder input failed radio-stat ordering validation. That block was an ad hoc workaround. It has been replaced with an explicit helper:

- `Results/bounded_attack_experiments/network_projection.py`
- Function: `project_network_only_attack_input()`
- `phase2e_smoke_test/run_phase2e_smoke_test.py` now calls this helper.

The Phase 2E saved artifacts were not rerun or rewritten; the helper was audited against the saved Phase 2E predictions and provenance.

Verified from `phase2f/network_projection_audit.json`:

- Projection selects exactly the 29 production Network features.
- Feature order equals both the Network checkpoint descriptor and frozen preprocessing order.
- Projected matrix shape: `(635, 29)`.
- Projected dtype: `float32`.
- All projected values are finite.
- Sample IDs: 635; unchanged from the validation builder and saved Phase 2E clean predictions.
- Row index: unchanged.
- Saved Phase 2E attacked sample IDs match the projected clean sample IDs.
- Radio and multimodal blocks are removed from values, feature names, sample IDs, raw values, pairing, radio records, mapping validation, and alignment metadata.
- `radio_mapping_verified` is cleared to `False`.
- Phase 2E provenance target block is `network`.
- No Radio feature enters the Network evaluator.
- No multimodal or Radio claim is derived from the Network-only Phase 2E run.

Limitation: this audit verifies the projection and saved Phase 2E ordering only; it does not prove Radio, multimodal, or attack efficacy.

## 3. Perturbation Fraction Explanation

**Status: VERIFIED**

The C01/s10/r01 Phase 2E provenance recorded:

- Requested perturbation fraction: `0.5`.
- Realized perturbation fraction: `0.6666666666666666`.
- Scope: `network_feature_subset`.
- Modified record count: `635`.

Investigation showed that the fraction is computed over eligible configured attack features, not records, not all 29 Network features, and not modified record-feature pairs.

For C01:

- Eligible configured features: `["burst_cv", "tcp_payload_mean", "udp_len_mean"]`.
- Eligible feature count: `3`.
- Selection algorithm: `max(1, ceil(requested_fraction * eligible_feature_count))`.
- Discrete selected feature count: `max(1, ceil(0.5 * 3)) = 2`.
- Realized fraction: `2 / 3 = 0.6666666666666666`.
- Recorded selected features: `["burst_cv", "udp_len_mean"]`.

The realized fraction is reproducible from `phase2e_smoke_test/attack_provenance.json` using `configuration.features`, `perturbation_fractions.network_feature_subset`, and the `feature_subset_selection` primitive record. Both requested and realized values were preserved. The attack selection algorithm was not changed.

Explanation artifact: `phase2f/perturbation_fraction_explanation.json`.

## 4. Radio-Only Clean Evaluator Result

**Status: VERIFIED WITH LIMITATIONS**

Validation-only clean integration used:

- Case: `C02__radio_radio__s05__r01__mlp__radio__101`
- Modality: `radio`
- Architecture: `mlp`
- Model seed: `101`
- Samples: `635`
- Checkpoint: `Models/deep_learning/comparison/radio_mlp.pt`
- Checkpoint SHA-256: `d41cf519d77a7d996b6871c506d96238fba1c902363c90c4866ff848ab5b2312`

Descriptor and input checks:

- Format version, modality, architecture, seed runs, feature count, feature order, preprocessing order, and threshold passed.
- Feature count: `32`.
- Feature order equals frozen Radio order.
- Input shape: `(635, 32)`.
- Output shape: `(635, 2)`.
- Input dtype: `float32`.
- Probabilities finite and in `[0, 1]`.
- Class order: `["class_0", "class_1_attack"]`.
- Sample IDs, paired IDs, and row index match the validation reference frame.
- Threshold decision agreement: `1.0`.
- Maximum absolute probability difference versus `dl_comparison_models.predict_proba`: `2.220446049250313e-16`.

No attack was executed. The reference was generated in-session from the existing production API on validation rows; no saved validation prediction file exists, so equivalence is limited rather than absolute.

Artifacts: `phase2f/radio_clean_equivalence.json`, `radio_descriptor.json`, `radio_predictions.csv`.

## 5. Multimodal Clean Evaluator Result

**Status: VERIFIED WITH LIMITATIONS**

Validation-only clean integration used:

- Case: `C12__multimodal_both__s05__r01__mlp__multimodal__101`
- Modality: `multimodal`
- Architecture: `mlp`
- Model seed: `101`
- Samples: `635`
- Checkpoint: `Models/deep_learning/comparison/multimodal_mlp.pt`
- Checkpoint SHA-256: `d5065c34f975c64e132831af8480b2735bfa68e45982c91dd27d3150c35a9585`

Descriptor and input checks:

- Format version, modality, architecture, seed runs, feature count, feature order, preprocessing order, and threshold passed.
- Feature count: `61`.
- Feature order is exactly Network followed by Radio.
- Input shape: `(635, 61)`.
- Output shape: `(635, 2)`.
- Input dtype: `float32`.
- Probabilities finite and in `[0, 1]`.
- Class order: `["class_0", "class_1_attack"]`.
- Network IDs, Radio IDs, paired IDs, and row index match the validation reference frame.
- Threshold decision agreement: `1.0`.
- Maximum absolute probability difference versus `dl_comparison_models.predict_proba`: `4.336808689942018e-19`.

No attack was executed. The reference was generated in-session from the existing production API on validation rows; no saved validation prediction file exists, so equivalence is limited rather than absolute.

Artifacts: `phase2f/multimodal_clean_equivalence.json`, `multimodal_descriptor.json`, `multimodal_predictions.csv`.

## 6. C12 / Radio Alignment Audit

**Status: VERIFIED WITH LIMITATIONS**

Audit source: `phase2f/c12_alignment_audit.json`.

Validation-only checks:

- Network samples: `635`.
- Radio samples: `635`.
- Paired samples: `635`.
- No sample drop: `True`.
- No reorder: `True`.
- `paired_sample_ids` exactly equals row-wise `(window_id, radio_window_id)` pairs.
- `validate_multimodal_alignment()` returned `ok=True`.
- `unverified=[]`.
- Independent mapping evidence present.
- Production alignment evidence verified: `True`.
- Radio records evidence rows: `7490`.
- Source join rule: one-to-one on normalized scenario and `timestamp_s` as implemented by `multimodal_alignment_v2.py`.

No C12 attack execution was performed and no C12 semantics, bounds, severity, RNG, or alignment rule was changed. The audit confirms validation-only pre-execution alignment and that evaluator integration does not reorder or silently drop paired samples.

## 7. Reproducibility Manifest Coverage

**Status: VERIFIED WITH LIMITATIONS**

New artifacts were created; historical Phase 2D and Phase 2E manifests were not rewritten.

- Manifest: `phase2f/phase2f_source_manifest.csv`
- Manifest rows: `80`
- Manifest SHA-256: `8eb4da6708adc56a7a1dde8ca6cf992056d2c8b942fdc2cf879159f50bba6cc6`
- Reproducibility record: `phase2f/phase2f_reproducibility.json`
- Git commit: `a972bc3f4cf7d2fcaf4524bf6c0c102874d81ca3`
- Working tree: untracked project result directories; no commit or push performed.

Covered categories:

- Phase 2E and Phase 2F runners.
- All directly imported experiment modules.
- All test files, including the new Phase 2F test module.
- Configuration and design descriptors.
- Frozen preprocessing and feature semantics.
- Production adapter, evaluator interface, and real evaluator.
- Dataset and split-manifest hashes.
- Radio records and radio-window feature hashes.
- Checkpoint hashes for the full checkpoint directory.
- Raw execution and test logs.
- Exact commands used.

Environment:

- Python `3.14.7`
- numpy `2.5.5`
- pandas `3.1.1`
- torch `2.15.0+cpu`
- scikit-learn `1.9.1`
- scipy `1.18.1`

Execution evidence:

- `phase2f_execution.log` SHA-256: `de94190de5ef1a2d0f556a140e1244beb0c1cf4b8419cd2e1bb65c897d611e41`
- `phase2f_tests.log` SHA-256: `a8b1e93d21b119cd801d81327a7dc2a2d5f9857de962bd1bfc35353420b946ef`

Note: `tests/test_phase2d_remediation.py` was changed from test-partition inputs to validation-partition inputs and row-count expectations from `802` to `635` to comply with the Phase 2F validation-only restriction. The historical Phase 2D manifest was not changed; the resulting hash difference is recorded only in the Phase 2F manifest.

## 8. Test Results

**Status: VERIFIED**

Full existing suite plus Phase 2F targeted tests:

- Command: `python -m unittest discover -s tests -v`
- Tests run: `110`
- Result: `OK`
- Exit code: `0`
- Duration: `19.298s`
- Raw log: `phase2f/phase2f_tests.log`
- Log SHA-256: `a8b1e93d21b119cd801d81327a7dc2a2d5f9857de962bd1bfc35353420b946ef`

New targeted tests cover:

- Network-only projection feature order.
- Projection sample-ID and row-order preservation.
- Projection dimensionality, dtype, and Radio absence.
- Rejection of unexpected feature names.
- Requested versus realized perturbation-fraction reporting.
- Radio checkpoint descriptor validation.
- Multimodal checkpoint descriptor validation.
- Clean evaluator output validation.

## 9. Remaining Limitations

- Clean evaluator equivalence used in-session production API references; no saved validation reference prediction file exists.
- Only `mlp` with model seed `101` was integrated for Radio and multimodal clean evaluation.
- No Radio, multimodal, or C12 attack was executed.
- No test partition was accessed or evaluated.
- No full robustness grid was run.
- The Phase 2E network-only attack smoke result remains a single-case validation-only smoke test and is not efficacy evidence.
- Phase 2E saved artifacts were not regenerated after replacing the inline projection with the explicit helper; the helper is verified against saved artifacts and new tests.
- Phase 2D historical manifest no longer matches the validation-only-adjusted Phase 2D test file; this is recorded in the Phase 2F manifest rather than silently rewriting history.

## 10. GO / NO-GO Recommendation

**NO-GO until independent review and explicit approval.**

Phase 2F confirms validation-only clean evaluator coverage for Network projection, Radio, and multimodal MLP seed 101, plus C12 alignment integrity. It does not authorize or justify the full robustness experiment, test-partition evaluation, or any claim of multimodal robustness.

**STOP after this report.**
