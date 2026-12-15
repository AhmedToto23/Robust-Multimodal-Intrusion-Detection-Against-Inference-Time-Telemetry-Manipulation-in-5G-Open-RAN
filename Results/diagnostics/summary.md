# Session-confounding diagnostics - summary

Data: 4,139 windows in 35 scenarios (6 Benign, 29 attack). Benign capture dates: ['2025-04-14']; attack capture dates: ['2025-02-27', '2025-03-06', '2025-04-03'].

## What was found

1. **Official scenario-grouped split (reference).** Multimodal RandomForest macro-F1 = 0.9939 (attack recall 0.9930, FPR 0.0000).
2. **Leave one capture date out** (the held-out fold is Attack-only, so read recall): mean attack recall = 0.6916 for RandomForest. The Benign date cannot be held out at all: there is no Benign window outside it (that fold is IMPOSSIBLE by construction).
3. **Benign-scenario holdout (FPR on an unseen Benign scenario).** Mean FPR = 0.0064, worst 0.0383 for RandomForest (official test FPR is 0.0000 because the test has a single, easy Benign scenario).
4. **Unseen attack family.** Mean attack recall = 0.9972 for RandomForest (vs 0.9930 on the official split): attack detection transfers across families better than the date hold-out does.
5. **Paired session ablation.** Removing the test capture date from training changes multimodal recall by -0.3329 on average (negative = recall dropped without the same-date data). Caveat: a capture date also carries its attack super-family, so session and attack-type dependence are not separable here.
6. **Session fingerprint.** The nearest training-scenario centroid has the same capture date for 7/7 test scenarios; capture date is predictable from the features with balanced accuracy 0.9857 (majority baseline 0.3477). Attack family also differs by date, so this shows that the features encode the capture condition, not why.
7. **Hard baselines (official split).** Best single feature per block: network: macro-F1 1.0000 (`tcp_payload_mean`, train AUC 0.9955 (rule x <= 0)); radio: macro-F1 0.9404 (`rsrq_min`, train AUC 0.9613 (rule x >= -11)); multimodal: macro-F1 1.0000 (`tcp_payload_mean`, train AUC 0.9955 (rule x <= 0)).
8. **Uncertainty.** Scenario-cluster bootstrap (multimodal RF): attack recall 0.9931 [0.9838, 1.0000]; macro-F1 0.8321 [0.4968, 1.0000], but only 0.6720 of replicates contain both classes, so the macro-F1 interval is not trustworthy - the single Benign scenario dominates it.

## Interpretation

* The pipeline itself does not leak labels (this notebook re-checks the feature manifests and the split), but the **evaluation unit** is too optimistic: windows are dependent and sessions are shared across partitions.
* All Benign telemetry comes from one capture date/session, so cross-session generalisation of the false-positive rate cannot be measured with this dataset. Any claim beyond 'same-session' is unsupported.
* The data are per-second time series; these models (like the project's) treat windows as independent and ignore time.
