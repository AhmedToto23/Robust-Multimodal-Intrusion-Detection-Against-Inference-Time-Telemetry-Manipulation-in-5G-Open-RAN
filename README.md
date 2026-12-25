# Robust Multimodal Intrusion Detection — Research Repository

Research repository for two related lines of work on network/radio/multimodal intrusion detection in 5G Open RAN:

1. **"When One Sensor Lies"** — a single-capture, scenario-grouped study of classical baselines, deep-learning architectures, and inference-time telemetry manipulation in standardised feature space (publication-facing notebooks `04`, `05`, `06_release`).
2. **Temporal Mamba research** (`mamba_research`, release candidates RC1/RC2) — a pre-registered development-only regularisation study (**Experiment 8, closed**) and a documented, **not approved, not executed** follow-up (**Experiment 1**).

> **Scope of the evidence:** Results come from one captured dataset and synthetic, label-independent perturbations in standardised feature space. Network and radio telemetry are aligned at UTC-second resolution only; no packet-to-UE correspondence is claimed. All reported rankings are descriptive stress-test or development-CV outcomes, not robustness certificates or validated physical 5G/O-RAN attacks. The frozen test split remains untouched for the Mamba line; no Experiment 1 approval exists.

## Research objectives

- Compare classical, deep-learning, and temporal state-space (Mamba) models for intrusion detection on network, radio, and aligned multimodal telemetry.
- Quantify how inference-time manipulation of one or both sensor streams degrades clean-test performance, without claiming physical-attack validity.
- Establish parameter-matched, scenario-grouped evaluation discipline with frozen-split protection, shared early stopping, and pre-registered statistical rules.
- Select a regularisation configuration using development data only (Experiment 8) before any further development comparison (Experiment 1).

## Current project status

| Workstream | Status |
|---|---|
| "When One Sensor Lies" baselines, deep-learning comparison, inference-time manipulation | Documented; `06_inference_time_telemetry_attacks_release.ipynb` and `Results/inference_time_attacks_release/` are authoritative. Publication outputs sanitized of local paths; two 244.50 MiB prediction CSVs excluded from Git by exact-path rules. |
| Mamba release candidates RC1 and RC2 | Preserved unchanged as archives; RC1 (122 hashes) and RC2 (938 verified hashes, 939 inner-archive entries) manifests verify; see `manifests/README.md` for the 937/938/939/13 reconciliation. |
| **Experiment 8** (regularisation study, 400 development CV fits) | **COMPLETED and CLOSED.** Decision of record: C0 for all eight single-stream architectures; C1 is only a secondary pooled comparison. Verification `all_pass: true`; 0 frozen-test scenarios in results. |
| **Experiment 1** (proposed 1,200 development CV fits) | **PROPOSED ONLY — NOT APPROVED, NOT EXECUTED.** No approval file, no cells, no hardware benchmark, no final refits, no test or robustness evaluation. |
| External artifact URL/DOI for the large attack prediction table | Pending; none is claimed in this repository. Git LFS was not installed or configured. |
| `erratum_post_rc2_documents.md` | **Original unavailable.** Historical original `mamba_research/reports/erratum_post_rc2_documents.md` has recorded SHA-256 `ec4de1d61253cc5d00ccf687d54e09f4f4235808326eb996fe1aad118182b88c` in `manifests/POST_RC2_ADDITIONS_4_SHA256SUMS.txt` but is absent from all local directories, archives and repository history. A separate **recovered transcription** is at `reports/experiment_8/erratum_post_rc2_documents.md` (5,654 bytes; SHA-256 `547d74eab5993ddd0c2a339258bfc710d1f6262a48a39a9c01acaa8c657ac2f5`); it is not byte-identical to, and has not been hash-verified against, the historical original. See the provenance note below. |

## Model architectures

### Classical and deep-learning ("When One Sensor Lies")

