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
| B3 | `paper/` | PDF never compiled; layout unchecked | None | Yes | Whoever prepares the submission |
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
| C3 | `07_trust_aware_fusion.ipynb`; `docs/methodology.md` section 11 | Notebook writes other file names than the committed ones and was not run again after the configuration file was added | Error (reproducibility) | Medium: clean results are reproduced, the full run is not | No | Correction of names, then a full rerun | No change expected |
| C4 | `docs/methodology.md` section 11 | 87 of 90 checkpoints pass the notebook's 1e-6 limit in another environment | Error (reproducibility) | Low: differences up to 3.1e-6 | No | Fix the environment, or justify another limit | No |
| C5 | `docs/PROPOSED_EXPERIMENTS.md`, P2 | One benign test scenario; all benign data from one day; date and label confounded | Limitation | High for general claims on false positives and detection | No, disclosed | Disclosure; new data only for wider claims | Yes, as new versioned results |
| C6 | `validation_calibration_summary.csv` | Beta is at its lower limit in 30 of 30 runs, and the disagreement term has no measurable benefit | Limitation of the design | Medium: calibration is in effect a fixed setting | No, disclosed | Disclosure; do not tune again on this test set | Only if redesigned |
| C7 | `Multimodal Datasets/alignment_report_v2.md` section 11 | Clock difference between the sources | Unverified | Medium | No, disclosed | Question to the dataset authors, or the raw files | Possibly |
| C8 | `Network Dataset/network_data_report.md` sections 3 and 8 | Possibly cut-off exports | Unverified | Medium | No, disclosed | Question to the dataset authors | Possibly |
| C9 | `Results/payload_ablation_v1/README.md` | 16 of 126 control runs differ slightly from the earlier ones; cause not known | Unverified | Low: at most 2.3% of windows, or 2 of 8 | No, disclosed | Run with the original library versions | No change expected |
| C10 | `Results/Models/radio_model.pkl` | Radio XGBoost model not loaded in the last check; its scores were recomputed from predictions | Unverified | Low | No | Install XGBoost and load it | No |
| C11 | branch `hopes-and-prayers` | Conflicts with `main` and deletes files the paper uses | Error if merged as it is | None at present | No | Keep it unmerged | Yes, if merged |
| C12 | public Git history | An older version of notebook 07 shows a personal path | Error (privacy) | None | No | Decision; removal means rewriting shared history | No |
| C13 | `Results/bounded_attack_experiments/` | Framework incomplete, never run; its own report says NO-GO | Not part of the paper | None | No | Nothing; leave it out | No |
| C14 | `paper/main.tex`, Limitations | No learned fusion baseline | Extension | Low for the present claims | No | Only for a claim of superiority | Adds results |
| C15 | `paper/main.tex`, Limitations | No adaptive or physically validated manipulation; no second dataset | Extension | None for the present claims | No | Outside the approved scope | Adds results |
