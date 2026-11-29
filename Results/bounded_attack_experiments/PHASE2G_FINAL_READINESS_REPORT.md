# Phase 2G — Final Reproducibility and Experiment Readiness Report

## 1. Overall Readiness Status

**Overall readiness status for final test evaluation: UNVERIFIED**

**Phase 2G audit status: VERIFIED WITH LIMITATIONS**

**Final recommendation: NO-GO until independent review and explicit authorization.**

This phase was audit-only. No locked test data were accessed or evaluated, no attack was executed, no inference was run, no checkpoint was loaded, no robustness grid was run, no model was retrained, no frozen design element was changed, no original publication result was modified, no Member 5 work was modified, and no commit or push was performed.

Static checks and 46 safe unit tests passed, but those checks do not prove runtime inference correctness, test-partition readiness, attack efficacy, full-grid feasibility, or statistical readiness.

## 2. Historical Source Recovery

**Status: UNVERIFIED**

Historical evidence inspected:

- `Results/bounded_attack_experiments/PHASE2D_SOURCE_MANIFEST.csv`
- `Results/bounded_attack_experiments/logs/phase2d_tests.log`
- `Results/bounded_attack_experiments/phase2e_smoke_test/phase2d_source_manifest_copy.csv`
- `Results/bounded_attack_experiments/phase2e_smoke_test/phase2d_source_snapshot_verification.json`
- `Results/bounded_attack_experiments/phase2e_smoke_test/phase2e_source_manifest.csv`
- `Results/bounded_attack_experiments/phase2f/phase2f_source_manifest.csv`
- Phase 2D, Phase 2E, and Phase 2F reports.

The original Phase 2D version of `tests/test_phase2d_remediation.py` was recorded with SHA-256:

`f25d78e23b1a542877578a9763d562177c677daa6f50e48c20ef8d649d8e82ad`

Recovery attempts:

- `git log --all --oneline -- "Results/bounded_attack_experiments/tests/test_phase2d_remediation.py"`: no commits.
- `git reflog --all --oneline`: no source contents; only branch/commit/checkout history.
- `git stash list`: empty.
- Filesystem glob for `test_phase2d_remediation.py`: only the current validation-safe file.
- Repository-wide search for the recorded SHA-256: only manifest/report references, no original source copy.

Conclusion:

- The exact original Phase 2D test source is **not recoverable** from the recorded Git commit or another preserved artifact.
- No reconstruction or fabrication was attempted.
- Historical manifests and logs were not rewritten.
- The Phase 2F validation-safe version was preserved separately as:
  - `Results/bounded_attack_experiments/phase2g/historical_archive/test_phase2d_remediation_phase2f_validation_safe.py`
  - SHA-256: `4bcc0884bfaf6ecff2cdaeae95db9ac00ebc5e204f95f2af71e96977e271b3c5`
- Recovery evidence:
  - `Results/bounded_attack_experiments/phase2g/historical_source_recovery.json`
  - SHA-256: `4a658007149c4ca26d3093f30371b5afc3d0b12323062df76c44d70715919ef3`

## 3. Checkpoint Evaluator Code-Path Coverage

**Status: VERIFIED WITH LIMITATIONS**

**Experimental coverage for all architectures/seeds: UNVERIFIED**

Static code inspection covered:

- `Results/bounded_attack_experiments/real_checkpoint_evaluator.py`
- `Results/bounded_attack_experiments/evaluator_interface.py`
- `Results/bounded_attack_experiments/evaluation_harness.py`
- `Models/deep_learning/comparison/dl_comparison_models.py`
- `Results/deep_learning_comparison/configuration_used.json`
- `Results/deep_learning_comparison/feature_names_and_preprocessing.json`
- Phase 2E and Phase 2F runners and reports.

Supported by code path:

- Required architectures: `mlp`, `cnn`, `lstm`, `gru`.
- Also present: `resmlp`, `ft_transformer`.
- Model seeds: `101`, `202`, `303`, `404`, `505`.
- Modalities: `network`, `radio`, `multimodal`.
- Checkpoint grid: 18 checkpoint files, 90 seeded runs.

Input contracts:

- Network: 29 features in frozen Network order.
- Radio: 32 features in frozen Radio order.
- Multimodal: 61 features, exactly Network order followed by Radio order.
- Evaluator input is standardized model-space `float32`, not raw telemetry.
- Feature width and finiteness are checked; feature names are not passed into the network model.

Checkpoint descriptor compatibility:

- Static inventory checks config/preprocessing/model source existence, exact checkpoint filenames, architecture and seed sets, finite threshold, modality keys, multimodal ordering, and textual model-source markers.
- Live validation after checkpoint load checks format version, modality, architecture, requested seed, seed set, top-level feature names, feature count, preprocessing mapping, preprocessing feature names, and finite threshold.
- Static and live validation do not pin expected checkpoint SHA-256 values.
- `model_config`, preprocessing statistics, `primary_seed`, `positive_class`, class weight, split hashes, and library versions are largely trusted.

Output and threshold handling:

- All architecture classes emit a single logit per row.
- The evaluator converts logits with sigmoid and returns `(n_rows, 2)` probabilities.
- Class order is recorded as `["class_0", "class_1_attack"]`.
- Finite logits and finite probabilities are checked.
- The evaluator records threshold `0.5` and positive class but does not apply the threshold itself; prior runners applied `attack_probability >= checkpoint["threshold"]`.
- `positive_class == 1` is not explicitly validated.

Error handling:

- Static verification failure raises before evaluator construction.
- Missing descriptor, unsupported seed, missing checkpoint file, incompatible checkpoint metadata, bad feature mapping, non-finite features, non-finite logits, and invalid evaluator output raise errors.
- Run/state-dict failures are not wrapped.
- There is no fallback to another checkpoint, seed, or architecture.

Code inspection vs verified evidence:

- Phase 2E experimentally covered Network/`mlp`/seed `101` with one validation-only attacked smoke case.
- Phase 2F experimentally covered Network, Radio, and multimodal clean equivalence for `mlp`/seed `101` only.
- No bounded-attack evaluator evidence covers `cnn`, `lstm`, or `gru`.
- No bounded-attack evaluator evidence covers seeds `202`, `303`, `404`, or `505`.
- No bounded-attack evaluator evidence covers attacked Radio or attacked multimodal cases.
- No checkpoint was loaded and no prediction was run in Phase 2G.

## 4. Frozen-Design Integrity

**Status: VERIFIED WITH LIMITATIONS**

Hash comparison result:

- All files in `PHASE2D_SOURCE_MANIFEST.csv` matched except the historically changed test source.
- All files in `phase2e_smoke_test/phase2e_source_manifest.csv` matched except the Phase 2E runner.
- All rows in `phase2f/phase2f_source_manifest.csv` matched current files.
- Historical manifests, logs, and reports were unchanged.

Mismatches reported, not repaired:

| File | Historical expected | Current | Classification |
|---|---|---|---|
| `Results/bounded_attack_experiments/tests/test_phase2d_remediation.py` | `f25d78e23b1a542877578a9763d562177c677daa6f50e48c20ef8d649d8e82ad` | `4bcc0884bfaf6ecff2cdaeae95db9ac00ebc5e204f95f2af71e96977e271b3c5` | Documented Phase 2F validation-only test-scope change; original source unrecovered |
| `Results/bounded_attack_experiments/phase2e_smoke_test/run_phase2e_smoke_test.py` | `d5965a9350d7dd6301916c3efe91f881cb1353a85d5aea4a3053976a6c3b7fa2` | `41f2e042bc9de2f24de376a14308507e57801992019784867e961d14b43fb530` | Documented Phase 2F runner-only change to use explicit projection helper |