- Classical baselines selected by validation macro-F1 before test evaluation (`04_baseline_models.ipynb`, `Results/baseline_report.md`, `Results/Models/*.pkl`).
- Six deep-learning architectures x 3 modalities with shared implementation `Models/deep_learning/comparison/dl_comparison_models.py` and 18 saved `<modality>_<architecture>.pt` checkpoints: CNN, LSTM, GRU, MLP, ResMLP, FT-Transformer (`05_deep_learning_comparison.ipynb`).

### Temporal Mamba research (`mamba_research`, RC2)

- **Reference Mamba block** (`mamba_research/models/mamba_block.py` in RC2; described in `docs/mamba/architecture_design.md`): selective state-space recurrence with input-dependent `Delta`, `B`, `C`, causal depthwise Conv1d, and an O(1) `step()` form; pure-PyTorch reference implementation, not yet compared with official kernels (requires CUDA).
- **TemporalMamba** (anchor, ~22–23k parameters): early fusion, `d_model=32`, `d_state=16`, `d_conv=4`, `expand=2`, dropout 0.1, two residual Mamba blocks, final-step state to MLP head.
- **Dual-stream variants** (reported separately, ~43–44k parameters, not in the Experiment 8 grid): `DualStreamMamba_late` (concatenated encoders) and `DualStreamMamba_adaptive` (softmax gate over network/radio representations). The gate reflects apparent informativeness of possibly manipulated inputs, **not sensor trustworthiness**; the models are not described as trust-aware.
- **Seven parameter-matched temporal baselines/controls** (~23k, ±20%, analytic matching in `mamba_research/models/param_matching.py` in RC2): TemporalGRU, TemporalLSTM, TemporalTCN (causal dilated, no normalisation), TemporalTransformer (causal mask, sinusoidal positions), plus CurrentWindowMLP, FlattenedMLP, and MovingAverageMLP controls. These are distinct from the frozen project's pseudo-sequence models.

## Existing experimental methodology

### Data and split

- Network-window analysis/cleaning (`Network Dataset/01a`, `01b`), radio analysis/cleaning/preprocessing (`Radio Dataset/02a`–`02c`), and UTC-second multimodal alignment (`Multimodal Datasets/03`, `03b`; v2 tables and manifests).
- Exact scenario-grouped train/validation/test assignment in `Results/split_manifest.csv`, reused by the "When One Sensor Lies" experiments; `22/6/7` scenarios and `2,702/635/802` windows for the deep-learning comparison.
- For the Mamba line, 28 development scenarios (frozen train + validation) are used for CV; 26 yield length-10 sequences (21 attack, 5 benign; PortScan2/3 are too short). The 7 frozen test scenarios are accessed only by explicit separate approval (`mamba_research/configs/approvals/final_test.approved` in RC2, which does not exist).

### "When One Sensor Lies" experiments

- Classical baselines: selected on validation macro-F1, then evaluated once on test.
- Deep-learning clean comparison: 6 architectures x 3 modalities x 5 seeds `[101, 202, 303, 404, 505]` = 90 runs; preprocessing statistics and class weight fitted on training rows only; threshold fixed at 0.5; architectures ranked on validation only.
- Inference-time manipulation: 22 label-independent attack configurations in standardised feature space; master attack seed `20260`; threshold fixed at 0.5; saved test predictions used only for exact reproduction screening, never for selection.

### Temporal Mamba experiments

