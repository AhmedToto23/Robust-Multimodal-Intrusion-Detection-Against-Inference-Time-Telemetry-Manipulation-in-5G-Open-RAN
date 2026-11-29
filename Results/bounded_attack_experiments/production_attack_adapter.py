from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Mapping, Optional, Sequence

import numpy as np
import pandas as pd

from attack_executors import AttackInput
from feature_semantics import validate_network_feature_coverage
from phase2b_config import MASTER_SEED
from preprocessing import apply_preprocessing, load_frozen_preprocessing
from production_data_validation import (
    MULTIMODAL_PATH,
    PROJECT_ROOT,
    RADIO_RECORDS_PATH,
    SPLIT_MANIFEST_PATH,
    normalize_scenario_label,
    parse_radio_window_id,
    validate_production_data,
    validate_radio_mapping,
)

SUPPORTED_PARTITIONS = ("train", "validation", "test")
DEFAULT_PARTITION = "test"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _read_csv(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, low_memory=False)


def _numeric_matrix(frame: pd.DataFrame, feature_names: Sequence[str], block: str) -> np.ndarray:
    missing = [name for name in feature_names if name not in frame.columns]
    if missing:
        raise KeyError(f"{block} features missing from production dataset: {missing}")
    invalid: list[str] = []
    columns: list[np.ndarray] = []
    for name in feature_names:
        try:
            parsed = pd.to_numeric(frame.loc[:, name], errors="raise")
        except (TypeError, ValueError) as exc:
            invalid.append(f"{name}: malformed numeric value ({exc})")
            columns.append(np.full(len(frame), np.nan, dtype=np.float64))
            continue
        values = parsed.to_numpy(dtype=np.float64)
        if np.isnan(values).any():
            invalid.append(f"{name}: unexpected missing value")
        if np.isinf(values).any():
            invalid.append(f"{name}: infinite value")
        columns.append(values)
    if invalid:
        raise ValueError(f"{block} production features contain invalid source values: " + "; ".join(invalid))
    return np.column_stack(columns)


def _alignment_metadata(frame: pd.DataFrame, radio_ids: Sequence[str]) -> dict:
    required = ["window_id", "scenario", "radio_scenario", "radio_window_id", "timestamp_s"]
    missing = [name for name in required if name not in frame.columns]
    if missing:
        raise KeyError(f"multimodal alignment columns missing: {missing}")
    checks = {
        "rows_positive": len(frame) > 0,
        "window_id_unique": frame["window_id"].is_unique,
        "radio_window_id_unique": frame["radio_window_id"].is_unique,
        "mapping_columns_non_null": bool(frame[required].notna().all().all()),
        "normalized_scenarios_agree": bool(
            (
                frame["scenario"].map(normalize_scenario_label)
                == frame["radio_scenario"].map(normalize_scenario_label)
            ).all()
        ),
    }
    parsed_ids: list[tuple[str, int]] = []
    prefix_agrees = True
    for value in frame["radio_window_id"].astype(str):
        try:
            parsed_ids.append(parse_radio_window_id(value))
        except ValueError:
            prefix_agrees = False
    checks["radio_window_ids_parse"] = len(parsed_ids) == len(frame) and prefix_agrees
    if checks["radio_window_ids_parse"]:
        checks["radio_prefix_agrees"] = all(
            normalize_scenario_label(scenario) == normalize_scenario_label(str(row["scenario"]))
            for (scenario, _), (_, row) in zip(parsed_ids, frame.iterrows())
        )
        checks["radio_timestamp_agrees"] = all(
            timestamp == int(row["timestamp_s"])
            for (_, timestamp), (_, row) in zip(parsed_ids, frame.iterrows())
        )
    else:
        checks["radio_prefix_agrees"] = False
        checks["radio_timestamp_agrees"] = False
    selected_ids = set(str(value) for value in radio_ids)
    checks["selected_radio_ids_present"] = selected_ids.issubset(set(frame["radio_window_id"].astype(str)))
    ok = all(checks.values())
    return {
        "ok": ok,
        "aligned_one_to_one": bool(ok and frame["window_id"].is_unique and frame["radio_window_id"].is_unique),
        "status": "VERIFIED" if ok else "UNVERIFIED",
        "checks": checks,
        "source": str(MULTIMODAL_PATH),
        "sha256": sha256_file(MULTIMODAL_PATH),
        "row_count": int(len(frame)),
        "selected_radio_id_count": int(len(radio_ids)),
        "join_rule": "one-to-one on normalized scenario and timestamp_s as implemented in multimodal_alignment_v2.py",
    }


