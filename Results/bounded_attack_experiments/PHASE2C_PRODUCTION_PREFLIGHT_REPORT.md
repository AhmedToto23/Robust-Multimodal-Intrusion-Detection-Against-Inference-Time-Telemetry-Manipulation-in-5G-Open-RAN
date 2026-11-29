# Phase 2C — Read-Only Production Integration Preflight Report

## 1. Executive decision

**Status: FAILED — STOP. Do not proceed to a pilot.**

Production feature ordering, preprocessing artifacts, checkpoint inventory, evaluator static interface, and frozen RNG derivation are largely understood and consistent. However, three critical production-integration requirements are not satisfied:

1. **No production code constructs `AttackInput`.** The `feature_space="model"` path exists only in unit tests; the real loader still consumes standardized arrays directly.
2. **Integer reconstruction is not proven and is incomplete.** No saved standardized raw-feature arrays are available for a true reconstruction comparison. A read-only proxy from real raw CSV rows shows inverse float32 values are never exactly integer, the five semantic integer columns are recovered by rounding, but three additional integer-valued Network columns (`bytes`, `min_len`, `max_len`) are not covered by semantic rounding and `bytes` can miss by 2.0 after rounding the current semantic set.
3. **Radio recomputation does not match the source feature pipeline.** `radio_clean.csv` contains 35 duplicate extra rows under the production dedup key, while `_target_radio_records()` does not deduplicate. Recomputation from raw report rows changes mean/std values in 35 windows relative to `radio_window_features_v2.csv`. Deduplicated recomputation matches exactly.

C12 mapping evidence exists in the production dataset and alignment source, but it is not wired into a production `AttackInput` adapter, so end-to-end C12 production alignment remains unverified. The static evaluator blocks real inference. No pilot, attack, inference, training, tensor load, or commit was performed in this audit.

## 2. Files inspected

Status: VERIFIED

- `05_deep_learning_comparison.ipynb`: production load, split reconstruction, feature choice, preprocessing fit/apply/invert, test model input construction, checkpoint export.
- `04_baseline_models.ipynb`: split-manifest generation.
- `Models/deep_learning/comparison/dl_comparison_models.py`: production apply/invert preprocessing and evaluator-facing prediction APIs.
- `Results/deep_learning_comparison/feature_names_and_preprocessing.json`: frozen feature order/preprocessing artifact.
- `Results/deep_learning_comparison/configuration_used.json`: frozen seeds, architectures, threshold, split hashes.
- `Models/deep_learning/comparison/*.pt`: checkpoint filenames and metadata opcodes only; tensor data was not read.
- `Results/bounded_attack_experiments/preprocessing.py`: bounded preprocessing adapter.
- `Results/bounded_attack_experiments/attack_executors.py`: `AttackInput`, `AttackResult`, feature-space conversion, validation, C12 alignment, radio filtering/recompute.
- `Results/bounded_attack_experiments/perturbations.py`: radio statistic recomputation.
- `Results/bounded_attack_experiments/production_data_validation.py`: real dataset paths, schemas, expected row counts, mapping validator.
- `Results/bounded_attack_experiments/evaluation_harness.py`: production case forwarding and evaluator interface.
- `Results/bounded_attack_experiments/evaluator_interface.py`: static checkpoint inventory and inference-blocking evaluator.
- `Results/bounded_attack_experiments/attack_rng.py`: frozen seed derivation and RNG primitives.
- `Radio Dataset/radio_preprocessing_v2.py`: production radio dedup, quality flags, saturation handling, aggregation.
- `Radio Dataset/radio_clean.csv`, `Radio Dataset/radio_window_features_v2.csv`: read-only CSV comparisons.
- `Multimodal Datasets/multimodal_alignment_v2.py`, `Multimodal Datasets/multimodal_dataset_v2.csv`: production join and mapping evidence.
- `Network Dataset/network_feature_columns.json`, `Radio Dataset/radio_feature_columns_v2.json`: frozen feature lists.
- `Results/bounded_attack_experiments/feature_constraints.json`: Phase 2B registry/data types.
- `Results/bounded_attack_experiments/tests/*`: static test inventory.
- `FOUNDATION_VALIDATION.md`, `PHASE2B_VALIDATION.md`, `PHASE2B_REMEDIATION_REPORT.md`, `PHASE2B1_VALIDATION_REPORT.md`, `PHASE2B3_REMEDIATION_REPORT.md`: saved test-claim reports.
- `Results/bounded_attack_experiments/pilot_results/`: empty; no pilot artifacts.

No saved standalone `*.log`, `*.out`, or raw `Ran ... tests` output file was found in the bounded-experiment directory.

