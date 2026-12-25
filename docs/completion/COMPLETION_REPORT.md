# Completion report (2026-12-25)

**Overall status: PARTIALLY VERIFIED.** The code, records and documentation agree and the main numbers can be recomputed. The manuscript is a full draft but is not ready to submit; question 10 lists what is missing.

## Answers

**1. What was wrong initially?** See [INITIAL_ASSESSMENT.md](INITIAL_ASSESSMENT.md), section D.

**2. What was corrected?** Pull request 7 was merged locally with its history. Checksums, tests, requirements, personal paths, README, overstated fusion wording and the missing manuscript were dealt with. No historical result was changed. See [CHANGELOG.md](../../CHANGELOG.md).

**3. What was validated?**

| Item | Status |
|---|---|
| Dataset counts, split integrity, payload shortcut, date confounding | VERIFIED |
| Classical and deep results on intact data, from stored predictions | VERIFIED |
| 90 deep checkpoints reproduce their clean predictions | VERIFIED |
| Manipulation and fusion results, from stored per-seed counts | VERIFIED |
| Payload ablation P1: run counts, scenario totals and control runs | VERIFIED |
| Trust-aware fusion version 2 (ablation), from stored per-seed counts | VERIFIED |
| Mamba Experiment 8 run counts and selected configurations | VERIFIED |
| Recorded checksums; bounded-framework tests; requirements; title and README | FIXED AND VERIFIED |
| Personal path in notebook 07 | FIXED at the branch tip; still in the public Git history |
| Notebooks 08 to 10 | PARTIALLY VERIFIED: committed outputs read, not rerun |
| Notebook 07 after pull request 7 | PARTIALLY VERIFIED: rerun in full on 2026-12-25; all confusion counts equal, some ranking scores differ by up to 0.0087 (`docs/evidence/R1_NOTEBOOK07_RERUN.md`) |
| Radio XGBoost model file | PARTIALLY VERIFIED: its trees reproduce all stored predictions, but the file, saved on Linux, does not load directly on Windows (`docs/evidence/MODEL_REPRODUCTION.md`) |
| Per-window manipulated predictions | UNRESOLVED: the 256 MB table is not in Git |
| Physical realism of the manipulations | NOT APPLICABLE: not claimed |

**4. Which experiments were already complete?** Classical baselines, deep comparison, manipulation study, fusion with ablations, diagnostics and Mamba Experiment 8. None had to be repeated.

**5. Which additional experiments are necessary and approved?** P1 (classical models without the payload feature) was approved and run on 2026-12-25; see [the results](../../Results/payload_ablation_v1/README.md). P2 (benign data from another day) and P3 (deep models without the feature) are proposed in [PROPOSED_EXPERIMENTS.md](../PROPOSED_EXPERIMENTS.md) and not approved.

**6. What remains unresolved?** The effect of the payload shortcut on the deep models and the fusion results; date confounding; one benign test scenario; missing files ([KNOWN_GAPS.md](../KNOWN_GAPS.md)); a licence for the team's code; author list and venue.

**7. What can be claimed?** On this dataset, early fusion loses performance under synthetic manipulation. Trust-aware late fusion is better than early and uniform fusion under network manipulation in 7 of 7 test scenarios, mainly because it falls back to the intact radio model. It is not shown to help under radio manipulation or when both streams are manipulated. When DDoS or DoS attacks are unseen in training, its recall is lower than that of uniform late fusion. No scenario-level comparison with the baselines is significant after Holm correction (smallest adjusted p = 0.094).

**8. What are the limitations?** One testbed, one split, seven test scenarios, a payload shortcut, date confounding, synthetic non-adaptive manipulation, a possible clock difference between the two sources and no learned fusion baseline.

**9. Is it reproducible?** The main results and the paper's tables and figures can be recomputed from this repository. Full retraining was not attempted. Manipulated per-window predictions and the Mamba study cannot be reproduced from it.

**10. Is the manuscript ready for submission?** Not yet. It needs a compiled PDF, the author list and venue, a confirmed statement on AI use, a check of the four questions against the project proposal, a read-through by the team, and preferably experiment P3, since the manipulation and fusion results still use models trained with the payload feature.

All open items, with type and owner, are in [ISSUE_REGISTER.md](ISSUE_REGISTER.md).

## Treatment of each scientific issue

| Issue | Affected claim | Can the records settle it? | Code fix | New experiment | Correction made |
|---|---|---|---|---|---|
| `tcp_payload_mean` shortcut | clean detection, network and multimodal | No; every such model used it | None; the feature is computed as designed | P1 done; P3 open | Disclosed; P1 shows most classical scores do not depend on it alone, but recall on some unseen attacks does |
| Date equals label | all detection claims | Partly (notebooks 08 and 09) | None | P2 | Disclosed; date-holdout recall reported |
| Few benign scenarios | false-positive rate | Partly (benign holdouts) | None | P2 | FPR limited to this split |
| Dependence between windows | significance | Yes | None | No | Scenario-level test in place of window-level claims |
| Synthetic against physical manipulation | robustness | No | None | Outside the scope | Wording limited to feature space |
| Matched comparisons | fusion against early fusion | Yes; inputs are identical | None | No | Paired table with runs, architectures and scenarios |
| Trust-fusion effectiveness | defence claim | Yes | None | No | Claim limited to network manipulation; radio-only baseline shown |
| Unseen attack groups | generalisation | Yes (notebooks 09 and 10) | None | No | Failure reported, with the range over three models |
| Independent repetition | stability | Partly; seeds only | None | More data | Seeds described as training variation only |
