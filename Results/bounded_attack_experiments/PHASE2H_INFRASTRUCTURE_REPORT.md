# Phase 2H Experiment Infrastructure Completion Report

**Status:** `VERIFIED WITH LIMITATIONS`  
**Final experiment readiness:** `UNVERIFIED`  
**Recommendation:** `NO-GO for any pilot, full-grid execution, test-partition evaluation, or robustness claim`

Phase 2H completed the requested infrastructure-only work inside `Results/bounded_attack_experiments/`. No locked test partition or test data was accessed; no attack, inference, checkpoint tensor load, retraining, pilot, full-grid run, checkpoint modification, frozen config/seed/RNG change, publication-result change, Member 5 change, commit, or push was performed.

## 1. Canonical Execution Count Resolution

**Status:** `VERIFIED WITH LIMITATIONS`

Artifact: `phase2h/canonical_execution_count_audit.json`  
SHA-256: `F75066AD6097CB9078492602559CE3C15701AC116CFB9A080C31FBA91071D8B2`

Decision:

- Canonical valid runner count: `10,950`.
- Frozen Cartesian expectation preserved unchanged: `32,850`.
- Difference: `21,900`.
- Classification: `invalid_cartesian_combinations`.
- Multiple evaluation records: `false`.
- Runner basis: `EvaluationHarness.expand_cases()` condition-consistent cases.
- Frozen registry action: preserved; no silent replacement and no semantic modification.

The valid grid is:

`conditions * architectures(6) * model_seeds(5) * owned severities * realizations(5)`

The frozen Cartesian grid is:

`conditions * architectures(6) * modalities(3) * model_seeds(5) * owned severities * realizations(5)`

Each condition already names `model_modality:target_block`; the frozen Cartesian expansion multiplies by all three modalities and creates two invalid combinations per condition. All future reports must state both counts and must not claim that the frozen registry was changed to match the valid runner count.

## 2. Metrics Aggregation

**Status:** `VERIFIED WITH LIMITATIONS`

Added:

- `metrics_aggregation.py`
- `tests/test_metrics_aggregation.py`

Implemented capabilities:

- paired-sample validation with stable unique IDs, identical ordering, identical labels, binary labels, finite probabilities, and finite thresholds;
- accuracy, precision, recall, macro-F1, attack recall, benign false-positive rate, and clean-to-attacked degradation;
- explicit denominators and explicit `None` handling when a class is absent;
- per-scenario/session aggregation with an independence limitation recorded;
- per-model-seed aggregation to preserve seed variability instead of hiding it;
- paired sample-level comparison output;
- cluster bootstrap confidence intervals that resample independent groups and return `UNVERIFIED` with fewer than two groups;
- multiple-comparison correction only when the method is explicitly approved; `holm` and `bonferroni` are available but not activated by default.

No hypothesis, threshold, success criterion, or statistical significance rule was invented.

## 3. Reliable Output Pipeline

**Status:** `VERIFIED WITH LIMITATIONS`

Added:

- `reliable_output.py`
- `tests/test_reliable_output.py`

Implemented capabilities:

- explicit output directory; no default pilot/publication output path;
- expected-ID seed file, in-flight records, success ledger, failure ledger, row artifacts, prediction artifacts, and index;
- atomic writes with fsync and `os.replace`;
- duplicate detection and explicit idempotent retry;
- provenance completeness validation before commit;
- success ledger treated as authoritative after an interrupted commit;
- reconcile support for interrupted and completed cases;
- consistency report for missing and unexpected IDs;
- prediction artifact SHA-256 verification and tamper detection.

Synthetic tests verified commit, duplicate rejection, idempotent retry, consistency reporting, reconcile-after-crash, incomplete-provenance rejection, unbegun-commit rejection, and prediction hash mismatch detection.

## 4. Deterministic Full-Grid Runner Design

**Status:** `VERIFIED WITH LIMITATIONS`

Added:

- `experiment_runner.py`
- `tests/test_experiment_runner.py`
- `phase2h/dry_structural_manifest.json`

Artifact SHA-256: `A947F416F96B59D24ABE0ABFA2BD535F23BBF8B98DCFE0CEC5DFF4BC98F65C96`

Design properties:

- partition is an explicit required constructor argument; no default partition exists;
- explicit `RunnerAuthorization` is required with approval ID, authorizer, partition, scope, both acknowledged counts, acknowledged limitations, and frozen design hash;
- authorization mismatch, unsupported partition, wrong counts, missing approval metadata, wrong scope, and design hash mismatch are rejected;
- case manifests expand each evaluation ID into explicit `clean` and `attacked` phases;
- duplicate evaluation IDs are rejected;
- the dry structural manifest is synthetic, unbound to a partition, and marked `DRY_STRUCTURAL_ONLY`;
- `run()` verifies the gate and then raises `RunnerExecutionDisabled` in Phase 2H.

The runner is design-only. It is not production-wired and cannot execute attacks, inference, or evaluation cases in this phase.

## 5. Checkpoint Integrity

**Status:** `VERIFIED`

Added:

- `checkpoint_integrity.py`
- `tests/test_checkpoint_integrity.py`
- `phase2h/checkpoint_integrity_report.json`

Artifact SHA-256: `E513D13D0BCE9C6BA95F39D2EF1A4D5E21C30A838757AADAFB37962CADA46810`

Validation result:

