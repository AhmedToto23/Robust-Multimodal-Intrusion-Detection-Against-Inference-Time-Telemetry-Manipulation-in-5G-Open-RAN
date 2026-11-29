from __future__ import annotations

from functools import lru_cache
import json
from pathlib import Path
from typing import Mapping, Optional, Sequence

import numpy as np

BASE_DIR = Path(__file__).resolve().parent
FROZEN_PREPROCESSING_PATH = BASE_DIR.parent / "deep_learning_comparison" / "feature_names_and_preprocessing.json"
SUPPORTED_BLOCKS = ("network", "radio", "multimodal")
ROUNDTRIP_REL_TOLERANCE = 1e-3


@lru_cache(maxsize=1)
def load_frozen_preprocessing() -> dict:
    payload = json.loads(FROZEN_PREPROCESSING_PATH.read_text(encoding="utf-8"))
    preprocessing = payload.get("preprocessing")
    if not isinstance(preprocessing, Mapping):
        raise ValueError("frozen preprocessing artifact has no preprocessing object")
    for block in SUPPORTED_BLOCKS:
        entry = preprocessing.get(block)
        if not isinstance(entry, Mapping):
            raise ValueError(f"frozen preprocessing artifact has no {block} entry")
        names = list(entry.get("feature_names", []))
        arrays: dict[str, np.ndarray] = {}
        for key in ("median", "mean", "scale"):
            values = entry.get(key)
            if not isinstance(values, list) or len(values) != len(names):
                raise ValueError(f"frozen {block} preprocessing {key} length mismatch")
            try:
                arrays[key] = np.asarray(values, dtype=np.float64)
            except (TypeError, ValueError) as exc:
                raise ValueError(f"frozen {block} preprocessing {key} must be numeric: {exc}") from exc
            if not np.isfinite(arrays[key]).all():
                raise ValueError(f"frozen {block} preprocessing {key} contains non-finite values")
        if np.any(arrays["scale"] == 0.0):
            raise ValueError(f"frozen {block} preprocessing scale contains zero")
        if "fitted on training rows only" not in str(entry.get("scaler", "")):
            raise ValueError(f"frozen {block} preprocessing is not documented as training-only")
    return {
        block: {
            "feature_names": list(preprocessing[block]["feature_names"]),
            "median": np.asarray(preprocessing[block]["median"], dtype=np.float64),
            "mean": np.asarray(preprocessing[block]["mean"], dtype=np.float64),
            "scale": np.asarray(preprocessing[block]["scale"], dtype=np.float64),
            "source": str(FROZEN_PREPROCESSING_PATH),
            "transform": str(preprocessing[block].get("scaler", "")),
            "imputer": str(preprocessing[block].get("imputer", "")),
            "n_train_rows": preprocessing[block].get("n_train_rows"),
        }
        for block in SUPPORTED_BLOCKS
    }


def resolve_preprocessing(block: str, preprocessing: Optional[Mapping[str, object]] = None) -> dict:
    if block not in SUPPORTED_BLOCKS:
        raise ValueError(f"unsupported preprocessing block {block}")
    if preprocessing is None:
        return load_frozen_preprocessing()[block]
    if not isinstance(preprocessing, Mapping) or block not in preprocessing:
        raise ValueError(f"preprocessing mapping has no {block} entry")
    entry = preprocessing[block]
    if not isinstance(entry, Mapping):
        raise ValueError(f"preprocessing[{block}] must be a mapping")
    names = list(entry.get("feature_names", []))
    arrays = {}
    for key in ("median", "mean", "scale"):
        values = entry.get(key)
        if not isinstance(values, Sequence) or isinstance(values, (str, bytes)):
            raise ValueError(f"preprocessing[{block}][{key}] must be a sequence")
        try:
            arrays[key] = np.asarray(values, dtype=np.float64)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"preprocessing[{block}][{key}] must be numeric: {exc}") from exc
        if len(arrays[key]) != len(names):
            raise ValueError(f"preprocessing[{block}][{key}] length mismatch")
        if not np.isfinite(arrays[key]).all():
            raise ValueError(f"preprocessing[{block}][{key}] contains non-finite values")
    if np.any(arrays["scale"] == 0.0):
        raise ValueError(f"preprocessing[{block}][scale] contains zero")
    return {
        "feature_names": names,
        "median": arrays["median"],
        "mean": arrays["mean"],
        "scale": arrays["scale"],
        "source": str(entry.get("source", "caller-supplied frozen preprocessing")),
        "transform": str(entry.get("transform", "training-fitted median imputation and ddof=0 standardisation")),
        "imputer": str(entry.get("imputer", "training-fitted median imputation")),
        "n_train_rows": entry.get("n_train_rows"),
    }


