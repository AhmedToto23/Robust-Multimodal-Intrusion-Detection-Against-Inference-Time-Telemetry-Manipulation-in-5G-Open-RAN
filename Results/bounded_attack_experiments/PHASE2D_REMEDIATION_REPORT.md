# Phase 2D — Production Integration Remediation Report

Generated: 2026-11-26  
Scope: `Results/bounded_attack_experiments/` only.  
Decision: remediation report only; no pilot was run.

Status labels used in this report are exactly: `VERIFIED`, `VERIFIED WITH LIMITATIONS`, `UNVERIFIED`, `FAILED`.

## 1. Executive summary

Status: VERIFIED WITH LIMITATIONS

The Phase 2C blockers were addressed as follows:

1. A read-only production adapter now constructs `AttackInput` from real frozen artifacts with `feature_space="model"`, explicit feature order, split-manifest IDs, exact raw values, standardized float32 model inputs, radio records, and C12 mapping metadata.
2. A complete network-feature semantics module classifies all 29 frozen network features and defines an explicit integer-reconstruction policy. Exact raw values are carried alongside standardized values, so unsafe inverse reconstruction is not required.
3. Radio recomputation now reproduces the production pipeline: source-key deduplication, finite-value filtering, `puschSnr` saturation exclusion, deterministic row ordering, `std(ddof=0)`, and conflict rejection.
4. C12 production mapping evidence is wired into the adapter and checked again by `validate_multimodal_alignment()`.
5. A real evaluator handoff adapter was added. It validates descriptors, feature width, finiteness, and output shape without loading checkpoint tensors or performing inference. A real evaluator must still be injected externally.
6. The full relevant suite was executed and saved: 102 tests, `OK`, `EXIT_CODE=0`.

No attack experiment, inference, checkpoint tensor load, training/retraining, test-split unlock, split-manifest modification, frozen config/seed/RNG change, legacy-result/notebook change, deletion, commit, or push was performed.

## 2. Files inspected and changed

Status: VERIFIED

Source identity is recorded in `Results/bounded_attack_experiments/PHASE2D_SOURCE_MANIFEST.csv` with SHA-256 hashes.

Added:

- `Results/bounded_attack_experiments/feature_semantics.py`
- `Results/bounded_attack_experiments/production_attack_adapter.py`
- `Results/bounded_attack_experiments/tests/test_phase2d_remediation.py`
- `Results/bounded_attack_experiments/logs/phase2d_tests.log`
- `Results/bounded_attack_experiments/PHASE2D_SOURCE_MANIFEST.csv`
- `Results/bounded_attack_experiments/PHASE2D_REMEDIATION_REPORT.md`

Modified:

- `Results/bounded_attack_experiments/attack_executors.py`
- `Results/bounded_attack_experiments/perturbations.py`
- `Results/bounded_attack_experiments/phase2b_config.py`
- `Results/bounded_attack_experiments/evaluator_interface.py`

Production sources inspected and left read-only:

- `Radio Dataset/radio_preprocessing_v2.py`
- `Radio Dataset/radio_clean.csv`
- `Radio Dataset/radio_window_features_v2.csv`
- `Radio Dataset/radio_feature_columns_v2.json`
- `Multimodal Datasets/multimodal_dataset_v2.csv`
- `Multimodal Datasets/multimodal_alignment_v2.py`
- `Network Dataset/network_feature_columns.json`
- `Results/split_manifest.csv`
- `Results/deep_learning_comparison/feature_names_and_preprocessing.json`
- `Results/deep_learning_comparison/configuration_used.json`
- `Models/deep_learning/comparison/dl_comparison_models.py`
- `05_deep_learning_comparison.ipynb`
- `04_baseline_models.ipynb`

`git status --short` still shows `Results/bounded_attack_experiments/` as untracked. No commit or staging was performed; the SHA-256 manifest is the source snapshot for this report.

## 3. Production `AttackInput` adapter

Status: VERIFIED

Implemented in `production_attack_adapter.py`:

- `ProductionAttackInputBuilder`
- `build_production_attack_input(partition="test")`
- `sha256_file()`
- `multimodal_features_from_raw_values()`
- `multimodal_features_from_attack_result()`

Verified behavior:

