# Proposed follow-up experiments (not run, approval needed)

## P1. Payload-shortcut ablation (recommended before submission)

- **Question.** How much of the clean network and multimodal performance remains without `tcp_payload_mean`?
- **Why existing records cannot answer it.** Every stored network and multimodal model was trained with the feature. Radio-only results do not use it, but they do not tell us about the network features that remain.
- **Design.** Remove the feature (28 network, 60 multimodal features). Refit logistic regression, random forest and histogram gradient boosting with unchanged settings on the existing protocols: official split, 6 benign holdouts, 9 attack-family holdouts, 3 date holdouts and 2 attack-group holdouts. Compare with and without the feature on the same folds.
- **Metrics.** Attack recall, false-positive rate, and macro-F1 where both classes are present, reported per scenario.
- **Size.** 21 folds x 3 models x 2 inputs x 2 variants = 252 small fits; an estimated few minutes on a laptop CPU.
- **Reporting.** Written to a new folder and reported whatever the outcome.

## P2. Benign data from other capture dates (recommended for a stronger paper)

- **Question.** Does the false-positive rate hold on benign traffic from another day?
- **Why needed.** All benign data here come from one date, so no analysis of the present tables can answer it.
- **Design.** Check whether the newer part of NetsLab-5GORAN-IDD contains benign runs from other dates. If so, process only those runs with the existing pipeline and score them with the frozen models. No retraining.
- **Cost.** The complete Kaggle dataset is about 146 GB; only the benign folder would be needed. Its size and dates have not been checked.