- Scenario-grouped 5-fold CV; fold `k` evaluated, fold `k+1` used for early stopping, remaining three for training. Weighting `pos_weight = n_benign/n_attack` of the training fold; threshold fixed at 0.5; median imputation and standardisation fitted on training-fold windows only.
- One shared early-stopping policy for all models: `min_delta_abs=1e-4`, `min_delta_rel=0`, patience 12, no smoothing, `min_epochs=1`, `max_epochs=100`, restore last counted improvement.
- Evidence categories in the Mamba reports: `[E]` existing frozen-project evidence, `[N]` new results from this work, `[H]` hypothesis, `[L]` literature-supported claim.
- Statistics: unit = scenario; class-balanced scenario error `E = 0.5*mean(benign errors) + 0.5*mean(attack errors)`; paired stratified-cluster bootstrap with scenarios resampled within class; exact paired sign-flip tests; seed variance reported separately. Fold-level macro-F1 is not a decision metric (the Benign3 fold has 16 benign sequences at L=10).
- Robustness pre-registration (`docs/mamba/robustness_preregistration.md`): 10 / 8 / 8 models, 900 cells, 41,400 passes; synthetic standardised-feature perturbations only. Superseded v1 (9 / 4 / 4 models, 31,500 passes) is quarantined under `docs/mamba/superseded/` (RC2 archive path `mamba_research/reports/superseded/`).

## Experiment 8 results and limitations (COMPLETED, CLOSED)

Documented in `reports/experiment_8/`; primary record `reports/experiment_8/experiment_8_results.md`, decision record `reports/experiment_8/experiment_8_closure_record.md`, draft manuscript `reports/experiment_8/experiment_8_paper_draft.md`.