## 3. Production data-loading path

### 3.1 Production deep-learning path

Status: VERIFIED

`05_deep_learning_comparison.ipynb:1712-1717` loads:

- `Multimodal Datasets/multimodal_dataset_v2.csv`
- `Network Dataset/network_feature_columns.json`
- `Radio Dataset/radio_feature_columns_v2.json`
- `Results/split_manifest.csv`
- `Results/baseline_report.md`

`05_deep_learning_comparison.ipynb:1841-1842` selects:

- Network: `net_meta["feature_cols"]` (29 features).
- Radio: `radio_meta["model_feature_profiles"]["A_conservative_core"]` (32 features).
- Multimodal: network order + radio order (61 features).

`05_deep_learning_comparison.ipynb:2232-2246` fits preprocessing on training rows only. `05_deep_learning_comparison.ipynb:2765-2778` defines apply/invert preprocessing. `05_deep_learning_comparison.ipynb:3300-3305` unlocks test and constructs `Z_TEST` from test rows with the frozen preprocessing. Model inputs are standardized float32 arrays, not raw arrays.

`04_baseline_models.ipynb` creates `Results/split_manifest.csv`. `05_deep_learning_comparison.ipynb` cell 12 reconstructs partitions, checks that manifest row order, IDs, scenarios, labels, and scenario-level partition assignment agree with the dataset, hashes the manifest, and uses `PartitionStore` to keep the test partition locked until `unlock_test()`.

`Multimodal Datasets/multimodal_alignment_v2.py:459-479` builds the production multimodal dataset by one-to-one inner join of Network and Radio rows on `scenario_normalized` plus `timestamp_s`, then sorts by `timestamp_s`, `scenario`, `window_id`.

### 3.2 Bounded Phase 2B path

Status: FAILED

`evaluation_harness.py:391-406` accepts a caller-supplied `AttackInput` and forwards it to `execute_attack()`. It does not load the production dataset, manifest, feature columns, or preprocessing artifact.

`attack_executors.py:46-74` defines `AttackInput`/`AttackResult`. `attack_executors.py:123-126` accepts only `feature_space in {"raw", "model"}`. `attack_executors.py:191-220` converts model-space inputs to raw for attack generation and returns standardized float32 `AttackResult.values` plus `raw_values`.

`feature_space="model"` is used only in `tests/test_phase2b3_remediation.py`. No notebook or production `.py` constructs `AttackInput` or passes `feature_space="model"`. Therefore the real data-loader-to-`AttackInput` integration does not currently exist.

## 4. Preprocessing verification

Status: VERIFIED WITH LIMITATIONS

Read-only JSON/CSV/source inspection established:

| Check | Result |
|---|---|
| Artifact | `Results/deep_learning_comparison/feature_names_and_preprocessing.json` |
| Written by | `05_deep_learning_comparison.ipynb` cell 43; same `PREP[m]` written into checkpoints and JSON |
| Used by production loader | `dl_comparison_models.py:179-187` applies `ckpt["preprocessing"]` |
| Used by bounded inversion/re-standardization | `preprocessing.py:92-116`; `attack_executors.py:191-220` |
| Network/Radio/Multimodal counts | 29 / 32 / 61 |
| Feature order | Artifact order equals registry JSON, network JSON, Radio Profile A, and `FEATURES` in notebook |
| Multimodal order | Exactly network + radio |
| Median imputer | `median, fitted on training rows only` |
| Scaler | `standardisation (ddof=0) after imputation, fitted on training rows only` |
| `n_train_rows` | 2702 for all three blocks |
| Scale validity | all finite and non-zero |
| Median/mean/scale arrays | finite; multimodal arrays exactly concatenate network + radio arrays |
| Float32 conversion | production and bounded apply paths cast standardized arrays to float32 |
| Missing-value handling | NaN replaced by training median before standardization |

Limitation: checkpoint metadata was inspected without tensor loading. Live checkpoint preprocessing consumption was not exercised because inference is prohibited.

## 5. Integer reconstruction findings

### 5.1 Integer-semantic definitions

Status: VERIFIED WITH LIMITATIONS

- `attack_executors.py:36` semantic integer set: `pkts`, `n_src`, `n_dst`, `n_sport`, `n_dport`.
- `feature_constraints.json` `data_type == "int64"` Network features: `n_src`, `n_dst`.
- Read-only inspection of `multimodal_dataset_v2.csv` found integer-valued Network columns: `pkts`, `bytes`, `min_len`, `max_len`, `n_src`, `n_dst`, `n_sport`, `n_dport`.

