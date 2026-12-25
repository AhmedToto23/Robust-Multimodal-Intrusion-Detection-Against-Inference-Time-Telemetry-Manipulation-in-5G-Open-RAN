"""Saved checkpoints must reproduce the stored CLEAN test predictions and clean fusion results.

No training and no telemetry manipulation. Takes about 20 seconds on a CPU.
"""
import numpy as np
import pandas as pd
import pytest
from sklearn.metrics import f1_score

import trust_fusion as tf
from conftest import ROOT

torch = pytest.importorskip("torch")
import dl_comparison_models as dlc  # noqa: E402

PARTS = ("train", "validation", "test")
SEEDS = (101, 202, 303, 404, 505)


@pytest.fixture(scope="module")
def records():
    data = pd.read_csv(ROOT / "Multimodal Datasets" / "multimodal_dataset_v2.csv")
    split = pd.read_csv(ROOT / "Results" / "split_manifest.csv")
    index = {p: np.flatnonzero(split.partition == p) for p in PARTS}
    predictions = pd.read_csv(ROOT / "Results" / "deep_learning_comparison" / "test_predictions.csv").set_index(["architecture", "modality", "seed"]).sort_index()
    clean = pd.read_csv(ROOT / "Results" / "trust_aware_fusion" / "clean_comparison_per_seed.csv").set_index(["method", "architecture", "seed"])
    return data, index, predictions, clean


@pytest.mark.parametrize("arch", ["mlp", "cnn", "lstm", "gru", "resmlp", "ft_transformer"])
def test_clean_predictions_and_fusion(arch, records):
    data, index, predictions, clean = records
    y = data.is_attack.to_numpy()[index["test"]]
    checkpoints = {m: dlc.load_checkpoint(ROOT / "Models" / "deep_learning" / "comparison" / f"{m}_{arch}.pt") for m in ("network", "radio", "multimodal")}
    z = {(p, m): dlc.apply_preprocessing(data.iloc[index[p]][list(c["feature_names"])], c["preprocessing"]) for p in PARTS for m, c in checkpoints.items()}
    median = {}
    for m, c in checkpoints.items():
        prep = {k: np.asarray(c["preprocessing"][k], dtype=float) for k in ("median", "mean", "scale")}
        median[m] = (prep["median"] - prep["mean"]) / prep["scale"]
    for seed in SEEDS:
        p = {}
        for m, c in checkpoints.items():
            model = dlc.model_from_checkpoint(c, seed).eval()
            with torch.no_grad():
                for part in PARTS if m != "multimodal" else ("test",):
                    x = torch.from_numpy(np.ascontiguousarray(z[part, m], dtype=np.float32))
                    p[part, m] = torch.sigmoid(model(x).double()).numpy().ravel()
            stored = predictions.loc[(arch, m, seed)].sort_values("row_index")
            assert np.abs(p["test", m] - stored.y_probability.to_numpy()).max() < 1e-5
            assert ((p["test", m] >= 0.5).astype(int) == stored.y_pred.to_numpy()).all()
        fuser = tf.TrustAwareFusion(tf.TrustFusionConfig())
        fuser.fit_train(z["train", "network"], z["train", "radio"], median["network"], median["radio"], p["train", "network"], p["train", "radio"])
        fuser.calibrate_validation_clean(z["validation", "network"], z["validation", "radio"], p["validation", "network"], p["validation", "radio"])
        out = fuser.fuse(z["test", "network"], z["test", "radio"], p["test", "network"], p["test", "radio"])
        assert f1_score(y, out.y_pred, average="macro") == pytest.approx(clean.loc[("trust_aware_fusion", arch, seed), "macro_f1"], abs=1e-9)