- **Design:** 8 single-stream architectures x 5 configurations x 5 folds (fold seed `31415`) x 2 seeds (`101`, `202`) = **400 development-only CV fits**, multimodal 61-feature input, L=10, seeds/matched widths, approved stopping rule; 0 failed fits, 0 interrupted attempts, 0 non-finite losses.
- **Configurations:** C0 = dropout 0.1, wd 1e-4, lr 1e-3; C1 = dropout 0.3; C2 = wd 1e-2; C3 = lr 3e-4; C4 = dropout 0.3, wd 1e-2, lr 3e-4 together.
- **Primary pre-registered decision:** retain C0 **for all eight architectures**; no alternative had lower E with a paired improvement above 2 bootstrap SE. E under C0 ranged from **0.0090** (FlattenedMLP) to **0.0633** (TemporalTCN). Largest gain/SE ratio was **1.97** (TemporalLSTM, C3; gain 0.0072, SE 0.0037); largest absolute gain was **0.0245** (TemporalTCN, C3; SE 0.0160).
- **Pre-defined secondary comparison only:** applying the same rule to architecture-averaged scenario errors selected **C1** (E 0.0289 -> 0.0221; gain 0.0068, SE 0.0028 = 2.4 SE; C4 reached 1.98 SE and did not qualify). C1's gain was non-negative for all eight architectures (0.0001–0.0243) but below 2 SE individually. This **does not override C0** as the decision of record.
- **Convergence:** 71/400 fits (17.8%) reached the 100-epoch cap (C0 9/80; lr 3e-4 46/160; FlattenedMLP 32/50); convergence was **not established** for those fits, and whether further training would change their errors is unknown. The stopping policy was not changed.
- **Seed variability:** median absolute gap between the two seeds' E was 0.0061 (max 0.0399), comparable to or larger than the largest single-architecture gain; the bootstrap SE resamples scenarios, not seeds.
- **Compute:** 1.51 h fit wall-clock / 1.50 h CPU over 400 fits on **one CPU thread of the authoring sandbox** (not the user's machine); TemporalMamba 1.10 h (73%); peak process RSS from the 400 stored fits (`reports/experiment_8/per_fit_results.csv`): **minimum 775 MB, median 830 MB, maximum 946 MB; TemporalMamba 895–946 MB** (supersedes the outdated `783–946 MB` quoted in `reports/experiment_8/experiment_8_analyst_notes.md` line 13 and `reports/experiment_1/experiment_1_proposal.md` line 30).

**Limitations:** only five benign and 21 attack development scenarios; FPR is descriptive only. The weight-decay axis was nearly inert (C2 reproduced C0's macro-F1 exactly in 10/10 fits for 5 of 8 architectures); C4 bundles three changes and cannot attribute effects. Scenario DDOSUDP1 had mean error 0.525–0.552 across configurations and dominates residual error. Selection and later development CV reuse the same 28 development scenarios (different fold partitions), so later development-CV scores for C0 **may be optimistically biased**; the **magnitude is unknown and has not been estimated**, and "mild"/"mildly" must not be read as a quantified claim. The frozen test split has not been used. Using C0 at L=5, on network-only/radio-only/37-/8-feature inputs, for dual-stream models, on other folds, or on the frozen test split is an **untested transfer assumption**, not a result. The `0.02` balanced-error ranking rule of thumb and the smaller-margin plateau explanation are heuristic/hypothesis, not established results. No configuration is claimed universally optimal. Wording here and in the draft manuscript follows the recovered erratum transcription described below.

## Experiment 1 — PROPOSED, NOT APPROVED, NOT EXECUTED

Documented in `reports/experiment_1/experiment_1_proposal.md` and `reports/experiment_1/experiment_1_review_brief.md`. Proposed scope: 8 single-stream architectures x 3 inputs (network 29 / radio 32 / multimodal 61) x L in {5, 10} x 5 seeds (101–505) x 5 scenario-grouped folds (fold seed 20260) = **1,200 development CV fits**, carrying C0 explicitly for every model, with the approved shared stopping policy. Dual-stream models, final refits, frozen-test evaluation and robustness work are out of scope and each requires separate approval.

**Nothing has been executed for Experiment 1:** no approval file exists (`configs/approvals/` in RC2 contains only the closed Experiment 8 authorization), no cells were created, no hardware benchmark was run, no analysis scripts were written. Compute totals (2.9–3.8 extrapolated sandbox CPU-hours in the review brief; earlier pilot-calibrated ~3.0 h) are **extrapolations with stated assumptions, not measurements**. The proposal also lists unresolved configuration and implementation issues (C0 not currently carried by the 1,200 cells, no resumable executor, no analysis/verification scripts, no parallel launcher) that must be addressed before any execution could be considered.

## Main results of the "When One Sensor Lies" workstream

### Classical baselines (validation-selected; test macro-F1)

| Modality | Selected model | Test macro-F1 |
|---|---|---:|
| network | RandomForest (`max_depth=10`, `min_samples_leaf=1`) | 0.9939 |
| radio | XGBoost (`max_depth=3`, `learning_rate=0.1`) | 0.9863 |
| multimodal | LogisticRegression (`C=0.01`) | 1.0000 |

Full tables and tuning log in `Results/baseline_report.md`. Near-ceiling scores and a single benign test scenario mean small differences are not meaningful model rankings.

### Deep-learning clean comparison

6 architectures x 3 modalities x 5 seeds = 90 runs; scenario-grouped split 22/6/7 scenarios and 2,702/635/802 train/validation/test windows; preprocessing statistics and class weight fitted on training rows only. Ranked on validation metrics only; clean test performance is not a robustness result (`Results/deep_learning_comparison/deep_learning_comparison_report.md`, `Results/deep_learning_comparison/configuration_used.json`, `Results/deep_learning_comparison/feature_names_and_preprocessing.json`).

### Inference-time manipulation

22 configurations; master attack seed `20260`; threshold 0.5; 90/90 saved runs reproduced clean test predictions exactly under the recorded tolerance (`max |diff| = 0.0`). Mean multimodal macro-F1: clean `0.993`, network-manipulated `0.942`, radio-manipulated `0.977` (averaged over architectures, configurations and seeds). Manipulating both sensors lowered mean macro-F1 more than the worse single-sensor manipulation for 6/6 architectures. These are descriptive synthetic stress-test outcomes, not robustness certificates (`Results/inference_time_attacks_release/attack_report.md`).

## Repository structure

| Path | Contents |
|---|---|
| `README.md` | This overview, status, results, methodology and structure guide. |
| `docs/` | Documentation index, authoritative RC2 architecture/methodology reports (`docs/mamba/`), superseded artifacts note, and moved notebook audits (`docs/audits/`). |
| `reports/` | `experiment_8/` results/records/closure/draft, `experiment_1/` proposal and review brief, `sensor_lies/` preparation and equivalence reports; see `reports/README.md`. |
| `manifests/` | Disambiguated RC1/RC2 checksums, test-result logs, round-trip check, post-RC2 manifests, archive inventory and verification summary; see `manifests/README.md`. |
| `mamba/` | Pre-RC1 working reports and source/config files (`*.py`, `*.yaml`, `requirements.txt`, `diagnostic.json`, `pilot_summary.txt`, `robustness_preregistration.csv`), the RC2 inner archive `mamba/mamba_research_release_candidate_2.zip`, and `mamba/files/` holding the RC1 export `mamba/files/mamba_research_release_candidate.zip` and its manifests/tests. Historical post-RC2 archive paths (`mamba/result.zip`, `mamba/report.zip`, `mamba/result2.zip`, `mamba/result3.zip`) are recorded in `manifests/README.md`; those zip files are not present locally. |
| `04_baseline_models.ipynb`, `05_deep_learning_comparison.ipynb`, `06_inference_time_telemetry_attacks*.ipynb` | Publication notebooks `04`, `05`, `06_release` (sanitized outputs, unchanged source cells) plus three earlier `06_*` provenance versions archived outside GitHub per `reports/sensor_lies/FINAL_GITHUB_READINESS_REPORT.md`. |
| `Network Dataset/`, `Radio Dataset/`, `Multimodal Datasets/` | Analysis/cleaning/alignment notebooks, CSVs, feature-column manifests and data reports. |
| `Models/deep_learning/comparison/` | `dl_comparison_models.py` and 18 `<modality>_<architecture>.pt` checkpoints. |
| `Results/` | `split_manifest.csv`, baseline outputs, `Models/*.pkl`, `deep_learning_comparison/` (metrics, figures, configuration, 90-file training-run `run_cache`), `inference_time_attacks_release/` (authoritative attack outputs), `inference_time_attacks/` (preserved original), `attack_audit/`, and `bounded_attack_experiments/` (design/phase reports, source, tests, logs). |
| `requirements.txt`, `.gitignore` | Root requirements and ignore rules (including exact-path exclusions for the two large prediction CSVs). |

## Reproducibility information

Based strictly on existing documentation (no experiments were run while preparing this repository):

1. **Mamba packages:** RC2 is the authoritative frozen release candidate (`mamba/mamba_research_release_candidate_2.zip`, inner SHA-256 `7a76f054a085f28e02fd804e6389d90dda5f3bb02a3144baac263e49b6d86136`; historically nested inside `mamba/result.zip`, outer SHA-256 `682dad761814e71aa774a6dfce2e31771466aad617bd1cb80393c948da780c08`). After extracting that archive to a directory containing `mamba_research/`, set `MAMBA_REPO_ROOT` to this repository root and run `python -m unittest discover -s mamba_research/tests -t .`. RC2 mode-1 test result: 100/100 passed (`manifests/RC2_RELEASE_TEST_RESULTS.txt`); RC1: 95/95. Tests need torch for the full run; without `MAMBA_REPO_ROOT` or torch they skip by design. Only the Experiment 8 approval file exists in `mamba_research/configs/approvals/`; `final_test.approved` does not.
2. **Mamba configuration and provenance (paths inside RC2):** `mamba_research/configs/experiment_config.yaml`, modality YAMLs, active `robustness_preregistration.csv`, `requirements.txt` / `requirements.lock.txt`, and the Experiment 8 run directory `mamba_research/results/experiment_8_regularization_study/20261223T121207Z/` (`provenance.json`, `verification.json`, 400 cell files, 400 out-of-fold `.npz` files, `analysis/`).
3. **"When One Sensor Lies":** use the project root as the working directory; notebooks discover datasets and checkpoints relative to it. `Results/deep_learning_comparison/deep_learning_comparison_report.md` records Python 3.12.10 with torch 2.15.0+cpu; confirm local versions against `configuration_used.json`. Split: `Results/split_manifest.csv`; preprocessing/feature order: `feature_names_and_preprocessing.json` and per-dataset feature-column manifests; model logic: `Models/deep_learning/comparison/dl_comparison_models.py`. Notebook order: `04` -> `05` -> `06_inference_time_telemetry_attacks_release.ipynb`. Before any rerun read the corresponding review in `docs/audits/`; the release notebook refuses to write into a non-empty `Results/inference_time_attacks_release/`.
4. No experimental result should be added to this README without regenerating it from an authorised run and recording its provenance.

## Data availability and integrity

- The per-window attack prediction table contains 2,646,600 rows x 13 columns (256,376,704 bytes; SHA-256 `0d3d449403cf1d21592523b3536aeb7f4941d9bb49cd9b87e777cbf5904dfcca`). Both preserved copies (`Results/inference_time_attacks/attack_predictions.csv` and `Results/inference_time_attacks_release/attack_predictions.csv`) are byte-identical and ignored by Git. A canonical external URL/DOI is pending; none is claimed. Aggregate tables and figures are sufficient for reported summaries.
- RC1 (122/122), RC2 (938/938) and the four available post-RC2 document hashes verify against their manifests. RC2 inner archive has 939 entries = 937 `mamba_research/` project files + `RELEASE_TEST_RESULTS.txt` + `SHA256SUMS.txt`; the 938-entry manifest covers the 937 project files plus `RELEASE_TEST_RESULTS.txt`; see `manifests/README.md` for the full 937/938/939/13 reconciliation and the erratum provenance note.
- Repository presentation cleanup removed only regenerable `__pycache__/*.pyc` bytecode (56 files, ignored by `.gitignore`); all datasets, source code, checkpoints, archives and experiment outputs are unchanged. Potential manual-review items (redundant `mamba.zip`, duplicate RC1 superseded README, environment-specific paths in historical test logs, `Results/deep_learning_comparison/run_cache`) are preserved in place.

## Erratum provenance

- **Historical original unavailable:** `manifests/POST_RC2_ADDITIONS_4_SHA256SUMS.txt` records SHA-256 `ec4de1d61253cc5d00ccf687d54e09f4f4235808326eb996fe1aad118182b88c` for `mamba_research/reports/erratum_post_rc2_documents.md`, referenced by `reports/experiment_8/experiment_8_paper_draft.md`. A read-only provenance search of all local project directories, backups, archives (including nested archives), and local `.git` objects found no file matching that hash and no original copy. Its hash is preserved as historical evidence only.
- **Recovered transcription:** `reports/experiment_8/erratum_post_rc2_documents.md` (5,654 bytes; SHA-256 `547d74eab5993ddd0c2a339258bfc710d1f6262a48a39a9c01acaa8c657ac2f5`) is an author-supplied verbatim transcription of the erratum text, written as a separate recovered document. It is **not byte-identical to the historical original and has not been hash-verified against** `ec4de1d61253cc5d00ccf687d54e09f4f4235808326eb996fe1aad118182b88c`; it must not be described or cited as the hash-verified original.
- **Editorial use:** Experiment 8 wording and RSS figures in this README follow the recovered transcription and `reports/experiment_8/experiment_8_paper_draft.md`. All historical reports, closure records, proposals, review briefs and historical checksum manifests are preserved byte-identically and were not edited to match; where those documents differ in wording, the erratum text governs. Exact authentication requires the original file matching `ec4de1d61253cc5d00ccf687d54e09f4f4235808326eb996fe1aad118182b88c`.