The semantic set used by code is narrower than the set of integer-valued columns in the real data.

### 5.2 Reconstruction source availability

Status: UNVERIFIED

No saved standardized raw-feature `*.npy`/`*.npz` arrays were found. `Results/deep_learning_comparison/run_cache/*.pt` files are training run caches and were not loaded. Therefore recovery from actual saved standardized arrays cannot be verified.

### 5.3 Read-only proxy comparison

Status: VERIFIED WITH LIMITATIONS

A read-only in-memory check used real raw `multimodal_dataset_v2.csv` rows and the saved JSON preprocessing: standardize to float32, invert, then round only the current semantic integer set. Row count: 4139.

| Feature | Inverse exact matches | Inverse mismatches | Max inverse abs error | Semantic-round exact matches | Semantic-round mismatches | Max rounded abs error |
|---|---:|---:|---:|---:|---:|---:|
| pkts | 0 | 4139 | 0.00118585 | 4139 | 0 | 0.0 |
| n_src | 0 | 4139 | 6.27893e-08 | 4139 | 0 | 0.0 |
| n_dst | 0 | 4139 | 8.65775e-08 | 4139 | 0 | 0.0 |
| n_sport | 0 | 4139 | 0.000418568 | 4139 | 0 | 0.0 |
| n_dport | 0 | 4139 | 4.43021e-05 | 4139 | 0 | 0.0 |
| bytes | 0 | 4139 | 2.38858 | 4098 | 41 | 2.0 |
| min_len | 0 | 4139 | 2.73176e-05 | 4139 | 0 | 0.0 |
| max_len | 0 | 4139 | 0.000248817 | 4139 | 0 | 0.0 |

Interpretation:

- Raw inverse reconstruction is never exactly integer because standardization stores float32 z-scores.
- Rounding the current five-column semantic set exactly restored those five columns in this proxy.
- `bytes`, `min_len`, and `max_len` are integer-valued in the real data but are not in the semantic rounding set; `bytes` has 41 mismatches and a maximum rounded error of 2.0.
- Rounding is not proof of recovery from saved standardized arrays because such arrays were unavailable.

### 5.4 Conclusion

Status: FAILED

Integer reconstruction is not justified for all integer-valued Network features. A pilot requires either a documented decision that `bytes`/`min_len`/`max_len` are continuous for attack purposes or a redesign that defines and applies a complete integer-reconstruction policy.

## 6. C12 alignment findings

Status: VERIFIED WITH LIMITATIONS

Independent production evidence exists:

- `multimodal_alignment_v2.py:459-479` joins Network and Radio on normalized scenario and timestamp with `validate="one_to_one"`.
- `multimodal_dataset_v2.csv` contains `window_id`, `radio_window_id`, `scenario`, `radio_scenario`, and `timestamp_s`.
- Read-only CSV check on 4139 rows:
  - `window_id` unique: True.
  - `radio_window_id` unique: True.
  - normalized `scenario` equals normalized `radio_scenario`: True.
  - normalized `radio_window_id` scenario prefix equals normalized `radio_scenario`: True.
  - encoded radio timestamp equals `timestamp_s`: True.
  - no nulls in the five mapping columns.

`attack_executors.py:359-458` requires independent mapping evidence from `radio_records`; caller-supplied `paired_sample_ids` alone is rejected. `production_data_validation.py:462-529` validates window presence and scenario/timestamp consistency from real radio records.

Limitations:

- No production adapter derives `AttackInput.scenario_ids`, `row_index`, `paired_sample_ids`, `radio_records`, `radio_scenario_ids`, or `radio_row_index` from `multimodal_dataset_v2.csv` and `radio_clean.csv`.
- `validate_multimodal_alignment()` still requires caller-supplied ordering metadata; it does not itself query the production dataset.
- No C12 execution on production data was performed.

Therefore production mapping evidence exists independently, but C12 production integration is not established end-to-end.

## 7. Radio mapping and KPI recomputation findings

### 7.1 Source pipeline

Status: VERIFIED

`Radio Dataset/radio_preprocessing_v2.py` establishes:

- duplicate key `(scenario, ue_id, timestamp_ms)` at line 86;
- `std(ddof=0)` at lines 91-92 and 504;
- `puschSnr` saturation code 63.5 at line 95;
- saturation flag at line 470;
- validity mask `notna & isfinite`, with 63.5 excluded for `puschSnr`, at lines 490-496;
- grouping by `(scenario, timestamp_s)` for count/mean/std/min/max at lines 499-510;
- `radio_window_id = scenario@timestamp_s` at line 573.

### 7.2 Bounded recomputation

Status: FAILED

