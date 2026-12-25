# Data

## Source

NetsLab-5GORAN-IDD, Network Softwarization and Security Labs (NetsLab), University College Dublin.

- Kaggle: <https://www.kaggle.com/datasets/netslabdemo/netslab-5g-oran-idd>
- DOI: <https://doi.org/10.34740/kaggle/ds/7416931>
- Licence shown by Kaggle on 2026-12-25 for version 4: **CC BY 4.0**
- Paper the authors ask users to cite: A. Civciss, V. Ravihansa, F. Abed Zadeh, C. Sandeepa and M. Liyanage, "Silent Signals, Loud Threats: Using dApps for Radio Signal Intelligence-based Intrusion Detection in 5G O-RAN," IEEE GLOBECOM 2025, pp. 6075-6080, doi:10.1109/GLOBECOM59602.2025.11431902.

This project uses the older part of the dataset ("Version 1"). The team should confirm that the copy it downloaded carried the same licence. The raw packet files are not stored here.

## Changes made to the source (CC BY 4.0 notice)

Packets were de-duplicated and aggregated into 1-second windows; radio records were de-duplicated and aggregated per second over the reporting devices; both were joined on scenario and UTC second.

| Table | Rows |
|---|---:|
| `Network Dataset/network_clean.csv` | 4,190 windows |
| `Radio Dataset/radio_window_features_v2.csv` | 4,590 windows |
| `Multimodal Datasets/multimodal_dataset_v2.csv` (used by all experiments) | 4,139 windows, 35 scenarios |
| `Results/split_manifest.csv` | 2,702 train / 635 validation / 802 test |

`network_features.csv` contains augmented rows and is not used by any reported experiment. `multimodal_dataset.csv` is the superseded first alignment.

## Known problems

1. **`tcp_payload_mean` separates the classes.** It is zero in all 2,955 aligned attack windows. Two mechanisms contribute. The TCP attack windows carry no TCP payload at all. For windows without any TCP packet (UDP and ICMP attacks) the feature is undefined and `01b - Network cleaning.ipynb` fills it with 0. Attack captures therefore look as if no ordinary application traffic ran at the same time; whether that comes from the testbed or from how the captures were exported is not known.
2. **Capture date equals label.** Benign: 2025-04-14. Attacks: 2025-02-27, 2025-03-06 and 2025-04-03.
3. **Idle benign seconds are missing.** Benign captures contain 302 seconds without packets. They have no network window, so false positives during idle periods are not measured.
4. **PortScan has 8 windows** in three scenarios.
5. **Two windows of DDOSICMP2 lack PUSCH SNR.** They are imputed with training medians.
6. **Clock difference.** Network and radio clocks may differ by a few seconds. No correction was applied (`Multimodal Datasets/alignment_report_v2.md`, section 11).
7. **Some source exports look truncated**, as several end at round row counts. See `Network Dataset/network_data_report.md`.