class ProductionAttackInputBuilder:
    def __init__(self, root: Optional[Path] = None, partition: str = DEFAULT_PARTITION):
        self.root = PROJECT_ROOT if root is None else Path(root)
        if partition not in SUPPORTED_PARTITIONS:
            raise ValueError(f"partition must be one of {SUPPORTED_PARTITIONS}; split unlocking is not supported")
        self.partition = partition

    def paths(self) -> dict[str, Path]:
        return {
            "split_manifest": self.root / SPLIT_MANIFEST_PATH.relative_to(PROJECT_ROOT),
            "multimodal": self.root / MULTIMODAL_PATH.relative_to(PROJECT_ROOT),
            "radio_records": self.root / RADIO_RECORDS_PATH.relative_to(PROJECT_ROOT),
        }

    def build(self) -> AttackInput:
        validation = validate_production_data(self.root)
        validation.require_verified()
        paths = self.paths()
        manifest = _read_csv(paths["split_manifest"])
        partitions = tuple(str(value) for value in sorted(manifest["partition"].dropna().unique()))
        if set(partitions) != set(SUPPORTED_PARTITIONS):
            raise ValueError(f"split manifest partitions changed: {partitions}")
        partition_rows = manifest.loc[
            manifest["partition"] == self.partition,
            ["row_index", "sample_id", "partition"],
        ].copy()
        if partition_rows.empty:
            raise ValueError(f"partition {self.partition} has no rows")
        if not partition_rows["sample_id"].is_unique:
            raise ValueError("partition sample_id values are not unique")

        multimodal = _read_csv(paths["multimodal"])
        merged = partition_rows.merge(
            multimodal,
            left_on="sample_id",
            right_on="window_id",
            how="inner",
            validate="one_to_one",
            sort=False,
        )
        if len(merged) != len(partition_rows):
            raise ValueError("partition rows do not map one-to-one to multimodal rows")

        network_ids = [str(value) for value in merged["window_id"].tolist()]
        radio_ids = [str(value) for value in merged["radio_window_id"].tolist()]
        if len(set(network_ids)) != len(network_ids) or len(set(radio_ids)) != len(radio_ids):
            raise ValueError("selected partition contains duplicate sample IDs")
        if any(not value for value in network_ids + radio_ids):
            raise ValueError("selected partition contains empty sample IDs")

        frozen = load_frozen_preprocessing()
        validate_network_feature_coverage(frozen["network"]["feature_names"])
        network_names = list(frozen["network"]["feature_names"])
        radio_names = list(frozen["radio"]["feature_names"])
        raw_network = _numeric_matrix(merged, network_names, "network")
        raw_radio = _numeric_matrix(merged, radio_names, "radio")
        values = {
            "network": apply_preprocessing(raw_network, network_names, "network"),
            "radio": apply_preprocessing(raw_radio, radio_names, "radio"),
        }
        raw_values = {"network": raw_network.copy(), "radio": raw_radio.copy()}
        if not all(np.issubdtype(array.dtype, np.floating) for array in values.values()):
            raise TypeError("standardized production inputs must be floating point")

        radio_records = _read_csv(paths["radio_records"])
        mapping = validate_radio_mapping(radio_records, radio_ids)
        mapping.require_verified()
        alignment = _alignment_metadata(multimodal, radio_ids)
        if not alignment["ok"]:
            raise ValueError(f"production C12 alignment is unverified: {alignment['checks']}")

        return AttackInput(
            values=values,
            feature_names={block: list(entry["feature_names"]) for block, entry in frozen.items()},
            sample_ids={"network": network_ids, "radio": radio_ids},
            scenario_ids=[str(value) for value in merged["scenario"].tolist()],
            row_index=[int(value) for value in merged["row_index"].tolist()],
            paired_sample_ids=list(zip(network_ids, radio_ids)),
            radio_records=radio_records,
            radio_window_col="radio_window_id",
            radio_scenario_col="scenario",
            radio_timestamp_col="timestamp_s",
            radio_mapping_verified=True,
            radio_mapping_validation=mapping.as_dict() if hasattr(mapping, "as_dict") else {
                "status": mapping.status,
                "checks": mapping.checks,
                "errors": list(mapping.errors),
                "metadata": mapping.metadata,
                "ok": mapping.ok,
            },
            radio_scenario_ids=[str(value) for value in merged["radio_scenario"].tolist()],
            radio_row_index=[int(value) for value in merged["timestamp_s"].tolist()],
            feature_space="model",
            raw_values=raw_values,
            raw_values_source=str(paths["multimodal"]),
            alignment_metadata=alignment,
        )

    def provenance(self) -> dict:
        paths = self.paths()
        hashes = {name: sha256_file(path) for name, path in paths.items()}
        return {
            "partition": self.partition,
            "partition_lock": "LOCKED",
            "split_unlock_attempted": False,
            "master_seed": MASTER_SEED,
            "source_paths": {name: str(path) for name, path in paths.items()},
            "sha256": hashes,
            "read_only": True,
        }


def build_production_attack_input(partition: str = DEFAULT_PARTITION, root: Optional[Path] = None) -> AttackInput:
    return ProductionAttackInputBuilder(root=root, partition=partition).build()


def multimodal_features_from_raw_values(
    raw_values: Mapping[str, np.ndarray],
    *,
    allow_attack_generated_nan: bool = False,
) -> np.ndarray:
    if set(raw_values) != {"network", "radio"}:
        raise ValueError("multimodal assembly requires network and radio raw values")
    if raw_values["network"].shape[0] != raw_values["radio"].shape[0]:
        raise ValueError("network and radio raw value row counts differ")
    frozen = load_frozen_preprocessing()
    network = apply_preprocessing(
        raw_values["network"],
        frozen["network"]["feature_names"],
        "network",
        allow_attack_generated_nan=allow_attack_generated_nan,
    )
    radio = apply_preprocessing(
        raw_values["radio"],
        frozen["radio"]["feature_names"],
        "radio",
        allow_attack_generated_nan=allow_attack_generated_nan,
    )
    return np.concatenate([network, radio], axis=1).astype(np.float32, copy=False)


def multimodal_features_from_attack_result(result: object) -> np.ndarray:
    raw_values = getattr(result, "raw_values", None)
    if not isinstance(raw_values, Mapping):
        raise TypeError("attack result has no raw_values mapping")
    return multimodal_features_from_raw_values(raw_values, allow_attack_generated_nan=True)
