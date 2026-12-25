# R1: full rerun of notebook 07 (2026-12-25)

**Conclusion.** The notebook ran from start to finish and wrote the 18 documented files. All confusion counts, and every value the paper takes from this folder, are reproduced. The run does not match in every value: some ranking scores (ROC-AUC, PR-AUC) differ by up to 0.0087. A rounding effect that can cause this is shown below, but it was not traced for each affected row. R1 is not closed.

## Execution record

| Item | Value |
|---|---|
| Approval | Supervisor approval for R1 and R8, reported by the implementation owner on 2026-12-25. The written approval has not yet been provided; it is to be added here |
| Source | Commit `388f7cb`, clean separate clone; notebook 07 SHA-256 `904f2738...`, `trust_fusion.py` `8e3b2e50...`, `trust_config.yaml` `4962edb1...` |
| Environment | `requirements-lock.txt`: Python 3.12.10, torch 2.15.0+cpu, numpy 2.5.5, scikit-learn 1.9.1; Windows 11, Intel i7-9850H, 6 PyTorch threads |
| Run | `jupyter nbconvert --execute`, 22:13:35 to 22:27:30, exit code 0; 13 of 13 code cells, no errors; 22 of 22 checks of the notebook passed |
| Training | No deep model was trained. The trust calibration was fitted again, as the notebook does |
| New outputs | Kept outside the repository, with the executed notebook. Their checksums are in `R1_comparison.csv`. The stored folder `Results/trust_aware_fusion/` is unchanged |

The stored run used Python 3.12.6 with the same PyTorch version. Its processor and thread count were not recorded.

## Reproduced

- The rerun and the stored folder hold the same 18 file names (this is the evidence for D1).
- Confusion counts are identical in all 9,900 rows of the main table and all 18,090 rows of the ablation table.
- Outside ranking scores and timings, no value differs by more than 1e-6.
- `tools/verify_results.py --check` passes 45 of 45 checks with the rerun outputs in place of the stored ones.
- Six of seven figures are identical byte for byte. The seventh shows timings.

## Differences

| Output | Difference | Explanation |
|---|---|---|
| Main table, ranking scores | 117 of 9,900 rows differ by more than 1e-6; ROC-AUC by up to 0.0044 | Partly shown, see below |
| Ablation table, ranking scores | 111 of 18,090 rows; ROC-AUC by up to 0.0087. 108 of them have a completely replaced sensor | Partly shown, see below |
| `defense_results.csv` | Means and deviations of the same scores, up to 0.0039 | Follows from the main table |
| Timing table, its figure and six lines of `research_results.md` | Different times | Expected; another computer, with other work running |

The paper, its tables and its figures use no ROC-AUC or PR-AUC value.

**Shown.** Ranking scores depend only on the order of the outputs. When a sensor is completely replaced, all windows have the same input, so all outputs should be equal. `tools/check_tied_scores.py` gives one stored model 802 identical rows. One thread always gives ROC-AUC 0.5. Several threads can give outputs 6.5e-9 apart, which moves ROC-AUC to values between 0.499 and 0.508 (`R1_tied_scores.csv`).

**Not shown.** The stored run kept no score per window under manipulation. So it cannot be proved that rounding caused each difference, in particular in the rows where the sensor was not completely replaced.

## Open

- The written supervisor approval.
- The supervisor's decision whether this explanation satisfies "every difference is explained".
- A check of this record by someone else.