| Check | Result |
|---|---|
| Production data validation | `validate_production_data()` passes |
| Default partition | `test` |
| Supported partitions | `train`, `validation`, `test` |
| Split unlock | rejected; no unlock flag exists |
| Network model input shape | `(802, 29)` |
| Radio model input shape | `(802, 32)` |
| Model input dtype | `float32` for both blocks |
| Multimodal assembly | `(802, 61)`, exactly network followed by radio |
| Raw values shape | identical to model-value shapes |
| Raw value source | `Multimodal Datasets/multimodal_dataset_v2.csv` |
| Provenance marker | `partition_lock="LOCKED"`, `split_unlock_attempted=False` |

The adapter supplies both:

- exact raw values in `AttackInput.raw_values`;
- frozen standardized model-space values in `AttackInput.values`.

This removes the Phase 2C condition where `feature_space="model"` existed only in unit tests.

## 4. Integer reconstruction policy

Status: VERIFIED WITH LIMITATIONS

Implemented in `feature_semantics.py`, `attack_executors.py`, and `production_attack_adapter.py`.

Complete frozen network-feature classification:

- `A_integer_semantic`: `pkts`, `bytes`, `n_src`, `n_dst`, `n_sport`, `n_dport`.
- `B_continuous`: `gtp_frac`, `tcp_payload_mean`, `udp_len_mean`, `ent_src`, `ent_dst`, `ent_dport`.
- `C_derived_special`: `mean_len`, `std_len`, `min_len`, `max_len`, `burst_cv`, protocol shares, TCP flag shares, `top_src_share`, `top_dst_share`, `top_dport_share`.

Decision implemented:

- `bytes` is integer-semantic but unsafe for inverse-rounding reconstruction.
- `min_len` and `max_len` are derived special features but are inverse-rounding safe.
- Exact raw values are preserved in `AttackInput.raw_values` and used by `_raw_values_from_input()`.
- Inverse-rounding validation skips only unsafe features when no exact raw values are supplied.
- Integer reconstruction metadata records whether values came from exact caller-supplied raw values or inverse fallback.

Verification evidence:

- `validate_network_feature_coverage()` passes for all 29 frozen network features.
- Production adapter exact raw values match `_raw_values_from_input()` exactly for network and radio.
- Standardized production values match `apply_preprocessing(raw_values, feature_names, block)` exactly.
- Inverse reconstruction from standardized float32 values produced a `bytes` max absolute error greater than `0.1`, confirming why exact raw values are required.

Limitation:

- No saved standardized raw-feature `*.npy`/`*.npz` arrays were found, so reconstruction from saved standardized arrays remains `UNVERIFIED`. The implemented policy avoids depending on that unavailable evidence by supplying exact raw values from the frozen CSV.

## 5. Radio production-equivalent recomputation

Status: VERIFIED

Implemented in `perturbations.py`, `phase2b_config.py`, and `attack_executors.py`.

The bounded pipeline now mirrors `Radio Dataset/radio_preprocessing_v2.py`:

- source dedup key: `(scenario, ue_id, timestamp_ms)`;
- deterministic ordering by `file_row`;
- payload-conflict detection raises `ValueError` instead of silently dropping rows;
- finite-value mask via `np.isfinite`;
- `puschSnr == 63.5` saturation exclusion;
- eight KPIs times four statistics;
- `std(ddof=0)`;
- reports deduplicated before targeting/rec computation;
- provenance records `deduplication`, `finite_excluded_rows`, `valid_mask_excluded_rows`, and `saturation_excluded_rows`.

Verification evidence against real production artifacts:

| Check | Result |
|---|---|
| Expected radio feature shape | `(4590, 32)` |
| Extra duplicate rows under production key | `35` |
| Conflicting duplicate groups | `0` |
| Max absolute difference vs `radio_window_features_v2.csv` | `3.552713678800501e-15` |
| Feature mismatches at `atol=1e-9` | `0` |

Synthetic fixtures that do not contain the production radio source key are not deduplicated; provenance explicitly records `source_order_equivalent=False` and states that deduplication is not claimed for that input.

## 6. C12 production alignment

Status: VERIFIED WITH LIMITATIONS

Implemented in `production_attack_adapter.py` and `attack_executors.py`.

The adapter derives:

- `scenario_ids`;
- `row_index`;
- `sample_ids`;
- `paired_sample_ids`;
- `radio_ids`;
- `radio_records`;
- `radio_scenario_ids`;
- `radio_row_index`;

from `Multimodal Datasets/multimodal_dataset_v2.csv` and `Radio Dataset/radio_clean.csv`.

Verification evidence:

- `radio_mapping_validation["ok"]` is `True`.
- `validate_multimodal_alignment(attack_input)` returns `ok=True`.
- `aligned_one_to_one=True`.
- All individual alignment checks are `True`.
- `production_alignment_evidence_verified=True`.
- `unverified=[]`.

