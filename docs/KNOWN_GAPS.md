# Known gaps

Files that documents or tests refer to but that were never committed. Nothing was reconstructed.

| Missing | Referred to by | Effect |
|---|---|---|
| `evaluator_interface.py`, `reliable_output.py`, `experiment_runner.py`, `checkpoint_integrity.py`, `real_checkpoint_evaluator.py` and their tests | bounded-attack phase reports | Two test files are skipped. No reported result depends on them. |
| `STAGE_C_CUSTODIAN_DEPLOYMENT_READINESS.md` | Stage D.1 protocol | Documentation only |
| `attack_predictions.csv` (256 MB, SHA-256 `0d3d4494...dfcca`) | manipulation study | Per-window values cannot be rechecked here. Per-seed counts and scenario tables can. |
| Mamba source code, RC1 and RC2 archives, per-fit cell files | `docs/mamba/`, `manifests/` | Experiment 8 cannot be rerun from this repository |
| Project proposal and work specification | notebook 07, `docs/methodology.md` | The four research questions in the paper cannot be compared with the approved ones |
| Original Experiment 8 erratum | `manifests/POST_RC2_ADDITIONS_4_SHA256SUMS.txt` | Only a transcription exists |
| Earlier versions of notebook 06 | audit reports | Historical |

If a team member still has the missing modules, commit them from the original machine. Do not rewrite them from the reports.

Some hash-locked historical records contain a generic project path such as `D:\ds project\...`. They hold no personal name and were left unchanged so that their checksums stay valid.
