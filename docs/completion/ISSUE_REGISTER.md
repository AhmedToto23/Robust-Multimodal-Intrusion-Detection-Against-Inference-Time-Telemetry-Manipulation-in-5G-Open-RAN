# Issue register (2026-12-25)

Collected from the reports in this repository and the readiness review of the paper. No new experiment was run for it.

**Types.** *Error*: confirmed mistake. *Unverified*: concern that the available files cannot settle. *Limitation*: property of the data or design, not a bug. *Extension*: useful, not needed for the present claims. *Missing item*: something only the team can supply.

**Blocks** means that the paper should not be submitted while the item is open. No item changes the title or the research objective.

## A. Manuscript and documentation errors, corrected from existing evidence

| ID | Location | Error | Effect on validity | Needed | Changes results |
|---|---|---|---|---|---|
| A1 | `paper/main.tex`, Unseen Conditions; `README.md`; `docs/methodology.md` section 10; `COMPLETION_REPORT.md` question 7 | Higher recall of uniform late fusion on unseen attacks was left out | High: selective reporting | Correction | No |
| A2 | `paper/main.tex`, System Model and Limitations; `README.md`; `docs/DATA.md` | Alignment described as limited to one second, although the alignment report allows a clock difference of a few seconds | Medium | Disclosure | No |
| A3 | `paper/main.tex`, Known Weaknesses | Possibly cut-off source files, concentrated duplicates and partial port-scan windows not mentioned | Medium | Disclosure | No |
| A4 | `paper/main.tex`, Limitations | Planned manipulations that were not evaluated (drift, replay, only some windows) not mentioned | Medium | Disclosure | No |
| A5 | `paper/main.tex`, Limitations | False-positive rate on held-out benign scenarios not mentioned: up to 3.8% for multimodal and 13.6% for radio-only models. The first correction (commit `e745f11`) gave only 3.8% | Medium | Disclosure | No |
| A6 | `paper/main.tex`, Reproducibility | Larger probability differences in another environment not mentioned | Low | Disclosure | No |
| A7 | `paper/main.tex`, Methodology, Conclusion, tables and references | Missing settings and formulas, missing caveats, missing spread, incomplete references | High for review, none for the numbers | Correction (commit `49db666`) | No |
| A8 | `07_trust_aware_fusion.ipynb`, cells 0 and 17 | "18 saved checkpoints" and dropout indicator "essential" are misleading | Low | Clarified in `docs/methodology.md`; notebook kept as run | No |
| A9 | `manifests/README.md`, `reports/README.md` | Archives called "present locally" are not in Git | None for the paper | Correction | No |

## B. Items only the team can supply

| ID | Location | Item | Effect on validity | Blocks | Decision |
|---|---|---|---|---|---|
| B1 | `paper/main.tex` line 10; `CITATION.cff` | Authors, order, affiliations, contributions, funding | None | Yes | Team and supervisor |
| B2 | whole paper | Target venue, and with it length, template and anonymity rules | None | Yes | Supervisor |
| B3 | `paper/` | Final PDF. Only a labelled trial build in the generic IEEE layout exists (2026-12-25); no venue is chosen, so no venue rule was checked | None | Yes | Whoever prepares the submission |
| B4 | `paper/main.tex`, Acknowledgment | Statement on AI use is a draft | Integrity | Yes | All authors |
| B5 | `paper/main.tex`, Introduction | Four research questions not compared with the proposal, which is not in the repository | Medium | Yes | Supervisor |
| B6 | repository root | No licence for the team's code | None | Only if the venue asks | All code authors |
| B7 | `docs/DATA.md` | Licence of the dataset version that was downloaded not confirmed | Low | Yes, since derived tables are public | Person who downloaded the data |
| B8 | `paper/refs.bib` | Closest prior work not read in full; volume and pages of one reference come from an index | Medium | Yes | One author |
| B9 | GitHub | The public repository does not yet contain the version the paper describes | Low | Yes | Repository owner |

