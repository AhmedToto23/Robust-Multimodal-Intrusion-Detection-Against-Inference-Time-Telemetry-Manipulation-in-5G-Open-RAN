# Cross-superfamily generalisation and temporal context - summary

Data: 4,139 windows, 54 contiguous sequences (gap > 2.0s), 35 scenarios.

## Part A - seeing an entire attack superfamily for the first time

* Trained without **DoS**, tested on the held-out **DoS** windows (multimodal RF): recall 0.8052 on 1684 windows / 14 scenarios.
* Trained without **DDoS**, tested on the held-out **DDoS** windows (multimodal RF): recall 0.1979 on 1263 windows / 12 scenarios.
* Trained without **PortScan**, tested on the held-out **PortScan** windows (multimodal RF): recall 1.0000 on 8 windows / 3 scenarios.
* The family-level holdout in notebook 08 (other DDoS families still in training) kept RandomForest recall >= 0.975, so any drop here is specific to removing the whole superfamily, not to a single family.

## Part B - are the windows independent?

* Mean within-sequence autocorrelation of the 61 features: lag-1 0.240, lag-5 0.129, lag-15 0.039.
* Rough design effect 1.83: 4,139 windows behave like about 2,265 independent samples. The effective sample size is far below the row count.

Context features are strictly causal (mean of the previous 5/15 seconds inside the same sequence).
* official / RandomForest: recall 0.9930 -> 1.0000 with past context (delta +0.0070).
* official / HistGradientBoosting: recall 0.9930 -> 1.0000 with past context (delta +0.0070).
* no_DDoS / RandomForest: recall 0.1979 -> 0.0610 with past context (delta -0.1370).
* no_DDoS / HistGradientBoosting: recall 0.7593 -> 1.0000 with past context (delta +0.2407).

Sequence-level (one vote per contiguous sequence, mean probability):
* official / multimodal RF with context: 10 sequences (4 benign), macro-F1 1.0000, recall 1.0000, FPR 0.0000.
* no_DDoS / multimodal RF with context: 12 sequences (0 benign), macro-F1 0.0000, recall 0.0000, FPR n/a.

## Interpretation

* Windows are dependent in time: the feature autocorrelation alone implies a design effect of about 1.83. That understates the dependence for classification, because the label is constant within a scenario - the effective number of independent label units is the 35 scenarios, not the 4,139 windows. Sequence-level or scenario-level units are the honest ones.
* Past-context features are a cheap temporal baseline; a real sequence model (GRU/TCN/Transformer) is the next step if the context features show any gain.
* Cross-superfamily recall is the harder generalisation question than the official split, and it is the one the paper should report next to the saturated number.