`perturbations.py:240-294` uses count/mean/std/min/max with `std_ddof=0`, excludes `saturation_code`, and groups by window. `attack_executors.py:715-738` filters report rows to target window IDs and records excluded rows/windows.

Critical mismatch:

- `radio_clean.csv` has 7490 rows and 4590 windows.
- There are 35 duplicate extra rows under `(scenario, ue_id, timestamp_ms)`.
- `_target_radio_records()` filters by `radio_window_id` only and does not deduplicate.
- Recomputing from raw `radio_clean.csv` mismatches `radio_window_features_v2.csv` in 35 windows for mean/std of all eight model KPIs.
- Recomputing after deduplication matches all 32 model features exactly at `atol=1e-9`.

Read-only mismatch counts from raw non-deduplicated records:

| KPI | mean mismatches | std mismatches | max mean abs error | max std abs error |
|---|---:|---:|---:|---:|
| rsrq | 6 | 6 | 0.583333 | 0.100084 |
| dlMcs | 12 | 12 | 3.0 | 0.514719 |
| ulMcs | 13 | 13 | 1.33333 | 0.228764 |
| dlBler | 12 | 12 | 0.0262008 | 0.00449535 |
| ulBler | 18 | 18 | 0.046304 | 0.00794451 |
| pcmax | 4 | 4 | 0.166667 | 0.0285955 |
| pucchSnr | 15 | 15 | 0.666667 | 0.114382 |
| puschSnr | 16 | 16 | 1.08333 | 0.185871 |

`min` and `max` mismatches were zero for all eight KPIs.

### 7.3 Report-count and non-finite handling

Status: FAILED

- Target windows are filtered exactly by ID in `_target_radio_records()`, so unrelated window IDs would be excluded once target IDs are supplied.
- `production_data_validation.py:462-519` checks window presence, uniqueness, scenario, and timestamp consistency, but does not verify an expected report count per window.
- Source aggregation requires `np.isfinite`; bounded `radio_statistics_from_records()` at `perturbations.py:255-257` uses only `notna`. Current KPI columns contain zero infinities, so this has no present-data effect, but the pipelines are not equivalent for general non-finite values.
- Multiple reports per window are grouped correctly, but only after the missing deduplication step is fixed.

## 8. Checkpoint and evaluator compatibility

### 8.1 Checkpoint inventory

Status: VERIFIED

Read-only filename and ZIP pickle-opcode inspection of `Models/deep_learning/comparison/*.pt` found exactly 18 checkpoints:

- modalities: `network`, `radio`, `multimodal`;
- architectures: `mlp`, `cnn`, `lstm`, `gru`, `resmlp`, `ft_transformer`;
- all 18 modality/architecture combinations present, no extras;
- metadata strings and integer opcodes for each file identify matching modality/architecture and seeds `101, 202, 303, 404, 505`;
- no tensor data entries were read.

`configuration_used.json:2-72` confirms those seeds and architectures; training `global_seed` is 2025, distinct from attack `MASTER_SEED=20260`.

### 8.2 Input dimensions and standardized contract

Status: VERIFIED

`evaluator_interface.py:165-178` verifies feature order/counts (29/32/61, multimodal concatenation). `evaluator_interface.py:180-192` verifies checkpoint names. `dl_comparison_models.py:179-187,207-221` expects standardized float32 inputs; `predict_proba()` accepts a raw DataFrame and applies checkpoint preprocessing internally, while `predict_logits()` accepts model-space `Z`.

`AttackResult.values` is a mapping of standardized float32 arrays (`attack_executors.py:65-74,168-184`), structurally compatible with `predict_logits()`-style model-space input.

### 8.3 End-to-end evaluator handoff

Status: UNVERIFIED

`evaluator_interface.py:261-265` raises `RuntimeError` for `StaticCheckpointEvaluator.predict_proba()`. `evaluation_harness.py` defines an abstract `ModelEvaluationInterface.predict_proba()`. No production caller passes `AttackResult.values` to a real evaluator.

Paired clean/attacked ordering is structurally preserved through `AttackResult.sample_ids` and validation, but no production run demonstrates it with real split-manifest IDs.

## 9. RNG and provenance findings

### 9.1 Frozen parent derivation

Status: VERIFIED

`attack_rng.py:30-61,82-125` derives seeds from design version, master seed, family, config ID, severity ID, realization ID, modality, target block, and stream namespace only. `make_seed_spec()` explicitly rejects `model_seed` and `architecture` at lines 95-98. Evaluation IDs are not inputs.

`evaluation_harness.py:394-406` forwards attack dimensions only; evaluation ID and evaluation metadata are stored as metadata in `attack_executors.py:249-255`.

