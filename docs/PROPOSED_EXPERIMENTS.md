# Follow-up experiments

## P1. Payload-shortcut ablation (approved and run on 2026-12-25)

Results: [`Results/payload_ablation_v1/`](../Results/payload_ablation_v1/README.md). The plan below was written before the run and is unchanged.

- **Question.** How much of the clean network and multimodal performance remains without `tcp_payload_mean`?
- **Why existing records cannot answer it.** Every stored network and multimodal model was trained with the feature. Radio-only results do not use it, but they do not tell us about the network features that remain.
- **Design.** Remove the feature (28 network, 60 multimodal features). Refit logistic regression, random forest and histogram gradient boosting with unchanged settings on the existing protocols: official split, 6 benign holdouts, 9 attack-family holdouts, 3 date holdouts and 2 attack-group holdouts. Compare with and without the feature on the same folds.
- **Metrics.** Attack recall, false-positive rate, and macro-F1 where both classes are present, reported per scenario.
- **Size.** 21 folds x 3 models x 2 inputs x 2 variants = 252 small fits; an estimated few minutes on a laptop CPU.
- **Reporting.** Written to a new folder and reported whatever the outcome.

## P2. Benign data from other capture dates (not run, approval needed)

- **Question.** Does the false-positive rate hold on benign traffic from another day?
- **Why needed.** All benign data here come from one date, so no analysis of the present tables can answer it.
- **Design.** Check whether the newer part of NetsLab-5GORAN-IDD contains benign runs from other dates. If so, process only those runs with the existing pipeline and score them with the frozen models. No retraining.
- **Cost.** The complete Kaggle dataset is about 146 GB; only the benign folder would be needed. Its size and dates have not been checked.

## P3. Deep models without the payload feature (not run, approval needed)

- **Question.** Do the manipulation and fusion results hold when the network and multimodal deep models do not use `tcp_payload_mean`?
- **Why needed.** P1 covers classical models on intact data only.
- **Design.** Retrain the 60 network and multimodal models with unchanged settings, reuse the 30 radio models, and repeat the stored evaluation. This includes rerunning the project's manipulation study, which the completion work did not do.
