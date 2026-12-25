# Changelog

## 2026-12-25: work package 3, approved reruns (local, awaiting review)

Supervisor approval was reported by the implementation owner; the written approval has not yet been provided. The reruns used separate copies. No stored result, deep model or dataset was changed, and the paper was not changed.

- **R1** (awaiting the supervisor): notebook 07 ran in full. All confusion counts are equal; some ranking scores differ by up to 0.0087, and the cause is not proved for every row. New tools: `compare_rerun.py`, `check_tied_scores.py`. See `docs/evidence/R1_NOTEBOOK07_RERUN.md`.
- **D1** (awaiting an independent check): the rerun wrote the 18 documented file names.
- **R8** (awaiting the supervisor): 126 control models refitted in five environments. The historical cause is not established. New tools: `rerun_payload_controls.py`, `check_control_threads.py`. See `docs/evidence/R8_CONTROL_RERUN.md`.

## 2026-12-25: work package 2, environment (local, awaiting review)

Approved by the implementation owner. No model was trained, notebook 07 was not run, and no stored result, model or dataset was changed.

- **R3** (open): `requirements-lock.txt` lists all packages of one Python 3.12 environment. `tools/check_notebooks.py`: the imports of all 14 notebooks work. Two bounded-attack test files remain skipped because their source files were never committed.
- **R4** (awaiting an independent check): `tools/check_models.py`: 90 of 90 deep models are within 1e-6 with 1, 4 and 6 threads.
- **R9** (open): the radio XGBoost file, saved on Linux, does not load directly on Windows. Its trees reproduce the stored predictions.
- **D1** (open until the approved rerun): the code of notebook 07 uses the committed file names. Its saved outputs are unchanged.
- **Paper** (needs all authors): reproduction difference given as 2.2e-7 and not 1.1e-7, because it depends on the number of threads; repository link and Table II fit their columns.
- **Trial PDF**: `tools/build_trial_pdf.py`. N2 stays open until a venue is chosen.

## 2026-12-25: work package 1, evidence and documentation (local, awaiting approvals)

Started with the implementation owner's approval. No model was trained, no manipulation was run and no result file was changed.

- **R2**: `tools/check_frozen_record.py` rebuilds the frozen record of notebook 05; its checksum equals the stored one.
- **R7**: `tools/verify_results.py` has 15 new checks for notebooks 08-10 (45 in total).
- **Correction**: the paper gave 3.8% as the worst false-positive rate on a held-out benign scenario. That is the multimodal value; radio-only models reach 13.6%. The mistake came with commit `e745f11`.
- **N1** (needs all authors): the paper, README and completion report now say that the verifier covers the main results. The paper also says that the design effect uses lags 1, 5 and 15.
- **I1** (needs the dataset lead): notes in the network data report point to the later time-zone validation.
- **I4** (needs the repository owner): 11 issues added to the register, with a table of the 38 master IDs.

## 2026-12-25: documentation errors from the issue register (local, for review)

No experiment was run; no code, model or result file was changed.

- `docs/completion/ISSUE_REGISTER.md`: all open issues with type, effect, required action and owner.
- Paper: possible clock difference between the sources, capture quality, manipulations that were not evaluated, worst held-out false-positive rate, and reproduction differences in another environment.
- README, methodology and completion report: unseen attacks, where uniform late fusion has the higher recall.
- Methodology: two statements in notebook 07 clarified. Index pages for reports and manifests: which files are not in Git. Known gaps: the project proposal.

## 2026-12-25: manuscript corrections after a readiness review

No experiment was run and no result file was changed.

- Results that were missing are now reported: uniform late fusion beats trust-aware fusion when DDoS or DoS attacks are unseen, and the dropout indicator matters for complete radio dropout.
- Methods: manipulation settings, indicator and calibration formulas, classical search grid and fixed settings.
- Tables: spread over 30 runs, and a comparison with the sensor that is not manipulated (`docs/evidence/fusion_single_sensor_comparison.csv`).
- Wording narrowed in the abstract, results, discussion and conclusion. Stored latency figures added.
- Related work: three papers added; reference details completed. New compact Fig. 1.
- Draft statement on AI use, to be confirmed by the team.

## 2026-12-25: version 2 of trust-aware fusion added as an ablation

- `Results/trust_aware_fusion_v2/`: records and code of version 2, copied unchanged from commit `95629fd` (branch `hopes-and-prayers`, by Hesham Kamh). Version 1 stays the main method and its files are untouched.
- Paper, methodology and experiment status: short comparison of the two versions. `tools/verify_results.py` has two more checks and a comparison table.
- No manipulation was run and no model was trained.

## 2026-12-25: completion branch `research-completion`

No manipulation was run and no historical result file was changed. The only new training is the approved experiment P1.

### Merged
- Pull request 7: `trust_config.yaml`, architecture diagram and methodology. The documents moved from `documentation/` to `docs/` and the diagram script to `tools/`.

### Fixed
- `.gitattributes`: files are checked out byte for byte, so recorded checksums match on Windows.
- Bounded-attack framework: the validator now accepts the eight documented missing PUSCH SNR cells; one outdated assertion and one missing temporary folder were corrected; two test files that need uncommitted modules are skipped with a message.
- `requirements.txt` lists what the code imports; `requirements-lock.txt` records the tested versions.
- Notebook 07: heading number corrected from 06 to 07; a personal Windows path was removed from stored output.
- `Results/attack_audit/ATTACK_IMPLEMENTATION_AUDIT.md`: a local path was replaced by a relative one.
- `docs/methodology.md`: the summary of results under radio manipulation now matches the evidence.
- README rewritten under the original title. The previous text is in `docs/history/README_before_completion.md`.

### Added
- `Results/payload_ablation_v1/` and `tools/run_payload_ablation.py`: experiment P1, 252 classical fits with and without `tcp_payload_mean`.
- `tools/verify_results.py` with its report in `docs/evidence/`.
- `tests/`: verifier, trust estimator, checkpoint reproduction and manuscript checks.
- `paper/`: manuscript, bibliography, generated tables and figures.
- Data, experiment status, known gaps, proposed experiments, assessment and completion documents; `CITATION.cff`.
