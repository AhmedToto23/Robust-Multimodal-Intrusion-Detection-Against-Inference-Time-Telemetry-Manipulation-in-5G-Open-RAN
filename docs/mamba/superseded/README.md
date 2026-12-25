# Superseded artifacts (kept for traceability only -- NOT part of the active design)
`robustness_preregistration_v1.csv` (and `reports/superseded/robustness_preregistration_v1.md`) were produced before the model registry was made the single
source of model lists. They list 9 multimodal / 4 network-only / 4 radio-only models, sum to 31,500 evaluation passes and contradict the active design.
The active table is `configs/robustness_preregistration.csv` (10 / 8 / 8 models, 900 cells, 41,400 passes), regenerated from `models/model_specs.py`.
Tests assert that exactly one active pre-registration CSV exists and that it equals a fresh regeneration from the registry.