Limitation:

- No C12 attack execution or pilot evaluation was performed. This report verifies adapter wiring and pre-execution alignment evidence only.

## 7. Evaluator handoff

Status: VERIFIED WITH LIMITATIONS

Implemented in `evaluator_interface.py`:

- `_coerce_evaluator_features()`
- `ProductionEvaluatorAdapter`

Verified behavior:

- static checkpoint inventory remains verified without tensor loading;
- evaluator descriptors are validated for modality, architecture, seeds, and feature count;
- feature arrays are validated for mapping, shape, width, and finiteness;
- evaluator outputs are validated for `(n_rows, 2)` shape and finite probabilities;
- a fake real evaluator confirmed handoff with `predict_proba()`;
- adapter metadata records `checkpoint_loading_performed=False` and `inference_performed_by_adapter=False`;
- invalid feature width raises `ValueError`.

Limitations:

- Real inference is prohibited by the Phase 2D scope, so no real checkpoint was loaded and no real model prediction was produced.
- `ProductionEvaluatorAdapter` requires an externally supplied evaluator implementation. That real evaluator remains outside this remediation report.

## 8. RNG, configuration, and split invariants

Status: VERIFIED

- No frozen config, severity, master seed, model seed, architecture list, bound, or RNG derivation was changed.
- `attack_rng.py` remains untouched.
- `Results/split_manifest.csv` was read only.
- The adapter defaults to `partition="test"` and rejects unsupported/unlock-style values.
- `ProductionAttackInputBuilder.provenance()` records `partition_lock="LOCKED"` and `split_unlock_attempted=False`.
- No test partition was unlocked or modified.

## 9. Test execution evidence

Status: VERIFIED

Command executed from `Results/bounded_attack_experiments/`:

```powershell
python -m unittest discover -s tests -v > logs\phase2d_tests.log 2>&1
```

Raw saved evidence:

- `Results/bounded_attack_experiments/logs/phase2d_tests.log`
- SHA-256: `a32ddf8f7312bad3efa41fedc90937959ef82ce4529b83518dd08bffec0c7a5e`

Result:

```text
Ran 102 tests in 27.389s

OK
EXIT_CODE=0
```

New Phase 2D regression coverage includes:

- production radio equivalence after deduplication;
- conflicting-duplicate rejection;
- complete network-feature semantic coverage;
- exact production raw-value preservation;
- standardized preprocessing equality;
- split lock and unlock rejection;
- C12 production mapping/alignment;
- multimodal order and dtype;
- evaluator handoff validation without tensor loading.

No generated bytecode from `compileall` is included in the raw test log; the saved log is the direct output of the full unit suite.

## 10. Requirement disposition

| Phase 2C blocker / Phase 2D requirement | Status |
|---|---|
| Production adapter constructs `AttackInput` from real artifacts | VERIFIED |
| Complete integer classification and reconstruction policy | VERIFIED WITH LIMITATIONS |
| Radio source-equivalent dedup, finite filtering, saturation exclusion, aggregation | VERIFIED |
| C12 production mapping evidence wired into validator inputs | VERIFIED WITH LIMITATIONS |
| Real evaluator adapter compatibility without changing attack randomness | VERIFIED WITH LIMITATIONS |
| Saved raw test log and source snapshot | VERIFIED |
| No pilot, inference, tensor load, training, unlock, deletion, commit, or push | VERIFIED |

## 11. Remaining limitations

Status: VERIFIED WITH LIMITATIONS

1. Reconstruction from saved standardized arrays remains `UNVERIFIED` because no such arrays exist in the saved artifacts. Exact raw values from the frozen CSV are used instead.
2. Real evaluator execution remains `UNVERIFIED` because inference and checkpoint tensor loading are prohibited in this phase.
3. No pilot was executed; C12, radio recomputation, multimodal assembly, and evaluator handoff are verified only at adapter/pre-execution level.
4. The bounded-experiment directory remains untracked in git; the SHA-256 source manifest is the reproducible source identity for this report.
5. Synthetic radio fixtures without the production source key cannot claim source deduplication; they are explicitly marked as order-equivalent only by input order.

## 12. Final decision

Status: VERIFIED WITH LIMITATIONS

Decision: STOP AFTER REPORT.

All Phase 2D remediation deliverables were produced and the full safe unit suite passed. Do not proceed to a pilot from this report. A later pilot would still require explicit authorization, a real evaluator implementation, and a fresh run-specific source/test snapshot.
