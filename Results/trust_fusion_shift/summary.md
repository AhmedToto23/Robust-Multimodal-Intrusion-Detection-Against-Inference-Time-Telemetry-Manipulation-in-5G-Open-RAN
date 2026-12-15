# Trust-aware fusion under superfamily shift - summary

Base models: RandomForest (network-only, radio-only, early-fusion multimodal). Trust estimators are fitted on the protocol's training rows and calibrated on its validation rows only; the test rows are never used for fitting. Protocols: official, no_DDoS, no_DoS.

## Clean data

* **official** - recall: network 0.9930, radio 1.0000, early 0.9930, uniform late 1.0000, trust 1.0000 | macro-F1: early 0.9939, uniform late 1.0000, trust 1.0000 | FPR: network 0.0000, radio 0.0000, trust 0.0000.
* **no_DDoS** - recall: network 0.9272, radio 0.0063, early 0.1655, uniform late 0.3793, trust 0.2518 | macro-F1: early 0.1420, uniform late 0.2750, trust 0.2011 | FPR: network n/a, radio n/a, trust n/a.
* **no_DoS** - recall: network 0.2720, radio 0.2452, early 0.6146, uniform late 0.3106, trust 0.2167 | macro-F1: early 0.3807, uniform late 0.2370, trust 0.1781 | FPR: network n/a, radio n/a, trust n/a.

## Under manipulation (mean over the 22 attacks)

* official / network manipulated - macro-F1: early 0.8114, uniform late 0.9972, trust 1.0000 | ESR: early 0.2070, uniform late 0.0010, trust 0.0000 | CMIA (trust) 0.9936.
* official / radio manipulated - macro-F1: early 0.9939, uniform late 0.9960, trust 0.9969 | ESR: early 0.0000, uniform late 0.0046, trust 0.0036 | CMIA (trust) 0.9120.
* official / both manipulated - macro-F1: early 0.7557, uniform late 0.8848, trust 0.8809 | ESR: early 0.2595, uniform late 0.1161, trust 0.1224 | CMIA (trust) n/a.
* no_DDoS / network manipulated - macro-F1: early 0.0521, uniform late 0.1212, trust 0.0648 | ESR: early 0.7184, uniform late 0.6587, trust 0.7368 | CMIA (trust) 0.9283.
* no_DDoS / radio manipulated - macro-F1: early 0.1535, uniform late 0.2651, trust 0.3996 | ESR: early 0.4134, uniform late 0.2341, trust 0.0323 | CMIA (trust) 0.8177.
* no_DDoS / both manipulated - macro-F1: early 0.1031, uniform late 0.1328, trust 0.1719 | ESR: early 0.6931, uniform late 0.6796, trust 0.5577 | CMIA (trust) n/a.

## Interpretation

* Under an unseen superfamily the base models disagree sharply by modality; a fusion method is only useful if it approaches the best sensor instead of the average.
* Trust-aware fusion is fitted on clean training telemetry only; it never sees the held-out superfamily or the attacks, so these comparisons are out-of-sample.
* With one Benign scenario and few scenarios per superfamily, differences of a few windows are not significant; treat the ranking as descriptive.