Frozen semantic checks found no semantic mismatch in:

- Attack configuration registry: exactly C01–C12, frozen counts, families, conditions, severities, and C12 joint-only semantics.
- Severity definitions: all C01–C12 severity labels and values match `DESIGN_SPECIFICATION.md`.
- Feature bounds: `feature_constraints.json` schema, training-only empirical ranges, flag-only ranges, and saturation exclusions.
- Master seed: `20260`.
- RNG derivation: frozen design version, domain, family, config, severity, realization, modality, target block, and stream namespace; model seed and architecture explicitly excluded.
- Perturbation semantics: additive, multiplicative, missingness, protocol shares, TCP flags, and Radio recomputation.
- Split manifest: hash `e9090530e0ee8b753402d58d9829e662edafed307535d03f2deed7be25454c9e`.
- Dataset preprocessing: training-only median imputation, ddof=0 standardization, `float32` cast, and frozen preprocessing JSON.
- Feature ordering: Network 29, Radio 32, multimodal `29 + 32`.
- C12 alignment: one-to-one join on normalized scenario and `timestamp_s`, with no drop/reorder evidence in Phase 2F.
- Evaluation IDs and pairing definitions: stable construction from frozen dimensions and row-wise paired IDs.

## 5. Dependency Completeness

**Status: UNVERIFIED**

Dependency map for the eventual robustness experiment:

| Component | Path / source | Notes |
|---|---|---|
| Frozen design | `Results/bounded_attack_experiments/DESIGN_SPECIFICATION.md` | Parsed by `phase2b_config.py`; strict heading/bullet coupling. |
| Config/bounds | `phase2b_config.py`, `feature_constraints.json` | C01–C12 registry, severities, bounds, master seed, RNG dimensions. |
| Input datasets | `Network Dataset/network_clean.csv`, `Radio Dataset/radio_clean.csv`, `Radio Dataset/radio_window_features_v2.csv`, `Multimodal Datasets/multimodal_dataset_v2.csv` | Exact schemas required. |
| Split manifest | `Results/split_manifest.csv` | Frozen hash verified; strict partition validation. |
| Preprocessing artifacts | `Results/deep_learning_comparison/feature_names_and_preprocessing.json`, `preprocessing.py` | Frozen order, median, mean, scale; `float32` model-space output. |
| Model source | `Models/deep_learning/comparison/dl_comparison_models.py` | Statically inspected and dynamically loaded by real evaluator. |
| Checkpoints | `Models/deep_learning/comparison/*.pt` | 18 expected files, 5 seeded runs each; no Phase 2G loads. |
| Attack adapter | `production_attack_adapter.py` | Default partition is `test`; prior controlled runs used `validation`. |
| Attack executors | `attack_executors.py` | C01–C12 execution and model-space validation. |
| RNG | `attack_rng.py` | Stable seed derivation; no model seed/architecture inputs. |
| Perturbation primitives | `perturbations.py` | Additive, multiplicative, missingness, shares, flags, Radio recomputation. |
| Evaluator | `evaluator_interface.py`, `real_checkpoint_evaluator.py` | Static inventory plus live checkpoint path. |
| Network projection | `network_projection.py` | Required for Network-only projection from full builder input. |
| Harness | `evaluation_harness.py` | Case expansion, ID generation, provenance collection; no top-level full-grid loop. |
| Metrics | `output_pipeline.py`, `evaluation_harness.py` | Schemas present; concrete metrics aggregation absent. |
| Output pipeline | `output_pipeline.py`, `pilot_results/` | Atomic writes, ledgers, provenance; no probability output enabled. |
| Provenance/logging | `execution_manifest.json`, `attack_metadata.csv`, `attack_provenance.json`, progress/failure ledgers | Implemented; repeated full-file rewrites may be costly at scale. |
| Python packages | Python `3.14.7`, numpy `2.5.5`, pandas `3.1.1`, torch `2.15.0+cpu`, scikit-learn `1.9.1`, scipy `1.18.1` | No requirements/lockfile found. |

