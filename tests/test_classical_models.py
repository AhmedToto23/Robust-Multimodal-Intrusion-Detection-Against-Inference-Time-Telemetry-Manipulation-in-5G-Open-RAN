"""The saved classical pipelines must load and reproduce their stored predictions (issue R9)."""
import sys

import joblib
import numpy as np
import pandas as pd
import pytest

from conftest import ROOT

pytest.importorskip("xgboost")
sys.path.insert(0, str(ROOT / "tools"))
import check_models  # noqa: E402

linux_file = pytest.mark.xfail(sys.platform == "win32", strict=True, reason="saved on Linux; XGBoost on Windows rejects its random-generator state (R9 is open)")


@pytest.mark.parametrize("modality", ["network", "multimodal", pytest.param("radio", marks=linux_file)])
def test_file_loads_directly(modality):
    joblib.load(ROOT / "Results" / "Models" / f"{modality}_model.pkl")


@pytest.mark.parametrize("modality", ["network", "radio", "multimodal"])
def test_model_reproduces_stored_predictions(modality):
    data = pd.read_csv(ROOT / "Multimodal Datasets" / "multimodal_dataset_v2.csv")
    stored = pd.read_csv(ROOT / "Results" / f"{modality}_test_predictions.csv")
    pipeline, _ = check_models.load_classical(modality)
    probability = pipeline.predict_proba(data.iloc[stored.row_index][list(pipeline.feature_names_in_)])[:, 1]
    assert np.abs(probability - stored.p_attack.to_numpy()).max() <= 1e-6
    assert ((probability >= 0.5).astype(int) == stored.y_pred.to_numpy()).all()
