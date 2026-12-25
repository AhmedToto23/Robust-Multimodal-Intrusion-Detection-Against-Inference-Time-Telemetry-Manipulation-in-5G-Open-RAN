"""R1: can rounding alone move ROC-AUC when a model gets identical inputs? (one stored model, no manipulation)

    python tools/check_tied_scores.py --out FILE.csv

802 identical rows should give 802 equal scores and ROC-AUC 0.5. Any other value is a rounding effect.
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import roc_auc_score

from check_models import ROOT, dlc

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    y = pd.read_csv(ROOT / "Results/network_test_predictions.csv").y_true.to_numpy()
    checkpoint = dlc.load_checkpoint(ROOT / "Models/deep_learning/comparison/network_mlp.pt")
    model, rows = dlc.model_from_checkpoint(checkpoint, 202).eval(), []
    for value in (0.0, 0.3):
        for batch in (256, 512, 802):
            for threads in (1, 4, 6):
                torch.set_num_threads(threads)
                x = torch.full((len(y), len(checkpoint["feature_names"])), value, dtype=torch.float32)
                with torch.no_grad():
                    p = np.concatenate([torch.sigmoid(model(x[i:i + batch]).double()).numpy().ravel() for i in range(0, len(y), batch)])
                rows.append({"model": "mlp", "seed": 202, "input_value": value, "batch_size": batch, "threads": threads,
                             "distinct_scores": len(np.unique(p)), "spread": float(np.ptp(p)), "roc_auc": roc_auc_score(y, p)})
    table = pd.DataFrame(rows)
    table.to_csv(args.out, index=False, lineterminator="\n")
    print(table.to_string(index=False))