Missing files were not found in the dependency set, but readiness is blocked by:

- No top-level full-grid runner driving clean baselines, attacked predictions, metrics, and output recording.
- No concrete metrics aggregator implementation.
- Conflicting counts: design test expectation `32,850` versus valid expansion `10,950`.
- Partition decision remains explicit and unresolved; builder default is `test`.
- `PROBABILITY_OUTPUT_ENABLED=False`; no clean/attacked probability output pipeline.
- Output resume is not fully transactional; crash timing can duplicate rows.
- Checkpoint hash pinning absent; metadata beyond checked fields trusted.
- Strict markdown/schema parsing can fail on formatting drift.
- Bounded directory is untracked in Git; hash manifests exist but Git provenance is incomplete.

## 6. Statistical Analysis Readiness

**Status: UNVERIFIED**

Schema fields exist for:

- Accuracy.
- Precision.
- Recall.
- F1.
- Macro-F1.
- ROC-AUC.
- PR-AUC.
- Model seed.
- Scenario.

However:

- `output_pipeline.py` validates and writes caller-supplied rows; it does not calculate metrics.
- `MetricAggregationInterface.aggregate()` remains abstract with no concrete implementation.
- `record_success()` is exercised in tests but no production caller was found.
- Phase 2E smoke code computes attack recall, benign false-positive rate, confusion matrix, and clean-to-attacked difference for one standalone case only.
- No production implementation was found for paired statistical comparisons.
- No confidence interval generation was found.
- No multiple-comparison correction was found.
- No schema fields were found for attack recall, benign false-positive rate, degradation, confidence intervals, p-values, or correction method.

Limitations that must be preserved:

- Only one benign test scenario.
- Seven test scenarios in total.
- 802 test windows.
- Five model seeds.
- Scenario/session clustering.
- Capture date/session confounding with class.
- Synthetic standardized-space perturbations.
- No established physical 5G/O-RAN attack validity.
- No proven multimodal superiority.

No new statistical methods or thresholds were introduced.

## 7. Static Test Results

**Status: VERIFIED WITH LIMITATIONS**

Reproducibility record:

- `Results/bounded_attack_experiments/phase2g/phase2g_reproducibility.json`

Environment:

- Command: `python -c "import importlib.metadata as m, platform, sys; print('python='+platform.python_version()); [print(p+'='+m.version(p)) for p in ['numpy','pandas','torch','scikit-learn','scipy']]"`
- Exit code: `0`
- Python `3.14.7`
- numpy `2.5.5`
- pandas `3.1.1`
- torch `2.15.0+cpu`
- scikit-learn `1.9.1`
- scipy `1.18.1`
- Raw log: `phase2g/phase2g_environment.log`
- SHA-256: `ef6d82cafe60187f3b29b09d33f1b2db4e68ae0397738c6ee385bbffe2fb30ccc`

Static compile check:

- Workdir: `Results/bounded_attack_experiments`
- Command: `python -m compileall -q .`
- Exit code: `0`
- Raw log: `phase2g/phase2g_compileall.log`
- SHA-256: `47d3011157e9173e60ae3cc91c1970a46f4585a4480587d27424ebb91c0ebacb`

Safe unit tests:

- Workdir: `Results/bounded_attack_experiments/tests`
- Command: `python -m unittest -v test_attack_rng test_feature_constraints test_phase2b_config test_evaluator_interface test_perturbations test_output_pipeline.PilotOutputPipelineTests.test_initialize_creates_only_declared_outputs test_output_pipeline.PilotOutputPipelineTests.test_success_rows_provenance_and_resume_are_recorded test_output_pipeline.PilotOutputPipelineTests.test_failure_is_ledgered_and_not_treated_as_complete test_output_pipeline.PilotOutputPipelineTests.test_output_directory_cannot_escape_pilot_results`
- Tests run: `46`
- Result: `OK`
- Exit code: `0`
- Raw log: `phase2g/phase2g_static_tests.log`
- SHA-256: `c378d3b52d52b95dc1ad6d552a64c3e98d5a2318c696ec02462c7d87b0466cdf`