### 9.2 KPI/purpose child streams

Status: VERIFIED WITH LIMITATIONS

`attack_executors.py:559-614` derives child generators from the frozen parent stable seed via `stable_seed(parent, "domain_separated_stream", purpose, "block", target, "kpi", kpi)`, preserving frozen parent specs. Production call sites are in C07/C08/C10/C12. Distinct intended purposes/KPIs have distinct preimages.

Limitation: provenance records `parent_stream`, `purpose`, `kpi`, and `child_seed`, but not an explicit child preimage; reproducing a child requires the code formula. SHA-256 is truncated to 32 bits, so collision is theoretically possible though not observed.

### 9.3 Paired-comparison behavior

Status: VERIFIED

Attack realization depends on severity/realization/config but not architecture or model seed, so the same attack realization can be paired across architecture/model-seed evaluator runs. No new draws were generated in this audit.

### 9.4 Provenance sufficiency

Status: VERIFIED WITH LIMITATIONS

`attack_rng.py:128-139` records stable seed and parent preimage. `attack_executors.py:250-296,658-700` records RNG streams, bounds, primitive operations, modified features, and support notes. `evaluation_harness.py:408-469` and `output_pipeline.py:144-164` preserve full nested JSON and flat JSON summaries. No production pilot provenance exists to inspect.

## 10. Test execution evidence

Status: VERIFIED WITH LIMITATIONS

Static inspection found 94 `def test_*` methods across 10 modules:

- `test_attack_rng.py`: 8
- `test_feature_constraints.py`: 6
- `test_perturbations.py`: 11
- `test_phase2b_config.py`: 14
- `test_phase2b_executors.py`: 10
- `test_evaluation_harness.py`: 24
- `test_output_pipeline.py`: 5
- `test_evaluator_interface.py`: 3
- `test_production_data_validation.py`: 3
- `test_phase2b3_remediation.py`: 10

Saved reports claim:

- `PHASE2B1_VALIDATION_REPORT.md`: 84 tests, OK.
- `PHASE2B3_REMEDIATION_REPORT.md`: 94 tests, OK.

No standalone raw test log, commit hash, file hash, or timestamped source manifest accompanies those claims. The entire bounded-experiment directory is currently untracked in `git status --short`, so report claims are not tied to a repository snapshot.

This Phase 2C audit did not run tests because the strict read-only restriction prohibits generated bytecode/outputs. Tests actually executed in prior work are not production-integration evidence. `pilot_results/` is empty; no attack results, probabilities, metrics, or robustness outputs exist.

## 11. Blockers and unresolved assumptions

Status: FAILED

1. **No production `AttackInput` adapter** from `multimodal_dataset_v2.csv`, `split_manifest.csv`, `radio_clean.csv`, and frozen preprocessing JSON. `feature_space="model"` is test-only.
2. **Integer reconstruction blocked**: no saved standardized arrays; inverse never exact; semantic rounding excludes `bytes`, `min_len`, `max_len`; 41 `bytes` mismatches in proxy with max rounded error 2.0.
3. **Radio recomputation blocked**: production dedup key is not applied by bounded recomputation; 35 windows mismatch source mean/std; non-finite validity differs.
4. **C12 end-to-end blocked**: production mapping evidence exists but is not wired to validator inputs; no real-data execution.
5. **Evaluator handoff blocked**: static evaluator refuses inference; no authorized real adapter and no demonstrated paired clean/attacked evaluation.
6. **Test evidence incomplete**: source tests exist and reports claim passes, but no independent raw log/source snapshot and no production integration test.
7. **Untracked workspace**: `Results/bounded_attack_experiments/` is untracked, so source identity for claimed test runs is not reproducible from git.

## 12. Final recommendation

Status: FAILED — STOP

Do not proceed to a pilot. Required evidence before reconsidering:

1. A production adapter that constructs `AttackInput` with explicit `feature_space="model"`, verified feature order, split-manifest IDs, radio report records, and independent C12 mapping fields from real artifacts.
2. A documented and implemented integer-reconstruction policy covering every integer-valued Network column, plus a read-only or pilot-safe comparison against actual standardized arrays if those arrays are produced.
3. Radio report selection aligned with the source dedup key and finite-value mask, with exact recomputation equality against `radio_window_features_v2.csv` before any attack transformation.
4. A real evaluator adapter compatibility check that preserves paired clean/attacked ordering without changing attack randomness.
5. A saved raw test log plus source snapshot for the exact suite version intended for the pilot.

Until these are resolved, production integration is not safe to execute.
