# Dataset temporal audit (existing evidence, read-only)

Source: frozen repository, `multimodal_dataset_v2.csv` (61 model features), `split_manifest.csv`. Numbers below were computed by direct inspection
and are re-verified by `tests/test_data_pipeline.py::RealData` (run with `MAMBA_REPO_ROOT` set).

## Structure
4,139 aligned windows, 35 scenarios (29 attack, 6 benign), 1-second windows keyed on integer UTC seconds. Features: 29 network + 32 radio
(mean/std/min/max of rsrq, dlMcs, ulMcs, dlBler, ulBler, pcmax, pucchSnr, puschSnr). The v1 table/JSON only lists 59 columns; the 61-feature set is in v2 +
`feature_names_and_preprocessing.json`. 8 cells in DDOSICMP2 are NaN in the radio spread columns (median-imputed by the frozen pipeline).
Split: train 22 scenarios / 2,702 windows, validation 6 / 635, test 7 / 802. Benign scenarios: train Benign1,2,5,6; validation Benign3; test Benign4.

## Timestamps
Within every scenario: strictly increasing, no duplicates, no negative steps. The file is not globally sorted (scenario blocks are contiguous), so the pipeline
sorts explicitly. Network/radio alignment is a 1 s UTC join (4,139 of 4,190 candidate windows matched); sub-second alignment cannot be assessed. Timezone
handling (GMT vs IST scenarios) was done by the frozen alignment; it was not independently re-derived here.

## Missing intervals
184 gaps total, all but 2 in four benign scenarios (Benign2: 69 gaps, Benign3: 97, Benign4: 3 with steps of 16/19/40 s, Benign6: 13) plus ICMP1 (2). Most are a single missing
second. Those four benign scenarios hold 911 of the 1,184 benign windows. The cause of the gaps has NOT been established.

## Labels and scenario boundaries
`is_attack` is constant inside every scenario (label consistency trivially holds; 0 mixed-label sequences). Consequences: no attack onset/offset exists in the data;
scenario identity is perfectly confounded with the label; per-scenario macro-F1 is undefined (report recall for attack scenarios, FPR for the benign one).
PortScan1-3 have 2/4/2 windows and cannot form sequences of length >= 5.

## Sequence feasibility (strict, gap-free; benign / attack)
| L | train | validation | test |
|---|---|---|---|
| windows | 778 / 1924 | 177 / 458 | 229 / 573 |
| 5 | 641 / 1846 | 42 / 438 | 213 / 551 |
| 10 | 610 / 1758 | 16 / 418 | 193 / 526 |
| 20 | 560 / 1588 | **0** / 378 | 168 / 476 |
| 30 | 510 / 1418 | **0** / 338 | 148 / 426 |

## Leakage risks (hypotheses unless stated)
Label == scenario; GMT scenarios are all attacks and benign scenarios are all IST (not a feature, but a possible session fingerprint). Radio std/min/max are aggregated over
1-3 reporting UEs and attack scenarios average fewer UEs (~1.4 vs ~2): a UE-count shortcut is **plausible but unproven** -> Experiment 6. Columns that must never be features:
window_id suffix (capture counter), timestamps, `t_rel_s`, `ue_count`, `radio_n_*`, `tz_label` (enforced by `FORBIDDEN_AS_FEATURES`).
Clean performance of the frozen models is near ceiling (e.g. multimodal MLP macro-F1 ~0.999), so clean-accuracy differences will be uninformative.

## Recommendations adopted
Strict contiguity as primary; L=5,10 primary, L=20,30 exploratory; scenario-grouped CV for selection; pooled out-of-fold and per-scenario reporting; no FPR generalisation
from a single benign test scenario; separate sensitivity experiment for 1-second holes with explicit dt (Experiment 7).