## C. Technical items (separate approval needed; nothing started)

Ordered by priority for the discussion with the supervisor.

| ID | Location | Item | Type | Effect on validity | Blocks | Needs | Could change results |
|---|---|---|---|---|---|---|---|
| C1 | `docs/PROPOSED_EXPERIMENTS.md`, P3 | Deep models, and so all manipulation and fusion results, use the payload shortcut feature | Limitation | High: the main comparison may partly depend on it | Supervisor decides; the present claims are worded to allow for it | New experiment or the present disclosure | Yes, as new versioned results |
| C2 | `docs/KNOWN_GAPS.md` | Per-window manipulated predictions (256 MB) are not available | Unverified | Medium: results can be checked from counts only | No | Locate the original file, whose checksum is recorded | No |
| C3 | `07_trust_aware_fusion.ipynb`; `docs/methodology.md` section 11 | Notebook writes other file names than the committed ones and was not run again after the configuration file was added | Error (reproducibility) | Low: no value used in the paper changes | No | Names corrected (work package 2) and confirmed by a full rerun on 2026-12-25. All confusion counts are equal; some ranking scores differ by up to 0.0087 (`docs/evidence/R1_NOTEBOOK07_RERUN.md`). D1 awaits an independent check; R1 awaits the supervisor | No change expected |
| C4 | `docs/methodology.md` section 11 | 87 of 90 checkpoints pass the notebook's 1e-6 limit in another environment | Error (reproducibility) | Low: differences up to 3.1e-6 | No | Environment fixed: 90 of 90 pass with 1, 4 and 6 threads, at most 2.2e-7 (`docs/evidence/MODEL_REPRODUCTION.md`). Awaiting an independent check | No |
| C5 | `docs/PROPOSED_EXPERIMENTS.md`, P2 | One benign test scenario; all benign data from one day; date and label confounded | Limitation | High for general claims on false positives and detection | No, disclosed | Disclosure; new data only for wider claims | Yes, as new versioned results |
| C6 | `validation_calibration_summary.csv` | Beta is at its lower limit in 30 of 30 runs, and the disagreement term has no measurable benefit | Limitation of the design | Medium: calibration is in effect a fixed setting | No, disclosed | Disclosure; do not tune again on this test set | Only if redesigned |
| C7 | `Multimodal Datasets/alignment_report_v2.md` section 11 | Clock difference between the sources | Unverified | Medium | No, disclosed | Question to the dataset authors, or the raw files | Possibly |
| C8 | `Network Dataset/network_data_report.md` sections 3 and 8 | Possibly cut-off exports | Unverified | Medium | No, disclosed | Question to the dataset authors | Possibly |
| C9 | `Results/payload_ablation_v1/README.md` | 16 of 126 control runs differ slightly from the earlier ones; historical cause not established. scikit-learn 1.6.1 and 1.7.2 reproduce all 126, 1.8.0 and 1.9.1 do not (`docs/evidence/R8_CONTROL_RERUN.md`) | Unverified | Low: at most 2.3% of windows, or 2 of 8 | No, disclosed | Find the version in the Kaggle record, or accept the difference as disclosed | No change expected |
| C10 | `Results/Models/radio_model.pkl` | Radio XGBoost model does not load on Windows ("input stream corrupted"): it was saved on Linux, and its random-generator state has another length there. Its 200 trees, loaded alone, reproduce all 802 stored predictions (at most 3.0e-8) | Error (reproducibility) | Low: predictions confirmed | No | Load the file on Linux with XGBoost 3.4.1, or accept the check of the trees | No |
| C11 | branch `hopes-and-prayers` | Conflicts with `main` and deletes files the paper uses | Error if merged as it is | None at present | No | Keep it unmerged | Yes, if merged |
| C12 | public Git history | An older version of notebook 07 shows a personal path. The branch `member-4-trust-aware-fusion` still has it | Error (privacy) | None | No | Decision; removal means rewriting shared history | No |
| C13 | `Results/bounded_attack_experiments/` | Framework incomplete, never run; its own report says NO-GO | Not part of the paper | None | No | Nothing; leave it out | No |
| C14 | `paper/main.tex`, Limitations | No learned fusion baseline | Extension | Low for the present claims | No | Only for a claim of superiority | Adds results |
| C15 | `paper/main.tex`, Limitations | No adaptive or physically validated manipulation; no second dataset | Extension | None for the present claims | No | Outside the approved scope | Adds results |