def _checked_array(values: object, feature_names: Sequence[str], block: str) -> np.ndarray:
    try:
        array = np.asarray(values, dtype=np.float64)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{block} preprocessing input must be numeric: {exc}") from exc
    if array.ndim != 2:
        raise ValueError(f"{block} preprocessing input must be two-dimensional")
    if array.shape[1] != len(feature_names):
        raise ValueError(f"{block} preprocessing feature width mismatch")
    if np.isinf(array).any():
        raise ValueError(f"{block} preprocessing input contains infinite values")
    return array


def apply_preprocessing(
    values: object,
    feature_names: Sequence[str],
    block: str,
    preprocessing: Optional[Mapping[str, object]] = None,
    *,
    allow_attack_generated_nan: bool = False,
) -> np.ndarray:
    entry = resolve_preprocessing(block, preprocessing)
    if list(feature_names) != entry["feature_names"]:
        raise ValueError(f"{block} feature order does not match frozen preprocessing feature order")
    array = _checked_array(values, feature_names, block)
    if np.isnan(array).any() and not allow_attack_generated_nan:
        raise ValueError(
            f"{block} preprocessing input contains NaN values; attack-generated missingness must opt in explicitly"
        )
    filled = np.where(np.isnan(array), entry["median"], array)
    standardized = ((filled - entry["mean"]) / entry["scale"]).astype(np.float32)
    if not np.isfinite(standardized).all():
        raise ValueError(f"{block} preprocessing output contains non-finite values")
    return standardized


def invert_preprocessing(
    values: object,
    feature_names: Sequence[str],
    block: str,
    preprocessing: Optional[Mapping[str, object]] = None,
) -> np.ndarray:
    entry = resolve_preprocessing(block, preprocessing)
    if list(feature_names) != entry["feature_names"]:
        raise ValueError(f"{block} feature order does not match frozen preprocessing feature order")
    array = _checked_array(values, feature_names, block)
    return array * entry["scale"] + entry["mean"]


def roundtrip_audit(
    values: object,
    feature_names: Sequence[str],
    block: str,
    input_space: str,
    preprocessing: Optional[Mapping[str, object]] = None,
    *,
    allow_attack_generated_nan: bool = False,
) -> dict:
    if input_space not in {"raw", "model"}:
        raise ValueError("feature_space must be raw or model")
    entry = resolve_preprocessing(block, preprocessing)
    if list(feature_names) != entry["feature_names"]:
        raise ValueError(f"{block} feature order does not match frozen preprocessing feature order")
    array = _checked_array(values, feature_names, block)
    if input_space == "raw":
        standardized = apply_preprocessing(
            array,
            feature_names,
            block,
            preprocessing,
            allow_attack_generated_nan=allow_attack_generated_nan,
        )
        restored = invert_preprocessing(standardized, feature_names, block, preprocessing)
        reference = array
    else:
        restored = apply_preprocessing(invert_preprocessing(array, feature_names, block, preprocessing), feature_names, block, preprocessing)
        reference = array.astype(np.float64)
    finite = np.isfinite(reference) & np.isfinite(restored)
    absolute_error = float(np.max(np.abs(restored[finite] - reference[finite]))) if finite.any() else 0.0
    relative_error = float(np.max(np.abs(restored[finite] - reference[finite]) / np.maximum(1.0, np.abs(reference[finite])))) if finite.any() else 0.0
    return {
        "block": block,
        "input_space": input_space,
        "max_roundtrip_error": relative_error,
        "max_absolute_roundtrip_error": absolute_error,
        "roundtrip_ok": bool(relative_error <= ROUNDTRIP_REL_TOLERANCE),
        "roundtrip_tolerance": ROUNDTRIP_REL_TOLERANCE,
        "preprocessing_source": entry["source"],
        "preprocessing_transform": entry["transform"],
        "imputer": entry["imputer"],
        "n_train_rows": entry["n_train_rows"],
    }
