# R8: refit of the 126 payload control runs (2026-12-25)

**Conclusion.** The scikit-learn version alone is enough to create or remove differences of this kind. With 1.6.1 and 1.7.2 all 126 stored error counts are reproduced; with 1.8.0 and 1.9.1 they are not. **This does not establish the historical cause**, because notebooks 08 and 09 did not record their library versions. R8 is not closed.

## Execution record

| Item | Value |
|---|---|
| Approval | Supervisor approval for R1 and R8, reported by the implementation owner on 2026-12-25. The written approval has not yet been provided; it is to be added here |
| Source | Commit `388f7cb` in a separate clone, plus two scripts written for this check: `tools/rerun_payload_controls.py` (SHA-256 `31ac7633...`) and `tools/check_control_threads.py` (`c10ae545...`) |
| Models | The settings, folds and seed of `tools/run_payload_ablation.py`, all features kept. Classical models only |
| Environment | Python 3.12.10, Windows 11, Intel i7-9850H. Four environments differ only in scikit-learn (1.9.1 also installs `narwhals`): numpy 2.3.5, pandas 2.3.3, scipy 1.18.1, joblib 1.6.0. The fifth is `requirements-lock.txt` |
| New outputs | `R8_control_runs.csv` (630 refits), `R8_threads.csv` (64 refits). `Results/payload_ablation_v1/`, `Results/diagnostics/` and `Results/temporal_diagnostics/` are unchanged |

## Results

Compared with the error counts that notebooks 08 and 09 stored:

| scikit-learn | Other packages | Equal | Models that differ |
|---|---|---:|---|
| 1.6.1 | common set | 126 of 126 | none |
| 1.7.2 | common set | 126 of 126 | none |
| 1.8.0 | common set | 112 of 126 | 14 random forests |
| 1.9.1 | common set | 110 of 126 | 10 random forests, 6 gradient boosting |
| 1.9.1 | locked environment | 110 of 126 | the same 16 runs |

- **Reproduced:** both refits with 1.9.1 repeat the payload ablation of 2026-12-25 exactly, 126 of 126. The 16 differences are systematic, not random.
- **Excluded in the locked environment:** the number of threads. The 16 runs give the same counts with 1, 2, 4 and 8 threads.
- **No effect seen:** numpy 2.3.5 or 2.5.5 and pandas 2.3.3 or 3.1.1, with scikit-learn 1.9.1.

## What remains uncertain

- Which scikit-learn version notebooks 08 and 09 used. They ran on Kaggle with Python 3.13.18; the version was not saved.
- Versions 1.6.1 and 1.7.2 cannot be told apart by these results, and other older versions were not tried.
- The original ran on another platform. Another cause that gives the same counts cannot be excluded.
- Which change inside scikit-learn is responsible was not examined.

## Open

- The Kaggle version history or log of the two notebooks may show the library version. The notebooks' owner can check it.
- Otherwise, the supervisor decides whether to accept the difference as disclosed. The paper states it (110 of 126 equal). It was not changed.
- The written supervisor approval, and a check of this record by someone else.