Excluded because they load production/validation inputs, load checkpoints/predictions, or execute attacks:

- `test_phase2d_remediation.py`
- `test_production_data_validation.py`
- `test_phase2b_executors.py`
- `test_phase2b3_remediation.py`
- `test_phase2f_evaluator_coverage.py`
- `test_evaluation_harness.py` tests calling `generate_attack`
- `test_output_pipeline.PilotOutputPipelineTests.test_c12_complete_stream_and_bound_provenance_round_trips_through_csv`

Static checks and safe unit tests do not prove runtime inference correctness.

## 8. Unresolved Limitations

- Original Phase 2D test source is unrecoverable; historical source recovery is `UNVERIFIED`.
- Two documented source hash mismatches remain and were not repaired.
- Only MLP seed `101` has bounded validation clean evaluator evidence.
- CNN, LSTM, and GRU evaluator paths are code-inspected but not bounded-experiment verified.
- Seeds `202`, `303`, `404`, and `505` are code-supported but not bounded-experiment verified.
- Attacked Radio and attacked multimodal cases remain unverified.
- Checkpoint hashes are recorded but not pinned as expected values in evaluator code.
- `model_config`, preprocessing statistics, threshold equality, and `positive_class` are not fully validated live.
- No top-level full-grid runner exists.
- No concrete metrics aggregator exists.
- Count conflict between `32,850` and `10,950` remains unresolved.
- Partition choice for final evaluation remains unresolved; builder default is `test`.
- Output resume/provenance pipeline has scalability and transactional risks.
- Probability output is disabled.
- No requirements or lockfile pins package versions.
- Bounded experiment directory is untracked in Git.
- Statistical paired comparisons, confidence intervals, and multiple-comparison correction are absent.
- No physical O-RAN validity or multimodal superiority is established.

## 9. Exact Conditions Required Before Final Test Evaluation

1. Explicit written authorization from independent review, including authorized partition and scope.
2. Decision on whether the unrecoverable original Phase 2D test source is accepted as `UNVERIFIED`; if not, supply an authoritative preserved artifact. Do not reconstruct it.
3. Explicit resolution of the canonical execution count: `10,950` valid cases versus `32,850` frozen test expectation.
4. An authorized full-grid runner that covers clean baselines, attacked cases, evaluator calls, metrics, provenance, and output recording.
5. A concrete metrics aggregator implementing only the already frozen reporting requirements, including attack recall, benign false-positive rate, degradation, per-scenario and per-seed summaries, paired comparisons, confidence intervals, and multiple-comparison handling if those are part of the approved frozen analysis.
6. Runtime evaluator verification, if required by the final claims, for CNN/LSTM/GRU and all five model seeds under the authorized scope.
7. Checkpoint integrity strengthening: expected SHA-256 pinning or equivalent authoritative validation, plus checks for `model_config`, preprocessing statistics, threshold equality, and `positive_class`.
8. Resolution of output pipeline risks: transactional resume behavior, probability-output decision, and scale/volume handling.
9. Explicit preservation of all stated limitations in any final report or publication-facing claim.
10. Confirmation that no frozen configuration, severity, bound, seed, RNG derivation, perturbation semantic, split manifest, preprocessing artifact, feature order, C12 alignment rule, evaluation ID, or pairing definition was changed.

## 10. Final GO / NO-GO Recommendation

**NO-GO.**

Phase 2G completed the requested audit and preserved static/safe-test evidence, but the final robustness experiment is not ready or authorized. Stop and wait for independent review and explicit authorization.

**STOP after this report.**
