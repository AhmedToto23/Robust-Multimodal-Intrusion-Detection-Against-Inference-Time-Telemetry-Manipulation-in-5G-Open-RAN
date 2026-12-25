# Robust Multimodal Intrusion Detection Against Inference-Time Telemetry Manipulation in 5G Open RAN

This project builds a multimodal intrusion-detection system (IDS) from network and radio telemetry of a 5G Open RAN testbed, and measures how reliable it stays when one or both telemetry streams are manipulated at inference time. It compares network-only, radio-only, early-fusion, uniform late-fusion and trust-aware late-fusion detectors.

Some older reports use the working title *When One Sensor Lies*. They describe the same project.

## What the evidence supports

| Question | Answer from the stored records |
|---|---|
| Clean detection | Near ceiling for every input. Selected classical models reach test macro-F1 0.994 (network), 0.986 (radio) and 1.000 (multimodal). |
| Effect of manipulation on early fusion | Mean macro-F1 falls from 0.993 to 0.942 (network manipulated), 0.977 (radio) and 0.895 (both). |
| Trust-aware fusion, network manipulated | 0.994, against 0.942 for early and 0.966 for uniform late fusion; better in 7 of 7 test scenarios. The unmanipulated radio model alone scores 0.992. |
| Trust-aware fusion, radio manipulated | 0.983, against 0.977 and 0.973; not consistent across architectures or scenarios. |
| Trust-aware fusion, both manipulated | 0.907, against 0.895 and 0.908; no benefit over uniform late fusion. It abstains on 56% of windows. |
| Unseen attack groups | Recall can collapse. With DDoS left out of training, multimodal classical models detect 20% to 76% of DDoS windows, depending on the model. Trust-aware fusion does not fix this and is worse than uniform late fusion here (recall 0.252 against 0.379 without DDoS, 0.217 against 0.311 without DoS). |

Read these numbers with the limitations below. They describe one dataset, one split and synthetic manipulations.

## Limitations that affect every result

1. **Payload shortcut.** `tcp_payload_mean` is zero in all 2,955 attack windows and in only 9 of 1,184 benign windows, and gives test macro-F1 1.0 on its own. Without it, most classical models keep their score on the official split, but recall on some unseen attacks drops sharply ([results](Results/payload_ablation_v1/README.md)). The deep models and all manipulation and fusion results still use it.
2. **Date and label are confounded.** All benign data come from one day (2025-04-14) on which no attack was recorded.
3. **One benign test scenario.** The false-positive rate rests on Benign4 (229 windows).
4. **Manipulations are synthetic.** They are label-independent changes in standardised feature space, not validated physical attacks, and they do not adapt to the defence.
5. **Second-level alignment only.** The two clocks may differ by a few seconds, and no packet-to-UE correspondence is claimed.

## Pipeline

![Trust-aware fusion flow](docs/figures/architecture.png)

| Stage | Where |
|---|---|
| Network windows (29 features) | `Network Dataset/` |
| Radio windows (32 features) | `Radio Dataset/` |
| UTC-second alignment (4,139 windows, 35 scenarios) | `Multimodal Datasets/` |
| Classical baselines | `04_baseline_models.ipynb` |
| Six deep architectures, three inputs, five seeds | `05_deep_learning_comparison.ipynb`, `Models/deep_learning/comparison/` |
| Manipulation study (22 configurations) | `06_inference_time_telemetry_attacks_release.ipynb` |
| Trust-aware fusion | `trust_fusion.py`, `trust_config.yaml`, `07_trust_aware_fusion.ipynb` |
| Confounding, unseen-group and shift diagnostics | notebooks `08`, `09`, `10` |

The CNN, LSTM and GRU read the feature vector as a sequence of columns. They are not temporal models.

## Install and verify

Python 3.12 or newer. `requirements-lock.txt` lists the exact versions of the last check.

```bash
pip install -r requirements.txt
python tools/verify_results.py          # recompute the main results from stored records
python -m pytest tests                  # unit tests and clean checkpoint reproduction (about 30 s, CPU)
python tools/check_models.py            # saved models against stored predictions; reports a failed direct load of the radio model on Windows
python tools/check_notebooks.py         # imports of all 14 notebooks only; does not run them
python tools/make_paper_figures.py      # redraw the manuscript figures
python tools/make_paper_tables.py       # rewrite the manuscript tables from records
```

On Windows, clone into a short path such as `C:\src\oran-ids`; some files exceed the 260-character limit in deep folders.

Rerunning notebooks 04 to 10 is not needed to check the results. Notebooks 06 and 07 refuse to write into a non-empty result folder, so stored results are not overwritten.

## Documentation

| Document | Content |
|---|---|
| [paper/main.tex](paper/main.tex) | Manuscript (IEEE format) |
| [docs/evidence/VERIFICATION.md](docs/evidence/VERIFICATION.md) | Every check and the paired fusion comparison |
| [docs/methodology.md](docs/methodology.md) | Trust estimation, fusion, calibration, ablations |
| [docs/DATA.md](docs/DATA.md) | Data source, licence, processing, known problems |
| [docs/EXPERIMENT_STATUS.md](docs/EXPERIMENT_STATUS.md) | What was run, what was only proposed |
| [Results/payload_ablation_v1/README.md](Results/payload_ablation_v1/README.md) | Classical models with and without the payload feature |
| [docs/PROPOSED_EXPERIMENTS.md](docs/PROPOSED_EXPERIMENTS.md) | Follow-up experiments and their status |
| [docs/completion/ISSUE_REGISTER.md](docs/completion/ISSUE_REGISTER.md) | Open issues, their type and who decides |
| [docs/KNOWN_GAPS.md](docs/KNOWN_GAPS.md) | Files that are cited but missing |
| [docs/completion/COMPLETION_REPORT.md](docs/completion/COMPLETION_REPORT.md) | Audit outcome and open items |
| [CHANGELOG.md](CHANGELOG.md) | Changes made during completion |

## Mamba extension (separate work)

`docs/mamba/` and `reports/experiment_8/` document a separate study of temporal state-space models. Experiment 8 (400 development-only cross-validation fits) is complete and closed. Experiment 1 was only proposed. Neither supports a claim in the main paper, and the Mamba source code is not in this repository.

## Licence and citation

The derived tables come from NetsLab-5GORAN-IDD, which is published under CC BY 4.0; see [docs/DATA.md](docs/DATA.md) for the required attribution. The team has not yet chosen a licence for its own code, so no reuse rights are granted for it. To cite this work use [CITATION.cff](CITATION.cff).