## D. Issues added on 2026-12-25

| ID | Location | Item | Type | Blocks | Needs | State in this branch |
|---|---|---|---|---|---|---|
| R2 | `05_deep_learning_comparison.ipynb`, cell 18a | The cell that freezes model choices has no run record | Reproducibility | No | Independent check | Checksum rebuilt and equal (`docs/evidence/FROZEN_RECORD_CHECK.md`); the time of the freeze cannot be shown |
| R3 | `requirements-lock.txt` | One Python 3.12 environment is now locked. All 14 notebooks start in it (imports only, not a full run). Two bounded-attack test files are still skipped because `evaluator_interface.py` and `reliable_output.py` were never committed, and the direct load of the radio model is an expected failure on Windows | Reproducibility | No | Decision on the two skipped files; R9 | Open |
| R6 | dataset folders | Processing from the raw captures was never rerun; no checksums of the raw files were found | Reproducibility | No | Original download, or disclosure | Open |
| R7 | `tools/verify_results.py` | Results of notebooks 08-10 were not rebuilt from their runs | Reproducibility | No | Independent check | 15 checks added. Abstention rates and the date-prediction score can only be compared with the stored value |
| I1 | `Network Dataset/network_data_report.md` | Time-zone offset still called unverified | Documentation | No | Dataset lead's agreement | Dated note proposed |
| I2 | notebooks and older reports | Another working title | Documentation | No | Team agrees to keep the historical files | Explained in `README.md` |
| I3 | shared project report outside Git | Says that version 2 of the fusion was not checked | Documentation | No | Update or withdrawal | Handled outside Git |
| I4 | this file | Issues missing from the register | Documentation | No | Repository owner's agreement | This section |
| L4 | `paper/main.tex`, Limitations | All main results come from one data split | Limitation | No, disclosed | Supervisor's acceptance, or repeated splits | Disclosed |
| L9 | `paper/main.tex`, Statistical Analysis | No significant gain over the baselines at scenario level (smallest adjusted p 0.094) | Limitation | No, disclosed | Supervisor's acceptance, or more scenarios | Disclosed |
| N1 | `paper/main.tex`, `README.md` | Verifier said to recompute all reported numbers | Error | Yes | All authors' agreement | New wording proposed |

## E. IDs of the master issue register

The team's master register uses 38 IDs. This table shows where each one is described here.

| Master ID | Here | Master ID | Here | Master ID | Here |
|---|---|---|---|---|---|
| D1 | C3 | I2 | D | T2 | B5 |
| D2 | C12 | I3 | D | T3 | B2 |
| D3 | C11 | I4 | D | T4 | B1 |
| R1 | C3 | L1 | C1 | T5 | B4 |
| R2 | D | L2 | C5 | T6 | B6 |
| R3 | D | L3 | C5 | T7 | B7 |
| R4 | C4 | L4 | D | T8 | C12 |
| R5 | C2 | L5 | C7 | T9 | C11 |
| R6 | D | L6 | C8 | T10 | B9 |
| R7 | D | L7 | C15 | N1 | D |
| R8 | C9 | L8 | C6 | N2 | B3 |
| R9 | C10 | L9 | D | N3 | B8 |
| I1 | D | T1 | C1 |  |  |