- static checkpoint inventory: `STATICALLY_VERIFIED`;
- expected file count: `18`;
- file hash validation: `VERIFIED`;
- hash mismatches: none;
- checkpoint loading: not performed;
- tensor loading: not performed;
- inference: not performed.

The validator checks expected inventory names, missing and unexpected names, duplicate names, expected hash format, actual SHA-256 values, and static verification status. Synthetic tests cover verified hashes, tampering, missing/unexpected inventory names, invalid expected hashes, and unverified static inventory.

## 6. Architecture and Seed Coverage Audit

**Status:** `VERIFIED WITH LIMITATIONS`

Artifact: `phase2h/architecture_coverage_audit.json`  
SHA-256: `39F50482D15D9237FE159BC67AFA9159E2CA59AE0AAA36BC6310370A37E07699`

Complete static coverage:

- required architectures: `mlp`, `cnn`, `lstm`, `gru`;
- additional architectures present: `resmlp`, `ft_transformer`;
- model seeds: `101`, `202`, `303`, `404`, `505`;
- modalities: `network`, `radio`, `multimodal`;
- checkpoint grid: 18 files and 90 seeded runs, with file hashes verified.

Experimental coverage remains limited:

- Phase 2E: validation-only attacked Network `mlp` seed `101` smoke case.
- Phase 2F: validation-only clean Network, Radio, and multimodal equivalence for `mlp` seed `101`.
- No bounded-attack evaluator evidence for `cnn`, `lstm`, or `gru`.
- No bounded-attack evaluator evidence for seeds `202`, `303`, `404`, or `505`.
- No bounded-attack evaluator evidence for attacked Radio or attacked multimodal cases.

Remaining evaluator limitations: the evaluator records but does not apply the threshold; `positive_class == 1` is not explicitly validated; trusted metadata remains; run/state-dict failures are not wrapped; no fallback exists to another checkpoint, seed, or architecture.

## 7. Verification Evidence

**Status:** `VERIFIED WITH LIMITATIONS`

Environment log: `phase2h/phase2h_environment.log`  
SHA-256: `90A3B98C4CDBAAF83541CF982B964286B016C5615DBCBFB5BF39D33133F2382D`

Environment:

- Python `3.14.7`
- executable `C:\Python314\python.exe`
- platform `Windows-11-10.0.26200-SP0`
- frozen design hash `56c6eeab9b6dc360ea71fe5d7337ff56c69e5b0f41339e93a24de83bbd4be7bc`
- frozen feature registry hash `45964cd8f7de3c407cf390528fc12a9a4ba5243e25f027e856d59e7c18781a25`

Compile check:

- command: `python -m compileall -q .`
- exit code: `0`
- log: `phase2h/phase2h_compileall.log`
- SHA-256: `E3B0C44298FC1C149AFBF4C8996FB92427AE41E4649B934CA495991B7852B855`

Synthetic/safe test command:

```text
python -m unittest -v test_attack_rng test_feature_constraints test_phase2b_config test_evaluator_interface test_perturbations test_output_pipeline.PilotOutputPipelineTests.test_initialize_creates_only_declared_outputs test_output_pipeline.PilotOutputPipelineTests.test_success_rows_provenance_and_resume_are_recorded test_output_pipeline.PilotOutputPipelineTests.test_failure_is_ledgered_and_not_treated_as_complete test_output_pipeline.PilotOutputPipelineTests.test_output_directory_cannot_escape_pilot_results test_metrics_aggregation test_reliable_output test_experiment_runner test_checkpoint_integrity
```

Test result:

- exit code: `0`
- tests: `71`
- duration: `0.348s`
- result: `OK`
- log: `phase2h/phase2h_tests.log`
- SHA-256: `A01B3CEA3E7449474196923B5463065A495445B0F0CB037B2AF18D18DA986A5C`

Source manifest:

- path: `phase2h/phase2h_source_manifest.csv`
- rows: `33`
- SHA-256: `5A9F98D229DCE61F01B7B4006821A10842D5BCCD5CD3E8E5FDCC862D5C492221`

`git status --short` showed only untracked top-level work trees, including `Results/bounded_attack_experiments/`; no commit or push was performed.

## 8. Limitations Preserved

**Status:** `VERIFIED WITH LIMITATIONS`

No Phase 2H result authorizes final evaluation. The following remain unresolved:

- no locked test partition or production evaluation was authorized or accessed;
- no pilot, full robustness grid, attack execution, inference, or probability generation was performed;
- the metrics aggregator is implemented and tested synthetically but has no production data path;
- the runner is design-only and explicitly refuses execution;
- reliable output is implemented and tested synthetically but has no production integration;
- runtime evidence does not cover all required architectures, seeds, modalities, or attacked Radio/multimodal cases;
- evaluator threshold application and `positive_class` validation remain future production-adapter responsibilities;
- full-grid feasibility, attack efficacy, statistical readiness, and test-partition readiness remain `UNVERIFIED`;
- original publication results and Member 5 work were not touched;
- historical Phase 2G source hash mismatches and unrecovered Phase 2D source remain documented and unchanged.

## 9. GO / NO-GO and Stop Condition

**Status:** `NO-GO`

Phase 2H infrastructure is complete enough for review, but final experimental readiness remains `UNVERIFIED`. A later authorized phase must explicitly address test-partition permission, production data wiring, evaluator threshold/positive-class hardening, runtime verification across architectures and seeds, output/resume integration, and approval of statistical methods before any evaluation can be considered.

This report is the Phase 2H stop point. No further execution was performed.
