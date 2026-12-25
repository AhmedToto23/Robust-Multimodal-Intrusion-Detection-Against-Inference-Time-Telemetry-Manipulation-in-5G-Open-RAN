# Documentation index

> Start with the [root README](../README.md), [methodology](methodology.md), [data](DATA.md) and [experiment status](EXPERIMENT_STATUS.md). The index below covers the separate Mamba study and historical audits; `mamba/` archives it mentions are not in Git ([known gaps](KNOWN_GAPS.md)).

Architecture and research-methodology documentation. This directory provides browsable copies of the authoritative RC2 reports and separates them from historical/pre-RC1 snapshots. All copies are byte-identical to their sources; originals remain unchanged in `mamba/` and in the archives described in `../manifests/README.md`.

**Path convention:** paths in this index are relative to the repository root unless prefixed with `./` or `../`; from this `docs/` directory, use `../mamba/...`, `../manifests/README.md`, etc. For the unavailable original erratum and the separate recovered transcription, see `../reports/README.md` and `../manifests/README.md`.

## Mamba research — authoritative RC2 reports (copies from `mamba_research_release_candidate_2.zip`)

| File | Topic |
|---|---|
| `mamba/RC2_README.md` | RC2 package overview and operating rules (`MAMBA_REPO_ROOT`, read-only frozen repository, no test access without approval) |
| `mamba/architecture_design.md` | Reference Mamba block, single-stream and dual-stream models, parameter matching, scope of the adaptive gate |
| `mamba/experimental_protocol.md` | Pre-specified CV protocol, evidence categories `[E]/[N]/[H]/[L]`, statistics, frozen-test protection |
| `mamba/regularization_protocol.md` | Experiment 8 design, grid C0–C4, pre-registered 2-SE selection rule and approval record |
| `mamba/regularization_study_note.md` | Interpretation and limitations of the regularisation study |
| `mamba/research_findings.md` | Research findings summary |
| `mamba/dataset_temporal_audit.md` | Dataset temporal audit |
| `mamba/sequence_construction.md` | Sequence construction rules |
| `mamba/robustness_preregistration.md` | Active pre-registered robustness table (10 / 8 / 8 models; 900 cells; 41,400 passes) |
| `mamba/related_work.md` | Related work notes |
| `mamba/release_audit_report.md` | RC2 consistency reconciliation and release audit |
| `mamba/superseded/README.md`, `mamba/superseded/robustness_preregistration_v1.md` | Superseded v1 pre-registration (9 / 4 / 4 models, 31,500 passes), kept for traceability only |

RC2-era status wording in `docs/mamba/RC2_README.md`, `docs/mamba/research_findings.md`, `docs/mamba/regularization_protocol.md` and `docs/mamba/regularization_study_note.md` is a byte-identical historical release-time snapshot, superseded by the closed Experiment 8 decision and `../reports/experiment_8/experiment_8_paper_draft.md` (with the recovered erratum transcription described in `../reports/README.md`).

## Historical / working snapshots preserved in `mamba/`

The loose `mamba/*.md` files are pre-RC1 working snapshots of the same report lineage and are **not** byte-identical to the RC2 versions for `corrective_stage_report.md`, `implementation_summary.md`, `regularization_protocol.md`, `robustness_preregistration.md` and `validation_stage_report.md`. They are preserved in place for historical traceability; use the `docs/mamba/` copies for the authoritative RC2 wording. `mamba/compute_estimate_exp1.md`, `mamba/early_stopping_analysis.md`, `mamba/param_matching_report.md` and `mamba/files/regularization_study_note.md`, `mamba/files/release_audit_report.md` are byte-identical to RC2.

## Audits of the "When One Sensor Lies" workstream

Moved unchanged from the repository root into `audits/`:

- `audits/AUDIT_REPORT.md` — static audit of the original attack notebook.
- `audits/FINAL_NOTEBOOK_REVIEW.md` — static review of the `final` notebook.
- `audits/RELEASE_NOTEBOOK_REVIEW.md` — static review of the `release` notebook.

These are audit trails, not experimental results. See `../reports/sensor_lies/` for the comparison, preparation and readiness reports.

## Superseded artifacts note

`superseded/SUPERSEDED_ARTIFACTS_README.md` was moved from `mamba/files/mnt_user-data_outputs_mamba_research_reports_superseded_README.md` (an environment-specific filename) and is byte-identical to `mamba/files/README.md`. It documents why the v1 pre-registration files are superseded.

## Other dataset and experiment documentation

- `../Network Dataset/network_data_report.md`
- `../Radio Dataset/radio_quality_report_v2.md`
- `../Multimodal Datasets/alignment_report.md`, `../Multimodal Datasets/alignment_report_v2.md`
- `../Results/baseline_report.md`, `../Results/deep_learning_comparison/deep_learning_comparison_report.md`, `../Results/inference_time_attacks_release/attack_report.md`
- `../Results/attack_audit/*.md`, `../Results/bounded_attack_experiments/*.md` (protocol, design and phase review reports for the bounded-attack infrastructure)
