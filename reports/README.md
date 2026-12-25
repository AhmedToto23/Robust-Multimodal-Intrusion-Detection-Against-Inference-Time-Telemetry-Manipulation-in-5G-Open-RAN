# Reports index

> **Note for this repository:** archives and folders under `mamba/` that are described below as present locally are on the original machine only. They are not in Git; see [known gaps](../docs/KNOWN_GAPS.md).

Experiment records, decisions, and manuscript drafts. All copied/moved historical reports, closure records, proposals and review briefs here are byte-identical to their originals; the authoritative archives and historical manifests remain unchanged (see `../manifests/README.md`). The only non-historical addition in this directory is the recovered erratum transcription noted below.

## Experiment 8 — COMPLETED and CLOSED (development data only)

| File | Original source | Role |
|---|---|---|
| `experiment_8/experiment_8_results.md` | RC2 / `mamba/result.zip` | Generated primary results report (400 fits; C0 retained 8/8; secondary C1 pooled comparison) |
| `experiment_8/selection.json` | RC2 `analysis/` | Pre-registered selection decisions, gains and bootstrap SEs |
| `experiment_8/config_summary.csv` | RC2 `analysis/` | Per-seed / per-configuration balanced scenario error E |
| `experiment_8/scenario_errors.csv` | RC2 `analysis/` | Scenario-level errors |
| `experiment_8/per_fit_results.csv` | RC2 `analysis/` | All 400 fits: macro-F1, accuracy, attack recall, FPR, epochs, losses, time, memory |
| `experiment_8/attempts.log` | RC2 run directory | 400 START / 400 END ok; 0 interrupted or failed attempts |
| `experiment_8/verification.json` | RC2 run directory | `all_pass: true`; 0 frozen-test scenarios in results |
| `experiment_8/experiment_8_analyst_notes.md` | RC2 / `mamba/result.zip` | Post-hoc descriptive reading (does not alter the pre-registered rule) |
| `experiment_8/experiment_8_executor_changes.md` | RC2 / `mamba/result.zip` | Scheduling-only executor changes during the run |
| `experiment_8/experiment_8_closure_record.md` | `mamba/report.zip` | Closure decision of record, limitations and preservation check |
| `experiment_8/experiment_8_paper_draft.md` | `mamba/result3.zip` | Draft paper text (results, limitations, provenance table); **not an approved manuscript**; wording follows the recovered erratum transcription noted below |

Archive paths in the "Original source" column are historical provenance records from the manifests; the corresponding `mamba/result.zip`, `mamba/report.zip`, `mamba/result2.zip` and `mamba/result3.zip` files are not present locally, while the RC2 inner archive is preserved at `../mamba/mamba_research_release_candidate_2.zip` (see `../manifests/README.md` for the verified 937/938/939/13 structure).

**Decision of record:** C0 (dropout 0.1, weight decay 1e-4, lr 1e-3) for all eight single-stream architectures under the pre-registered per-architecture 2-SE rule. C1 (dropout 0.3) is only the pre-defined secondary, architecture-averaged comparison. No frozen-test scenario was evaluated.

**Erratum provenance:** `../manifests/POST_RC2_ADDITIONS_4_SHA256SUMS.txt` records SHA-256 `ec4de1d61253cc5d00ccf687d54e09f4f4235808326eb996fe1aad118182b88c` for the historical original `mamba_research/reports/erratum_post_rc2_documents.md`, referenced by the paper draft. That original remains **unavailable** in all local directories, archives (including nested archives), backups and repository history. `experiment_8/erratum_post_rc2_documents.md` (5,654 bytes; SHA-256 `547d74eab5993ddd0c2a339258bfc710d1f6262a48a39a9c01acaa8c657ac2f5`) is a separate **recovered transcription** supplied by the author: it is **not byte-identical to, and has not been hash-verified against, the historical original**, and must not be cited as the hash-verified original. Experiment 8 wording and RSS figures in `../README.md` follow this recovered transcription and the paper draft (minimum 775 MB, median 830 MB, maximum 946 MB; TemporalMamba 895–946 MB, superseding `783–946 MB` in the unedited analyst notes line 13 and proposal line 30); no historical document has been altered.

## Experiment 1 — PROPOSED, NOT APPROVED, NOT EXECUTED

| File | Original source | Role |
|---|---|---|
| `experiment_1/experiment_1_proposal.md` | `mamba/report.zip` | Proposed scope (1,200 development CV fits), estimated resources, limitations, implementation work required before any run |
| `experiment_1/experiment_1_review_brief.md` | `mamba/result2.zip` | Clarifications/errata to the proposal, measured vs extrapolated timings, unresolved configuration and implementation issues |

No approval file for Experiment 1 exists; `configs/approvals/` in RC2 contains only the closed Experiment 8 authorization. No Experiment 1 fit, final refit, frozen-test evaluation or robustness run has been executed.

## "When One Sensor Lies" workstream (moved unchanged from root)

- `sensor_lies/ATTACK_RESULTS_COMPARISON_REPORT.md` — equivalence decision selecting the `release` attack directory.
- `sensor_lies/GITHUB_PREPARATION_REPORT.md` — publication preparation record.
- `sensor_lies/FINAL_GITHUB_READINESS_REPORT.md` — final readiness record, external archive and `.gitignore` decisions.
