from __future__ import annotations

import copy
import math
from dataclasses import dataclass, field
from typing import Iterable, Mapping, Optional, Sequence

import numpy as np
import pandas as pd

from attack_rng import DESIGN_VERSION, draw_dirichlet, draw_permutation, draw_signs, make_generator, make_seed_spec, reproducible_metadata, stable_seed
from feature_semantics import (
    INTEGER_SEMANTIC_FEATURES,
    INVERSE_ROUNDING_SAFE_FEATURES,
    INVERSE_ROUNDING_UNSAFE_FEATURES,
    validate_network_feature_coverage,
)
from perturbations import (
    bounded_additive,
    bounded_missingness,
    bounded_multiplicative,
    deduplicate_radio_records,
    min_mean_max_ordering_check,
    protocol_share_normalization,
    radio_statistics_from_records,
    tcp_flag_consistency_check,
    validate_feature_order,
)
from preprocessing import apply_preprocessing, invert_preprocessing, load_frozen_preprocessing, roundtrip_audit
from production_data_validation import normalize_scenario_label, validate_attack_input_mapping
from phase2b_config import (
    DERIVED_STAT_SUFFIXES,
    MASTER_SEED,
    RADIO_DEDUP_KEY,
    RADIO_PAYLOAD_COLUMNS,
    RADIO_SORT_COLUMNS,
    RADIO_SOURCE_KPIS,
    REALIZATIONS,
    AttackConfig,
    ConstraintRegistry,
    get_config,
    load_configs,
    load_registry,
)

INTEGER_NETWORK_FEATURES = INTEGER_SEMANTIC_FEATURES
INTEGER_RADIO_KPIS = frozenset({"dlMcs", "ulMcs", "pcmax", "pucchSnr"})
PROTOCOL_SHARE_FEATURES = ("tcp_frac", "udp_frac", "icmp_frac", "other_frac")
TCP_FLAG_FEATURES = ("syn_frac", "synack_frac", "rst_frac", "fin_frac", "ackonly_frac")
FEATURE_SPACES = ("raw", "model")
MODEL_OUTPUT_FEATURE_SPACE = "standardized_zscore"
SELECTION_FRACTION = 0.5
TOLERANCE = 1e-6


@dataclass(frozen=True)
class AttackInput:
    values: Mapping[str, np.ndarray]
    feature_names: Mapping[str, Sequence[str]]
    sample_ids: Mapping[str, Sequence[str]]
    scenario_ids: Optional[Sequence[str]] = None
    row_index: Optional[Sequence[int]] = None
    paired_sample_ids: Optional[Sequence[tuple[str, str]]] = None
    radio_records: Optional[pd.DataFrame] = None
    radio_window_col: str = "radio_window_id"
    radio_scenario_col: str = "scenario"
    radio_timestamp_col: str = "timestamp_s"
    radio_mapping_verified: bool = False
    radio_mapping_validation: Optional[Mapping[str, object]] = None
    radio_scenario_ids: Optional[Sequence[str]] = None
    radio_row_index: Optional[Sequence[int]] = None
    feature_space: str = "raw"
    raw_values: Optional[Mapping[str, np.ndarray]] = None
    raw_values_source: Optional[str] = None
    alignment_metadata: Optional[Mapping[str, object]] = None


@dataclass(frozen=True)
class AttackResult:
    values: dict[str, np.ndarray]
    feature_names: dict[str, list[str]]
    sample_ids: dict[str, list[str]]
    metadata: dict
    raw_values: dict[str, np.ndarray] = field(default_factory=dict)
    feature_space: str = "raw"
    output_feature_space: str = MODEL_OUTPUT_FEATURE_SPACE
    preprocessing: dict = field(default_factory=dict)


@dataclass
class _Context:
    config: AttackConfig
    severity_id: str
    realization_id: str
    master_seed: int
    registry: ConstraintRegistry
    attack_input: AttackInput
    values: dict[str, np.ndarray]
    original_values: dict[str, np.ndarray]
    metadata: dict


EXECUTOR_MAP = {
    "C01": "_execute_c01",
    "C02": "_execute_c02",
    "C03": "_execute_c03",
    "C04": "_execute_c04",
    "C05": "_execute_c05",
    "C06": "_execute_c06",
    "C07": "_execute_c07",
    "C08": "_execute_c08",
    "C09": "_execute_c09",
    "C10": "_execute_c10",
    "C11": "_execute_c11",
    "C12": "_execute_c12",
}


def execute_attack(
    config_id: str,
    severity_id: str,
    realization_id: str,
    attack_input: AttackInput,
    master_seed: int = MASTER_SEED,
    configs: Optional[tuple[AttackConfig, ...]] = None,
    registry: Optional[ConstraintRegistry] = None,
    evaluation_id: Optional[str] = None,
    evaluation_metadata: Optional[Mapping[str, object]] = None,
) -> AttackResult:
    config = get_config(config_id, configs)
    registry_instance = registry if registry is not None else load_registry()
    if severity_id not in config.severity_ids:
        raise ValueError(f"unknown severity_id {severity_id} for {config_id}")
    if realization_id not in REALIZATIONS:
        raise ValueError(f"unknown realization_id {realization_id}")
    if attack_input.feature_space not in FEATURE_SPACES:
        raise ValueError(f"feature_space must be one of {FEATURE_SPACES}")
    _validate_input(config, attack_input, registry_instance)
    raw_values = _raw_values_from_input(attack_input, registry_instance)
    original_values = {block: array.copy() for block, array in raw_values.items()}
    metadata = _base_metadata(
        config,
        severity_id,
        realization_id,
        master_seed,
        attack_input,
        evaluation_id=evaluation_id,
        evaluation_metadata=evaluation_metadata,
    )
    if config.config_id == "C12":
        metadata["multimodal_alignment"] = validate_multimodal_alignment(attack_input)
    context = _Context(
        config=config,
        severity_id=severity_id,
        realization_id=realization_id,
        master_seed=master_seed,
        registry=registry_instance,
        attack_input=attack_input,
        values=raw_values,
        original_values=original_values,
        metadata=metadata,
    )
    executor = globals()[EXECUTOR_MAP[config_id]]
    transformed = {block: array.copy() for block, array in context.values.items()}
    transformed.update(executor(context))
    transformed = _repair_relationship_ordering(context, transformed)
    validation = _validate_result(context, transformed)
    metadata["raw_validation_status"] = validation
    if not validation["ok"]:
        raise ValueError(f"raw attack output validation failed for {config_id}: {validation}")
    model_values = _model_values_from_raw(attack_input, transformed)
    model_validation = _validate_model_values(context, model_values)
    metadata["model_validation_status"] = model_validation
    metadata["validation_status"] = {
        "ok": bool(validation["ok"] and model_validation["ok"]),
        "raw": validation,
        "model": model_validation,
    }
    if not model_validation["ok"]:
        raise ValueError(f"model attack output validation failed for {config_id}: {model_validation}")
    metadata["input_feature_space"] = attack_input.feature_space
    metadata["attack_domain"] = "raw"
    metadata["output_feature_space"] = MODEL_OUTPUT_FEATURE_SPACE
    metadata["raw_values_available"] = True
    metadata.pop("_modified_record_set", None)
    metadata.pop("_modified_window_ids", None)
    metadata.pop("_permitted_missing_features", None)
    return AttackResult(
        values=model_values,
        feature_names={block: list(names) for block, names in attack_input.feature_names.items()},
        sample_ids={block: list(ids) for block, ids in attack_input.sample_ids.items()},
        metadata=metadata,
        raw_values={block: array.copy() for block, array in transformed.items()},
        feature_space=attack_input.feature_space,
        output_feature_space=MODEL_OUTPUT_FEATURE_SPACE,
        preprocessing=metadata["preprocessing"],
    )


def supported_config_ids() -> tuple[str, ...]:
    return tuple(EXECUTOR_MAP)


def _semantic_integer_feature_names(registry: ConstraintRegistry, block: str, feature_names: Sequence[str]) -> list[str]:
    selected = []
    for feature in feature_names:
        info = registry.features.get(feature)
        if block == "network" and feature in INVERSE_ROUNDING_SAFE_FEATURES:
            selected.append(feature)
        elif info is not None and info.get("data_type") == "int64":
            selected.append(feature)
    return selected


def _integer_reconstruction_metadata(attack_input: AttackInput) -> dict:
    names = list(attack_input.feature_names.get("network", ()))
    semantic = [name for name in names if name in INTEGER_NETWORK_FEATURES]
    safe = [name for name in names if name in INVERSE_ROUNDING_SAFE_FEATURES]
    unsafe = [name for name in names if name in INVERSE_ROUNDING_UNSAFE_FEATURES]
    source = "caller_supplied_exact_raw_values" if attack_input.raw_values is not None else "inverse_standardization"
    return {
        "source": source,
        "raw_values_source": attack_input.raw_values_source,
        "integer_semantic_features": semantic,
        "inverse_rounding_safe_features": safe,
        "inverse_rounding_unsafe_features": unsafe,
        "inverse_rounding_applied": attack_input.raw_values is None,
        "status": "VERIFIED" if attack_input.raw_values is not None else ("VERIFIED_WITH_LIMITATIONS" if unsafe else "VERIFIED"),
        "rationale": (
            "Exact raw feature values were supplied by the production adapter; no inverse rounding was performed."
            if attack_input.raw_values is not None
            else "Standardized values were inverted; only integer features with unambiguous production scales were rounded."
        ),
    }


def _raw_values_from_input(attack_input: AttackInput, registry: ConstraintRegistry) -> dict[str, np.ndarray]:
    if attack_input.raw_values is not None:
        return {
            block: np.asarray(values, dtype=float).copy()
            for block, values in attack_input.raw_values.items()
        }
    raw_values = {}
    for block, values in attack_input.values.items():
        names = attack_input.feature_names[block]
        if attack_input.feature_space == "raw":
            raw_values[block] = np.asarray(values, dtype=float).copy()
        else:
            restored = invert_preprocessing(values, names, block)
            for feature in _semantic_integer_feature_names(registry, block, names):
                column = list(names).index(feature)
                restored[:, column] = np.rint(restored[:, column])
            raw_values[block] = restored
    return raw_values


def _model_values_from_raw(attack_input: AttackInput, raw_values: Mapping[str, np.ndarray]) -> dict[str, np.ndarray]:
    return {
        block: apply_preprocessing(
            values,
            attack_input.feature_names[block],
            block,
            allow_attack_generated_nan=True,
        )
        for block, values in raw_values.items()
    }


def _validate_model_values(context: _Context, model_values: Mapping[str, np.ndarray]) -> dict:
    checks = {
        "blocks_preserved": set(model_values) == set(context.attack_input.values),
        "shapes_preserved": all(model_values[block].shape == array.shape for block, array in context.attack_input.values.items()),
        "dtype_is_checkpoint_float32": all(model_values[block].dtype == np.float32 for block in model_values),
        "finite_standardized_values": all(bool(np.isfinite(model_values[block]).all()) for block in model_values),
    }
    roundtrips = {}
    for block, values in model_values.items():
        audit = roundtrip_audit(values, context.attack_input.feature_names[block], block, "model")
        roundtrips[block] = audit
        checks[f"{block}_model_roundtrip"] = audit["roundtrip_ok"]
    checks["ok"] = all(value for value in checks.values() if isinstance(value, bool))
    return {"checks": checks, "roundtrips": roundtrips, "ok": checks["ok"]}


def _base_metadata(
    config: AttackConfig,
    severity_id: str,
    realization_id: str,
    master_seed: int,
    attack_input: AttackInput,
    evaluation_id: Optional[str] = None,
    evaluation_metadata: Optional[Mapping[str, object]] = None,
) -> dict:
    attack_execution_id = f"{config.config_id}__{severity_id}__{realization_id}__{master_seed}"
    return {
        "design_version": DESIGN_VERSION,
        "execution_id": evaluation_id or attack_execution_id,
        "attack_execution_id": attack_execution_id,
        "evaluation_id": evaluation_id or attack_execution_id,
        "evaluation_metadata": copy.deepcopy(dict(evaluation_metadata or {})),
        "master_seed": master_seed,
        "configuration": config.as_dict(),
        "config_id": config.config_id,
        "family": config.family,
        "family_label": config.family_label,
        "severity_id": severity_id,
        "severity_value": config.severity_value(severity_id),
        "realization_id": realization_id,
        "modality": config.modality,
        "target_block": config.target_block,
        "sample_count": {block: int(np.asarray(array).shape[0]) for block, array in attack_input.values.items()},
        "rng_streams": {},
        "primitive_records": [],
        "modified_feature_names": [],
        "modified_record_count": 0,
        "requested_perturbation_fraction": None,
        "realized_perturbation_fraction": None,
        "perturbation_fractions": {},
        "bound_source_records": {},
        "bound_source_summary": "training-only empirical ranges and flag-only checks are not physical limits",
        "validation_status": {},
        "support_notes": [],
        "input_immutability": "inputs copied before attack generation",
        "input_feature_space": attack_input.feature_space,
        "attack_domain": "raw",
        "output_feature_space": MODEL_OUTPUT_FEATURE_SPACE,
        "integer_reconstruction": _integer_reconstruction_metadata(attack_input),
        "alignment_metadata": copy.deepcopy(dict(attack_input.alignment_metadata or {})),
        "preprocessing": {
            block: {
                "source": entry["source"],
                "transform": entry["transform"],
                "imputer": entry["imputer"],
                "n_train_rows": entry["n_train_rows"],
                "feature_count": len(entry["feature_names"]),
            }
            for block, entry in load_frozen_preprocessing().items()
            if block in attack_input.values
        },
        "raw_values_available": False,
        "_modified_window_ids": [],
        "_permitted_missing_features": {block: [] for block in attack_input.values},
    }


def _scenario_from_window_id(value: object) -> str:
    text = str(value)
    return text.rsplit("@", 1)[0] if "@" in text else ""


def _timestamp_from_window_id(value: object) -> Optional[float]:
    text = str(value)
    if "@" not in text:
        return None
    suffix = text.rsplit("@", 1)[1]
    try:
        return float(suffix)
    except ValueError:
        return None


def _relative_order_matches(scenarios: Sequence[str], network_order: Sequence[float], radio_order: Sequence[float]) -> bool:
    groups: dict[str, list[tuple[float, float]]] = {}
    for scenario, network_value, radio_value in zip(scenarios, network_order, radio_order):
        groups.setdefault(normalize_scenario_label(scenario), []).append((float(network_value), float(radio_value)))
    for pairs in groups.values():
        if len({pair[0] for pair in pairs}) != len(pairs):
            return False
        if len({pair[1] for pair in pairs}) != len(pairs):
            return False
        ordered = sorted(pairs, key=lambda pair: pair[0])
        if any(right[1] <= left[1] for left, right in zip(ordered, ordered[1:])):
            return False
    return True


def _radio_mapping_evidence(attack_input: AttackInput, radio_ids: Sequence[str]) -> tuple[dict[str, str], dict[str, float], list[str]]:
    records = attack_input.radio_records
    if records is None or not isinstance(records, pd.DataFrame):
        return {}, {}, ["radio_records_missing"]
    required = {attack_input.radio_window_col, attack_input.radio_scenario_col, attack_input.radio_timestamp_col}
    missing = sorted(required - set(records.columns))
    if missing:
        return {}, {}, [f"radio_records_missing_columns:{','.join(missing)}"]
    grouped = records.groupby(attack_input.radio_window_col, dropna=False, sort=False)
    scenarios: dict[str, str] = {}
    order: dict[str, float] = {}
    errors: list[str] = []
    for window_id in radio_ids:
        if window_id not in grouped.groups:
            errors.append(f"radio_window_missing:{window_id}")
            continue
        subset = grouped.get_group(window_id)
        scenario_values = {str(value) for value in subset[attack_input.radio_scenario_col].dropna().tolist()}
        timestamp_values = set(pd.to_numeric(subset[attack_input.radio_timestamp_col], errors="coerce").dropna().astype(float).tolist())
        if len(scenario_values) != 1:
            errors.append(f"radio_scenario_ambiguous:{window_id}")
        elif len(timestamp_values) != 1:
            errors.append(f"radio_timestamp_ambiguous:{window_id}")
        else:
            scenarios[window_id] = next(iter(scenario_values))
            order[window_id] = next(iter(timestamp_values))
    return scenarios, order, errors


def validate_multimodal_alignment(attack_input: AttackInput) -> dict:
    sample_ids = attack_input.sample_ids
    checks: dict[str, bool] = {
        "unique_ids": all(len(set(ids)) == len(ids) for ids in sample_ids.values()),
        "cross_block_ids_disjoint": not (set(sample_ids.get("network", [])) & set(sample_ids.get("radio", []))),
        "positive_sample_counts": all(len(ids) > 0 for ids in sample_ids.values()),
        "multimodal_lengths_match": True,
        "paired_ids_present_when_needed": True,
        "paired_ids_match": True,
        "independent_mapping_evidence_present": True,
        "network_scenario_ids_verified": True,
        "radio_scenario_ids_verified": True,
        "network_order_ids_verified": True,
        "radio_order_ids_verified": True,
        "radio_mapping_flag_verified": True,
        "scenario_ids_agree": True,
        "within_scenario_relative_order_consistent": True,
        "ordering_metadata_present": True,
        "production_alignment_evidence_verified": True,
    }
    unverified: list[str] = []
    not_applicable: list[str] = []
    evidence: dict[str, object] = {}
    has_both = {"network", "radio"}.issubset(sample_ids)
    checks["multimodal_alignment_applicable"] = has_both
    if not has_both:
        not_applicable.extend(["paired_ids", "scenario_agreement", "within_scenario_ordering"])
        checks["ok"] = all(checks.values()) and not unverified
        return {"checks": checks, "unverified": unverified, "not_applicable": not_applicable, "evidence": evidence, **checks}

    network_ids = [str(value) for value in sample_ids["network"]]
    radio_ids = [str(value) for value in sample_ids["radio"]]
    checks["multimodal_lengths_match"] = len(network_ids) == len(radio_ids)
    checks["paired_ids_present_when_needed"] = attack_input.paired_sample_ids is not None
    pairs = [tuple(str(value) for value in pair) for pair in (attack_input.paired_sample_ids or [])]
    expected_pairs = list(zip(network_ids, radio_ids)) if len(network_ids) == len(radio_ids) else []
    checks["paired_ids_match"] = len(network_ids) == len(radio_ids) and pairs == expected_pairs

    network_scenarios: list[str] = []
    network_order: list[float] = []
    if attack_input.scenario_ids is not None and len(attack_input.scenario_ids) == len(network_ids):
        network_scenarios = [str(value) for value in attack_input.scenario_ids]
        if any(not normalize_scenario_label(value) for value in network_scenarios):
            unverified.append("network_scenario_ids_empty")
            checks["network_scenario_ids_verified"] = False
    else:
        network_scenarios = [_scenario_from_window_id(value) for value in network_ids]
        if any(not value for value in network_scenarios):
            unverified.append("network_scenario_ids_undeclared")
            checks["network_scenario_ids_verified"] = False
    if attack_input.row_index is not None and len(attack_input.row_index) == len(network_ids):
        try:
            network_order = [float(value) for value in attack_input.row_index]
        except (TypeError, ValueError):
            unverified.append("network_row_index_non_numeric")
            checks["network_order_ids_verified"] = False
    else:
        derived = [_timestamp_from_window_id(value) for value in network_ids]
        if any(value is None for value in derived):
            unverified.append("network_row_index_undeclared")
            checks["network_order_ids_verified"] = False
        else:
            network_order = [float(value) for value in derived if value is not None]
    if len(network_order) != len(network_ids):
        checks["network_order_ids_verified"] = False
        network_order = []

    radio_scenarios_by_window, radio_order_by_window, radio_errors = _radio_mapping_evidence(attack_input, radio_ids)
    checks["independent_mapping_evidence_present"] = not radio_errors
    unverified.extend(radio_errors)
    checks["radio_mapping_flag_verified"] = bool(attack_input.radio_mapping_verified)
    if not checks["radio_mapping_flag_verified"]:
        unverified.append("radio_mapping_flag_unverified")
    mapping_validation = dict(attack_input.radio_mapping_validation or {})
    if mapping_validation and not mapping_validation.get("ok", True):
        unverified.append("radio_mapping_validation_unverified")
    alignment_metadata = dict(attack_input.alignment_metadata or {})
    if alignment_metadata:
        alignment_ok = bool(alignment_metadata.get("ok", False)) and bool(alignment_metadata.get("aligned_one_to_one", False))
        checks["production_alignment_evidence_verified"] = alignment_ok
        if not alignment_ok:
            unverified.append("production_alignment_evidence_unverified")

    radio_scenarios: list[str] = []
    radio_order: list[float] = []
    for window_id in radio_ids:
        radio_scenarios.append(radio_scenarios_by_window.get(window_id, ""))
        radio_order.append(radio_order_by_window.get(window_id, float("nan")))
    checks["radio_scenario_ids_verified"] = all(bool(value) for value in radio_scenarios)
    checks["radio_order_ids_verified"] = bool(radio_order) and bool(np.isfinite(np.asarray(radio_order)).all())
    if attack_input.radio_scenario_ids is not None:
        if len(attack_input.radio_scenario_ids) != len(radio_ids):
            checks["radio_scenario_ids_verified"] = False
            checks["scenario_ids_agree"] = False
            unverified.append("radio_scenario_ids_length_mismatch")
        elif any(
            normalize_scenario_label(left) != normalize_scenario_label(right)
            for left, right in zip(attack_input.radio_scenario_ids, radio_scenarios)
        ):
            checks["radio_scenario_ids_verified"] = False
            checks["scenario_ids_agree"] = False
            unverified.append("radio_scenario_ids_contradict_mapping")
    if attack_input.radio_row_index is not None:
        if len(attack_input.radio_row_index) != len(radio_ids):
            checks["radio_order_ids_verified"] = False
            unverified.append("radio_row_index_length_mismatch")
        else:
            try:
                declared_order = [float(value) for value in attack_input.radio_row_index]
            except (TypeError, ValueError):
                declared_order = []
                checks["radio_order_ids_verified"] = False
                unverified.append("radio_row_index_non_numeric")
            if declared_order and any(left != right for left, right in zip(declared_order, radio_order)):
                checks["radio_order_ids_verified"] = False
                unverified.append("radio_row_index_contradicts_mapping")

    if len(network_scenarios) == len(radio_scenarios):
        checks["scenario_ids_agree"] = checks["scenario_ids_agree"] and all(
            normalize_scenario_label(left) == normalize_scenario_label(right)
            for left, right in zip(network_scenarios, radio_scenarios)
        )
    else:
        checks["scenario_ids_agree"] = False
    checks["ordering_metadata_present"] = bool(network_order) and bool(radio_order)
    checks["within_scenario_relative_order_consistent"] = (
        checks["ordering_metadata_present"]
        and checks["scenario_ids_agree"]
        and _relative_order_matches(network_scenarios, network_order, radio_order)
    )
    checks["within_scenario_order_consistent"] = checks["within_scenario_relative_order_consistent"]
    if not checks["within_scenario_relative_order_consistent"]:
        unverified.append("within_scenario_relative_order_inconsistent")
    evidence = {
        "network_scenario_source": "scenario_ids" if attack_input.scenario_ids is not None else "network_sample_id",
        "network_order_source": "row_index" if attack_input.row_index is not None else "network_sample_id_timestamp",
        "radio_scenario_source": "radio_records.scenario",
        "radio_order_source": "radio_records.timestamp_s",
        "radio_record_rows": int(len(attack_input.radio_records)) if attack_input.radio_records is not None else 0,
        "production_alignment": alignment_metadata,
        "paired_ids_supplied_only": attack_input.paired_sample_ids is not None and not checks["independent_mapping_evidence_present"],
        "scenario_counts": {
            normalize_scenario_label(value): network_scenarios.count(value) for value in set(network_scenarios)
        },
    }
    checks["ok"] = all(value for value in checks.values() if isinstance(value, bool)) and not unverified
    return {"checks": checks, "unverified": unverified, "not_applicable": not_applicable, "evidence": evidence, **checks}


def _validate_input(config: AttackConfig, attack_input: AttackInput, registry: ConstraintRegistry) -> None:
    if "network" in attack_input.feature_names:
        validate_network_feature_coverage(list(attack_input.feature_names["network"]))
    if attack_input.raw_values is not None:
        if set(attack_input.raw_values) != set(attack_input.values):
            raise ValueError("raw_values blocks must match values blocks")
        for block, array in attack_input.raw_values.items():
            if not isinstance(array, np.ndarray):
                raise TypeError(f"raw_values[{block}] must be a numpy array")
            if array.shape != attack_input.values[block].shape:
                raise ValueError(f"raw_values[{block}] shape does not match values")
            if len(attack_input.feature_names[block]) != array.shape[1]:
                raise ValueError(f"raw_values[{block}] feature width mismatch")
    for block, array in attack_input.values.items():
        if block not in attack_input.feature_names or block not in attack_input.sample_ids:
            raise ValueError(f"missing feature_names or sample_ids for block {block}")
        if not isinstance(array, np.ndarray):
            raise TypeError(f"values[{block}] must be a numpy array")
        if array.ndim != 2:
            raise ValueError(f"values[{block}] must be two-dimensional")
        if len(attack_input.sample_ids[block]) != array.shape[0]:
            raise ValueError(f"sample_ids length mismatch for block {block}")
        if len(set(attack_input.sample_ids[block])) != array.shape[0]:
            raise ValueError(f"duplicate sample IDs in block {block}")
        validate_feature_order(attack_input.feature_names[block], registry.feature_order[block])
        frozen = load_frozen_preprocessing()
        if block not in frozen:
            raise ValueError(f"block {block} has no frozen preprocessing evidence")
        if list(frozen[block]["feature_names"]) != list(registry.feature_order[block]):
            raise ValueError(f"frozen preprocessing feature order disagrees with registry for {block}")
    if config.config_id == "C12":
        if "network" not in attack_input.values or "radio" not in attack_input.values:
            raise ValueError("joint attack requires network and radio blocks")
        alignment = validate_multimodal_alignment(attack_input)
        if not alignment["ok"]:
            raise ValueError(
                "C12 multimodal alignment validation failed: "
                f"checks={alignment['checks']}, unverified={alignment['unverified']}"
            )
    elif config.target_block not in attack_input.values:
        raise ValueError(f"target block {config.target_block} not present in attack input")
    if config.config_id in {"C07", "C08", "C10", "C12"}:
        _require_radio_mapping(attack_input, required_timestamp=config.config_id == "C12")
    if config.config_id in {"C11", "C12"}:
        _require_order_metadata(attack_input, config.config_id)


def _require_radio_mapping(attack_input: AttackInput, required_timestamp: bool) -> None:
    if not attack_input.radio_mapping_verified:
        raise ValueError("radio report-to-window mapping is not verified")
    records = attack_input.radio_records
    if records is None or not isinstance(records, pd.DataFrame):
        raise ValueError("radio report-level records are required")
    required = {attack_input.radio_window_col, attack_input.radio_scenario_col}
    if required_timestamp:
        required.add(attack_input.radio_timestamp_col)
    missing = required - set(records.columns)
    if missing:
        raise KeyError(f"radio records missing mapping columns: {sorted(missing)}")
    window_ids = set(records[attack_input.radio_window_col].dropna().astype(str))
    target_ids = attack_input.sample_ids.get("radio", [])
    missing_ids = [str(value) for value in target_ids if str(value) not in window_ids]
    if missing_ids:
        raise ValueError(f"radio records lack {len(missing_ids)} target window IDs")
    mapping = validate_attack_input_mapping(
        records,
        target_ids,
        window_col=attack_input.radio_window_col,
        scenario_col=attack_input.radio_scenario_col,
        timestamp_col=attack_input.radio_timestamp_col,
    )
    mapping.require_verified()
    context_mapping = getattr(attack_input, "radio_mapping_validation", None)
    if context_mapping is not None and not dict(context_mapping).get("ok", True):
        raise ValueError("production data validation reported an unverified radio mapping")


def _require_order_metadata(attack_input: AttackInput, config_id: str) -> None:
    if attack_input.scenario_ids is None or attack_input.row_index is None:
        raise ValueError(f"{config_id} requires scenario_ids and row_index for temporal ordering")
    if len(attack_input.scenario_ids) != len(attack_input.row_index):
        raise ValueError("scenario_ids and row_index length mismatch")
    if len(set(attack_input.row_index)) != len(attack_input.row_index):
        raise ValueError("duplicate row_index values are invalid for drift ordering")


def _rng(
    context: _Context,
    namespace: str,
    block: Optional[str] = None,
    *,
    kpi: Optional[str] = None,
    purpose: Optional[str] = None,
) -> np.random.Generator:
    target_block = block or context.config.target_block
    modality = "multimodal" if target_block == "both" else target_block
    spec = make_seed_spec(
        master_seed=context.master_seed,
        family=context.config.family,
        config_id=context.config.config_id,
        severity_id=context.severity_id,
        realization_id=context.realization_id,
        modality=modality,
        target_block=target_block,
        stream_namespace=namespace,
    )
    base_key = f"{namespace}__{target_block}"
    base_metadata = reproducible_metadata(spec)
    context.metadata["rng_streams"].setdefault(base_key, base_metadata)
    if kpi is None and purpose is None:
        return make_generator(spec)
    label = purpose or namespace
    child_seed = stable_seed(base_metadata["stable_seed"], "domain_separated_stream", label, "block", target_block, "kpi", kpi or "none")
    child_generator = np.random.default_rng(child_seed)
    child_key = f"{base_key}__{label}" + (f"__kpi_{kpi}" if kpi else "")
    child_metadata = copy.deepcopy(base_metadata)
    child_metadata.update(
        {
            "derivation": "domain_separated_child_of_frozen_stream",
            "purpose": label,
            "kpi": kpi,
            "child_seed": child_seed,
            "parent_stream": base_key,
        }
    )
    context.metadata["rng_streams"].setdefault(child_key, child_metadata)
    return child_generator


def _feature_indices(context: _Context, block: str, features: Iterable[str]) -> list[int]:
    names = list(context.attack_input.feature_names[block])
    indices = []
    for feature in features:
        if feature not in names:
            raise KeyError(f"feature {feature} missing from block {block}")
        indices.append(names.index(feature))
    return indices


def _select_indices(rng: np.random.Generator, n: int, count: int) -> list[int]:
    if count < 1 or count > n:
        raise ValueError(f"invalid selection count {count} for {n} candidates")
    return sorted(int(value) for value in draw_permutation(rng, n)[:count])


def _selection_count(n: int, fraction: float = SELECTION_FRACTION) -> int:
    return max(1, int(math.ceil(fraction * n)))


def _bounds(
    context: _Context,
    features: Sequence[str],
    mode: str,
) -> tuple[np.ndarray, np.ndarray]:
    lower = []
    upper = []
    for feature in features:
        if mode == "empirical":
            bounds = context.registry.empirical_bounds(feature)
            source = "training empirical min/max; not a physical limit"
        elif mode == "radio_intersection":
            bounds = context.registry.radio_intersection_bounds(feature)
            source = "intersection of flag-only check and training empirical range; not a physical limit"
        elif mode == "radio_flag":
            bounds = context.registry.flag_bounds(feature)
            source = "flag-only plausibility check; not a physical limit"
        else:
            raise ValueError(f"unsupported bound mode {mode}")
        lower.append(bounds[0])
        upper.append(bounds[1])
        context.metadata["bound_source_records"][feature] = {
            "source": source,
            "confidence_class": context.registry.confidence(feature),
            "lower": bounds[0],
            "upper": bounds[1],
            "physical_limit": False,
        }
    return np.asarray(lower, dtype=float), np.asarray(upper, dtype=float)


def _radio_flag_stat_bounds(context: _Context, feature: str) -> tuple[float, float]:
    lower, upper = context.registry.flag_bounds(feature)
    if feature.endswith("_std"):
        return 0.0, max(0.0, upper - lower)
    return lower, upper


def _merge_primitive(
    context: _Context,
    record: dict,
    requested: Optional[float] = None,
    realized: Optional[float] = None,
    fraction_scope: Optional[str] = None,
) -> None:
    context.metadata["primitive_records"].append(record)
    names = set(context.metadata["modified_feature_names"])
    names.update(record.get("selected_features", []))
    context.metadata["modified_feature_names"] = sorted(names)
    records = set(context.metadata.get("_modified_record_set", []))
    records.update(str(value) for value in record.get("modified_records", []))
    records.update(str(value) for value in context.metadata.get("_modified_window_ids", []))
    context.metadata["_modified_record_set"] = sorted(records)
    context.metadata["modified_record_count"] = len(records)
    if record.get("operation") != "relationship_ordering_projection":
        for block, features in record.get("permitted_missing_features", {}).items():
            allowed = set(context.metadata["_permitted_missing_features"].get(block, []))
            allowed.update(str(feature) for feature in features)
            context.metadata["_permitted_missing_features"][block] = sorted(allowed)
    if fraction_scope is not None:
        context.metadata["perturbation_fractions"][fraction_scope] = {
            "requested": requested,
            "realized": realized,
        }
        if context.metadata["requested_perturbation_fraction"] is None:
            context.metadata["requested_perturbation_fraction"] = requested
            context.metadata["realized_perturbation_fraction"] = realized


def _semantic_integer_features(context: _Context, block: str, features: Iterable[str]) -> list[str]:
    result = []
    for feature in features:
        info = context.registry.features.get(feature)
        if feature in INTEGER_NETWORK_FEATURES or (info is not None and info.get("data_type") == "int64"):
            result.append(feature)
    return result


def _target_radio_records(context: _Context) -> pd.DataFrame:
    records = context.attack_input.radio_records
    if records is None or not isinstance(records, pd.DataFrame):
        raise ValueError("radio report-level records are required")
    target_ids = [str(value) for value in context.attack_input.sample_ids["radio"]]
    target_set = set(target_ids)
    window_values = records[context.attack_input.radio_window_col].astype(str)
    selected_before_dedup = records[window_values.isin(target_set)].copy().reset_index(drop=True)
    found = set(window_values[window_values.isin(target_set)].tolist())
    missing = [value for value in target_ids if value not in found]
    if missing:
        raise ValueError(f"radio records lack {len(missing)} target window IDs")
    production_key_available = set(RADIO_DEDUP_KEY).issubset(selected_before_dedup.columns)
    if production_key_available:
        selected, dedup_report = deduplicate_radio_records(
            selected_before_dedup,
            key_columns=RADIO_DEDUP_KEY,
            sort_columns=RADIO_SORT_COLUMNS,
            payload_columns=RADIO_PAYLOAD_COLUMNS,
        )
        dedup_report["source_order_equivalent"] = True
    else:
        selected = selected_before_dedup
        dedup_report = {
            "operation": "deduplicate_radio_records",
            "source_order_equivalent": False,
            "applied": False,
            "reason": "source duplicate key unavailable; deduplication is not claimed for this input",
            "required_source_key": list(RADIO_DEDUP_KEY),
            "missing_source_key": sorted(set(RADIO_DEDUP_KEY) - set(selected_before_dedup.columns)),
            "input_rows": int(len(selected_before_dedup)),
            "kept_rows": int(len(selected_before_dedup)),
            "extra_duplicate_rows": 0,
            "conflicting_groups": 0,
        }
    excluded = sorted(set(window_values.tolist()) - target_set)
    context.metadata["radio_report_filter"] = {
        "total_record_rows": int(len(records)),
        "target_window_count": len(target_set),
        "selected_record_rows": int(len(selected_before_dedup)),
        "selected_record_rows_after_dedup": int(len(selected)),
        "excluded_record_rows": int(len(records) - len(selected_before_dedup)),
        "excluded_window_count": len(excluded),
        "excluded_window_ids": excluded,
        "missing_target_window_ids": missing,
    }
    context.metadata["radio_deduplication"] = dedup_report
    context.metadata["_modified_window_ids"] = []
    return selected


def _radio_window_progress(context: _Context, records: pd.DataFrame) -> dict[str, float]:
    window_col = context.attack_input.radio_window_col
    scenario_col = context.attack_input.radio_scenario_col
    timestamp_col = context.attack_input.radio_timestamp_col
    unique = records[[window_col, scenario_col, timestamp_col]].drop_duplicates(subset=[window_col], keep="first")
    scenarios = unique[scenario_col].astype(str).tolist()
    timestamps = pd.to_numeric(unique[timestamp_col], errors="coerce").to_numpy(dtype=float)
    progress = _progress_in_scenario(scenarios, timestamps)
    return {str(window_id): float(value) for window_id, value in zip(unique[window_col].tolist(), progress)}


def _group_mask(values: np.ndarray, group_indices: Sequence[int], selected_positions: Sequence[int]) -> np.ndarray:
    mask = np.zeros(values.shape, dtype=bool)
    for position in selected_positions:
        mask[:, group_indices[position]] = True
    return mask


def _scatter_group_values(
    values: np.ndarray,
    group_indices: Sequence[int],
    argument: np.ndarray,
    default: float,
    label: str,
) -> np.ndarray:
    rows, width = values.shape
    scattered = np.full((rows, width), float(default), dtype=float)
    argument_array = np.asarray(argument, dtype=float)
    if argument_array.ndim == 1:
        if len(argument_array) != len(group_indices):
            raise ValueError(f"{label} length mismatch for group")
        for position, column in enumerate(group_indices):
            scattered[:, column] = argument_array[position]
        return scattered
    if argument_array.ndim == 2 and argument_array.shape == (rows, len(group_indices)):
        for position, column in enumerate(group_indices):
            scattered[:, column] = argument_array[:, position]
        return scattered
    raise ValueError(f"{label} must broadcast to rows by group size")


def _apply_additive_group(
    context: _Context,
    block: str,
    values: np.ndarray,
    group_indices: Sequence[int],
    selected_positions: Sequence[int],
    lower: np.ndarray,
    upper: np.ndarray,
    magnitude: np.ndarray,
    direction: Optional[np.ndarray],
    integer: bool,
    extra: dict,
) -> np.ndarray:
    mask = _group_mask(values, group_indices, selected_positions)
    lower_full = _scatter_group_values(values, group_indices, lower, 0.0, "lower")
    upper_full = _scatter_group_values(values, group_indices, upper, 1.0, "upper")
    magnitude_full = _scatter_group_values(values, group_indices, magnitude, 0.0, "magnitude")
    direction_full = None
    if direction is not None:
        direction_full = _scatter_group_values(values, group_indices, direction, 1.0, "direction")
    result = bounded_additive(
        values=values,
        mask=mask,
        lower=lower_full,
        upper=upper_full,
        magnitude=magnitude_full,
        direction=direction_full,
        integer=integer,
        feature_names=context.attack_input.feature_names[block],
        sample_ids=context.attack_input.sample_ids[block],
        record_extra=extra,
    )
    _merge_primitive(context, result.record)
    return result.values


def _apply_multiplicative_group(
    context: _Context,
    block: str,
    values: np.ndarray,
    group_indices: Sequence[int],
    selected_positions: Sequence[int],
    factor: float,
    lower: np.ndarray,
    upper: np.ndarray,
    integer: bool,
    extra: dict,
) -> np.ndarray:
    mask = _group_mask(values, group_indices, selected_positions)
    lower_full = _scatter_group_values(values, group_indices, lower, 0.0, "lower")
    upper_full = _scatter_group_values(values, group_indices, upper, 1.0, "upper")
    result = bounded_multiplicative(
        values=values,
        mask=mask,
        factor=factor,
        lower=lower_full,
        upper=upper_full,
        integer=integer,
        feature_names=context.attack_input.feature_names[block],
        sample_ids=context.attack_input.sample_ids[block],
        record_extra=extra,
    )
    _merge_primitive(context, result.record)
    return result.values


def _execute_additive_block(context: _Context, block: str, mode: str) -> dict[str, np.ndarray]:
    values = context.values[block]
    features = list(context.config.features)
    subset_rng = _rng(context, "subset", block)
    direction_rng = _rng(context, "direction", block)
    selected = _select_indices(subset_rng, len(features), _selection_count(len(features)))
    lower, upper = _bounds(context, features, mode)
    directions = draw_signs(direction_rng, len(features))
    magnitude = float(context.config.severity_value(context.severity_id)) * (upper - lower)
    out = values.copy()
    column_indices = _feature_indices(context, block, features)
    selected_set = set(selected)
    for is_integer, positions in _feature_groups(context, features).items():
        group_columns = [column_indices[position] for position in positions]
        group_features = [features[position] for position in positions]
        group_lower = np.asarray([lower[position] for position in positions], dtype=float)
        group_upper = np.asarray([upper[position] for position in positions], dtype=float)
        group_magnitude = np.asarray([magnitude[position] for position in positions], dtype=float)
        group_direction = np.asarray([directions[position] for position in positions], dtype=float)
        selected_group = [position for position, feature_position in enumerate(positions) if feature_position in selected_set]
        out = _apply_additive_group(
            context=context,
            block=block,
            values=out,
            group_indices=group_columns,
            selected_positions=selected_group,
            lower=group_lower,
            upper=group_upper,
            magnitude=group_magnitude,
            direction=np.broadcast_to(group_direction, (out.shape[0], len(positions))),
            integer=is_integer,
            extra={
                "operation_domain": context.config.config_id,
                "bound_mode": mode,
                "integer_features": group_features if is_integer else [],
            },
        )
    _merge_primitive(
        context,
        {"operation": "feature_subset_selection", "selected_features": [features[index] for index in selected], "modified_records": []},
        requested=SELECTION_FRACTION,
        realized=len(selected) / len(features),
        fraction_scope=f"{block}_feature_subset",
    )
    return {block: out}


def _feature_groups(context: _Context, features: Sequence[str]) -> dict[bool, list[int]]:
    groups = {False: [], True: []}
    for index, feature in enumerate(features):
        integer = _requires_integer(context.config.config_id, feature, context.registry)
        groups[integer].append(index)
    return {key: value for key, value in groups.items() if value}


def _requires_integer(config_id: str, feature: str, registry: Optional[ConstraintRegistry] = None) -> bool:
    if feature in INTEGER_NETWORK_FEATURES:
        return True
    if registry is not None and registry.features.get(feature, {}).get("data_type") == "int64":
        return True
    return False


def _execute_c01(context: _Context) -> dict[str, np.ndarray]:
    return _execute_additive_block(context, "network", "empirical")


def _execute_c02(context: _Context) -> dict[str, np.ndarray]:
    return _execute_additive_block(context, "radio", "radio_intersection")


def _execute_multiplicative_block(context: _Context, block: str, mode: str) -> dict[str, np.ndarray]:
    values = context.values[block]
    features = list(context.config.features)
    subset_rng = _rng(context, "subset", block)
    selected = _select_indices(subset_rng, len(features), _selection_count(len(features)))
    lower, upper = _bounds(context, features, mode)
    factor = float(context.config.severity_value(context.severity_id))
    out = values.copy()
    column_indices = _feature_indices(context, block, features)
    selected_set = set(selected)
    for is_integer, positions in _feature_groups(context, features).items():
        group_columns = [column_indices[position] for position in positions]
        group_features = [features[position] for position in positions]
        group_lower = np.asarray([lower[position] for position in positions], dtype=float)
        group_upper = np.asarray([upper[position] for position in positions], dtype=float)
        selected_group = [position for position, feature_position in enumerate(positions) if feature_position in selected_set]
        out = _apply_multiplicative_group(
            context=context,
            block=block,
            values=out,
            group_indices=group_columns,
            selected_positions=selected_group,
            factor=factor,
            lower=group_lower,
            upper=group_upper,
            integer=is_integer,
            extra={
                "operation_domain": context.config.config_id,
                "bound_mode": mode,
                "integer_features": group_features if is_integer else [],
            },
        )
    _merge_primitive(
        context,
        {"operation": "feature_subset_selection", "selected_features": [features[index] for index in selected], "modified_records": []},
        requested=SELECTION_FRACTION,
        realized=len(selected) / len(features),
        fraction_scope=f"{block}_feature_subset",
    )
    return {block: out}


def _execute_c03(context: _Context) -> dict[str, np.ndarray]:
    return _execute_multiplicative_block(context, "network", "empirical")


def _execute_c04(context: _Context) -> dict[str, np.ndarray]:
    return _execute_multiplicative_block(context, "radio", "radio_intersection")


def _execute_c05(context: _Context) -> dict[str, np.ndarray]:
    block = "network"
    values = context.values[block]
    names = list(context.attack_input.feature_names[block])
    indices = _feature_indices(context, block, PROTOCOL_SHARE_FEATURES)
    concentration = float(context.config.severity_value(context.severity_id))
    rng = _rng(context, "value", block)
    result = protocol_share_normalization(
        shares=values[:, indices],
        rng=rng,
        weight=0.5,
        concentration=[concentration] * len(PROTOCOL_SHARE_FEATURES),
        feature_names=list(PROTOCOL_SHARE_FEATURES),
        sample_ids=context.attack_input.sample_ids[block],
        record_extra={"operation_domain": "C05", "bound_sources": ["H", "A"]},
    )
    out = values.copy()
    out[:, indices] = result.values
    _merge_primitive(context, result.record, requested=concentration, realized=1.0, fraction_scope="target_shares")
    context.metadata["support_notes"].append("C05 normalizes the four targeted shares to one while gtp_frac is unchanged; global five-share consistency is a frozen-design conflict and is not enforced.")
    return {block: out}


def _execute_c06(context: _Context) -> dict[str, np.ndarray]:
    block = "network"
    values = context.values[block]
    names = list(context.attack_input.feature_names[block])
    flag_indices = _feature_indices(context, block, TCP_FLAG_FEATURES)
    tcp_index = names.index("tcp_frac")
    cap = float(context.config.severity_value(context.severity_id))
    rng = _rng(context, "value", block)
    draws = draw_dirichlet(rng, [4.0] * len(TCP_FLAG_FEATURES), size=values.shape[0])
    tcp = values[:, tcp_index].astype(float)
    proposed = cap * tcp[:, None] * draws
    current = values[:, flag_indices].astype(float)
    result = bounded_additive(
        values=current,
        mask=np.ones(current.shape, dtype=bool),
        lower=0.0,
        upper=tcp[:, None],
        magnitude=proposed - current,
        direction=None,
        feature_names=list(TCP_FLAG_FEATURES),
        sample_ids=context.attack_input.sample_ids[block],
        record_extra={"operation_domain": "C06", "bound_sources": ["H", "A"], "cap_fraction": cap},
    )
    out = values.copy()
    out[:, flag_indices] = result.values
    _merge_primitive(context, result.record, requested=cap, realized=1.0, fraction_scope="tcp_flag_cap")
    return {block: out}


def _execute_report_additive(
    context: _Context,
    kpi: str,
    magnitude: float,
    integer: bool,
    eligible: np.ndarray,
    rng_subset: np.random.Generator,
    rng_direction: np.random.Generator,
) -> tuple[pd.DataFrame, dict]:
    records = context.attack_input.radio_records.copy()
    values = pd.to_numeric(records[kpi], errors="coerce").to_numpy(dtype=float, copy=True)
    candidates = np.flatnonzero(eligible)
    count = _selection_count(len(candidates)) if len(candidates) else 0
    selected = candidates[_select_indices(rng_subset, len(candidates), count)] if count else np.array([], dtype=int)
    mask = np.zeros(len(values), dtype=bool)
    mask[selected] = True
    context.metadata.setdefault("_modified_window_ids", []).extend(
        records.iloc[selected][context.attack_input.radio_window_col].astype(str).tolist()
    )
    lower, upper = context.registry.flag_bounds(_registry_feature_for_kpi(context, kpi))
    direction = int(draw_signs(rng_direction, 1)[0])
    result = bounded_additive(
        values=values,
        mask=mask,
        lower=lower,
        upper=upper,
        magnitude=float(magnitude),
        direction=direction,
        integer=integer,
        sample_ids=[f"{context.attack_input.radio_window_col}:{row_index}" for row_index in range(len(values))],
        record_extra={"operation_domain": context.config.config_id, "source_kpi": kpi, "bound_mode": "radio_flag"},
    )
    records[kpi] = result.values
    context.metadata["bound_source_records"][kpi] = {
        "source": "flag-only plausibility check; not a physical limit",
        "confidence_class": context.registry.confidence(_registry_feature_for_kpi(context, kpi)),
        "lower": lower,
        "upper": upper,
        "physical_limit": False,
    }
    _merge_primitive(
        context,
        result.record,
        requested=SELECTION_FRACTION,
        realized=(len(selected) / len(candidates)) if len(candidates) else 0.0,
        fraction_scope=f"report_rows_{kpi}",
    )
    return records, result.record


def _registry_feature_for_kpi(context: _Context, kpi: str) -> str:
    candidate = f"{kpi}_mean"
    if candidate in context.registry.features:
        return candidate
    raise KeyError(f"no registry entry for source KPI {kpi}")


def _recompute_radio_block(context: _Context, records: pd.DataFrame, kpis: Sequence[str]) -> dict[str, np.ndarray]:
    values = context.values["radio"].copy()
    names = list(context.attack_input.feature_names["radio"])
    sample_ids = context.attack_input.sample_ids["radio"]
    for kpi in kpis:
        saturation = context.registry.saturation_code if kpi == "puschSnr" else None
        stats, report = radio_statistics_from_records(
            records=records,
            value_col=kpi,
            window_col=context.attack_input.radio_window_col,
            valid_mask=None,
            saturation_code=saturation,
            std_ddof=0,
            deduplicate=False,
        )
        context.metadata["primitive_records"].append(report)
        indexed = stats.set_index(context.attack_input.radio_window_col)
        for suffix in DERIVED_STAT_SUFFIXES:
            feature = f"{kpi}_{suffix}"
            if feature not in names:
                raise KeyError(f"target statistic {feature} missing from radio feature order")
            column_index = names.index(feature)
            stat_column = f"{kpi}_{suffix}"
            recomputed = np.asarray(
                [
                    indexed.at[window_id, stat_column] if window_id in indexed.index else indexed.at[str(window_id), stat_column] if str(window_id) in indexed.index else np.nan
                    for window_id in sample_ids
                ],
                dtype=float,
            )
            lower, upper = _radio_flag_stat_bounds(context, feature)
            clipped = np.clip(recomputed, lower, upper)
            finite_mask = np.isfinite(clipped)
            missing_mask = ~finite_mask
            current = values[:, column_index].astype(float, copy=True)
            finite_result = bounded_additive(
                values=current,
                mask=finite_mask,
                lower=lower,
                upper=upper,
                magnitude=np.where(finite_mask, clipped - np.nan_to_num(current), 0.0),
                direction=None,
                sample_ids=sample_ids,
                record_extra={
                    "operation_domain": context.config.config_id,
                    "source_kpi": kpi,
                    "statistic": suffix,
                    "std_ddof": 0,
                    "selected_features": [feature],
                },
            )
            missing_result = bounded_missingness(
                values=finite_result.values,
                mask=missing_mask,
                missing_value=np.nan,
                sample_ids=sample_ids,
                record_extra={
                    "operation_domain": context.config.config_id,
                    "source_kpi": kpi,
                    "statistic": suffix,
                    "introduced_by_recompute": True,
                    "selected_features": [feature],
                    "permitted_missing_features": {"radio": [feature]},
                },
            )
            values[:, column_index] = missing_result.values
            _merge_primitive(context, finite_result.record)
            _merge_primitive(context, missing_result.record)
            context.metadata["bound_source_records"][feature] = {
                "source": "flag-only source range with algebraic statistic bounds; not a physical limit",
                "confidence_class": context.registry.confidence(feature),
                "lower": lower,
                "upper": upper,
                "physical_limit": False,
                "std_ddof": 0,
            }
    return {"radio": values}


def _all_zero_window_mask(records: pd.DataFrame, kpi: str, window_col: str) -> np.ndarray:
    zeros = records.groupby(window_col)[kpi].transform(lambda series: bool((series.fillna(0) == 0).all()))
    return zeros.to_numpy(dtype=bool)


def _execute_c07(context: _Context) -> dict[str, np.ndarray]:
    records = _target_radio_records(context)
    magnitude = float(context.config.severity_value(context.severity_id))
    for kpi in context.config.source_kpis:
        eligible = pd.to_numeric(records[kpi], errors="coerce").notna().to_numpy(dtype=bool, copy=True)
        if kpi == "ulMcs":
            eligible = eligible & ~_all_zero_window_mask(records, kpi, context.attack_input.radio_window_col)
        rng_subset = _rng(context, "subset", "radio", kpi=kpi, purpose="report_row_subset")
        rng_direction = _rng(context, "direction", "radio", kpi=kpi, purpose="perturbation_direction")
        records, _ = _execute_report_additive(context, kpi, magnitude, kpi in INTEGER_RADIO_KPIS, eligible, rng_subset, rng_direction)
    return _recompute_radio_block(context, records, context.config.source_kpis)


def _execute_c08(context: _Context) -> dict[str, np.ndarray]:
    records = _target_radio_records(context)
    severity = context.config.severity_value(context.severity_id)
    for kpi in context.config.source_kpis:
        eligible = pd.to_numeric(records[kpi], errors="coerce").notna().to_numpy(dtype=bool, copy=True)
        if kpi == "puschSnr":
            eligible = eligible & (records[kpi].to_numpy() != context.registry.saturation_code)
        rng_subset = _rng(context, "subset", "radio", kpi=kpi, purpose="report_row_subset")
        rng_direction = _rng(context, "direction", "radio", kpi=kpi, purpose="perturbation_direction")
        records, _ = _execute_report_additive(
            context,
            kpi,
            float(severity[kpi]),
            kpi in INTEGER_RADIO_KPIS,
            eligible,
            rng_subset,
            rng_direction,
        )
    return _recompute_radio_block(context, records, context.config.source_kpis)


def _execute_c09(context: _Context) -> dict[str, np.ndarray]:
    block = "network"
    values = context.values[block]
    names = list(context.attack_input.feature_names[block])
    fraction = float(context.config.severity_value(context.severity_id))
    count = int(math.ceil(fraction * len(names)))
    rng = _rng(context, "subset", block)
    selected = _select_indices(rng, len(names), count)
    mask = np.zeros(values.shape, dtype=bool)
    mask[:, selected] = True
    pre_existing = int(np.isnan(values[:, selected]).sum())
    integer_selected = _semantic_integer_features(context, block, [names[index] for index in selected])
    result = bounded_missingness(
        values=values,
        mask=mask,
        missing_value=np.nan,
        feature_names=names,
        sample_ids=context.attack_input.sample_ids[block],
        record_extra={
            "operation_domain": "C09",
            "pre_existing_missing_cells": pre_existing,
            "introduced_missing_cells": int((~np.isnan(values[:, selected])).sum()),
            "integer_to_float_promotion": bool(integer_selected),
            "integer_valued_features": integer_selected,
            "permitted_missing_features": {block: [names[index] for index in selected]},
        },
    )
    _merge_primitive(context, result.record, requested=fraction, realized=count / len(names), fraction_scope="network_missing_features")
    return {block: result.values}


def _execute_c10(context: _Context) -> dict[str, np.ndarray]:
    records = _target_radio_records(context)
    count = int(context.config.severity_value(context.severity_id))
    rng = _rng(context, "subset", "radio", purpose="kpi_subset")
    selected_kpis = list(_select_indices(rng, len(RADIO_SOURCE_KPIS), count))
    selected_names = [RADIO_SOURCE_KPIS[index] for index in selected_kpis]
    introduced = 0
    pre_existing = 0
    for kpi in selected_names:
        column = records[kpi]
        saturation = context.registry.saturation_code if kpi == "puschSnr" else None
        eligible = pd.to_numeric(column, errors="coerce").notna().to_numpy(dtype=bool, copy=True)
        if saturation is not None:
            eligible = eligible & (column.to_numpy() != saturation)
        pre_existing += int(np.isnan(pd.to_numeric(column, errors="coerce").to_numpy()).sum())
        introduced += int(eligible.sum())
        eligible_indices = np.flatnonzero(eligible)
        context.metadata.setdefault("_modified_window_ids", []).extend(
            records.iloc[eligible_indices][context.attack_input.radio_window_col].astype(str).tolist()
        )
        result = bounded_missingness(
            values=pd.to_numeric(column, errors="coerce").to_numpy(dtype=float, copy=True),
            mask=eligible,
            missing_value=np.nan,
            sample_ids=[f"{context.attack_input.radio_window_col}:{row_index}" for row_index in range(len(column))],
            record_extra={"operation_domain": "C10", "source_kpi": kpi, "saturation_code": saturation},
        )
        records[kpi] = result.values
        _merge_primitive(context, result.record)
    _merge_primitive(
        context,
        {"operation": "kpi_subset_selection", "selected_features": selected_names, "modified_records": [], "pre_existing_missing_cells": pre_existing, "introduced_missing_cells": introduced},
        requested=count,
        realized=count / len(RADIO_SOURCE_KPIS),
        fraction_scope="radio_missing_kpis",
    )
    return _recompute_radio_block(context, records, RADIO_SOURCE_KPIS)


def _progress_in_scenario(scenario_ids: Sequence[str], row_index: Sequence[int]) -> np.ndarray:
    scenario_values = np.asarray(list(scenario_ids), dtype=object)
    row_values = np.asarray(list(row_index), dtype=float)
    if np.any(~np.isfinite(row_values)):
        raise ValueError("non-finite row_index is invalid for drift")
    progress = np.zeros(len(row_values), dtype=float)
    for scenario in np.unique(scenario_values):
        positions = np.flatnonzero(scenario_values == scenario)
        ordered = positions[np.argsort(row_values[positions], kind="stable")]
        denominator = max(len(ordered) - 1, 1)
        progress[ordered] = np.arange(len(ordered), dtype=float) / denominator
    return progress


def _execute_c11(context: _Context) -> dict[str, np.ndarray]:
    block = "network"
    values = context.values[block]
    features = list(context.config.features)
    feature_indices = _feature_indices(context, block, features)
    subset_rng = _rng(context, "subset", block)
    direction_rng = _rng(context, "direction", block)
    selected = _select_indices(subset_rng, len(features), _selection_count(len(features)))
    lower, upper = _bounds(context, features, "empirical")
    severity = float(context.config.severity_value(context.severity_id))
    progress = _progress_in_scenario(context.attack_input.scenario_ids, context.attack_input.row_index)
    directions = draw_signs(direction_rng, len(features))
    magnitude = severity * (upper - lower) * progress[:, None]
    result_values = values.copy()
    selected_set = set(selected)
    for is_integer, positions in _feature_groups(context, features).items():
        group_columns = [feature_indices[position] for position in positions]
        group_features = [features[position] for position in positions]
        group_selected = [index for index, position in enumerate(positions) if position in selected_set]
        result_values = _apply_additive_group(
            context=context,
            block=block,
            values=result_values,
            group_indices=group_columns,
            selected_positions=group_selected,
            lower=np.asarray([lower[position] for position in positions], dtype=float),
            upper=np.asarray([upper[position] for position in positions], dtype=float),
            magnitude=magnitude[:, positions],
            direction=np.broadcast_to(directions[None, positions], (values.shape[0], len(positions))),
            integer=is_integer,
            extra={
                "operation_domain": "C11",
                "ordering_source": "row_index within scenario",
                "labels_used": False,
                "integer_features": group_features if is_integer else [],
            },
        )
    _merge_primitive(
        context,
        {
            "operation": "feature_subset_selection",
            "selected_features": [features[index] for index in selected],
            "modified_records": [],
        },
        requested=SELECTION_FRACTION,
        realized=len(selected) / len(features),
        fraction_scope="network_drift_features",
    )
    context.metadata["drift_progress"] = {"min": float(progress.min()), "max": float(progress.max()), "scope": "within_scenario_row_index"}
    return {block: result_values}


def _execute_c12(context: _Context) -> dict[str, np.ndarray]:
    severity = float(context.config.severity_value(context.severity_id))
    network_features = list(context.config.network_features)
    radio_kpis = tuple(context.config.source_kpis)
    expected_radio_features = {f"{kpi}_{suffix}" for kpi in radio_kpis for suffix in DERIVED_STAT_SUFFIXES}
    if set(context.config.radio_features) != expected_radio_features:
        raise ValueError("C12 radio feature serialization does not match source KPIs and derived suffixes")
    network_values = context.values["network"]
    network_indices = _feature_indices(context, "network", network_features)
    subset_rng = _rng(context, "subset", "network")
    direction_rng = _rng(context, "direction", "network")
    correlation_rng = _rng(context, "correlation", "radio", purpose="joint_sign_coupling")
    selected = _select_indices(subset_rng, len(network_features), _selection_count(len(network_features)))
    lower, upper = _bounds(context, network_features, "empirical")
    progress = _progress_in_scenario(context.attack_input.scenario_ids, context.attack_input.row_index)
    network_directions = draw_signs(direction_rng, len(network_features))
    magnitude = severity * (upper - lower) * progress[:, None]
    network_result_values = network_values.copy()
    selected_set = set(selected)
    for is_integer, positions in _feature_groups(context, network_features).items():
        group_columns = [network_indices[position] for position in positions]
        group_features = [network_features[position] for position in positions]
        group_selected = [index for index, position in enumerate(positions) if position in selected_set]
        network_result_values = _apply_additive_group(
            context=context,
            block="network",
            values=network_result_values,
            group_indices=group_columns,
            selected_positions=group_selected,
            lower=np.asarray([lower[position] for position in positions], dtype=float),
            upper=np.asarray([upper[position] for position in positions], dtype=float),
            magnitude=magnitude[:, positions],
            direction=np.broadcast_to(network_directions[None, positions], (network_values.shape[0], len(positions))),
            integer=is_integer,
            extra={
                "operation_domain": "C12",
                "block": "network",
                "ordering_source": "row_index within scenario",
                "labels_used": False,
                "integer_features": group_features if is_integer else [],
            },
        )
    _merge_primitive(
        context,
        {
            "operation": "feature_subset_selection",
            "selected_features": [network_features[index] for index in selected],
            "modified_records": [],
        },
        requested=SELECTION_FRACTION,
        realized=len(selected) / len(network_features),
        fraction_scope="joint_network_drift_features",
    )

    records = _target_radio_records(context)
    radio_directions = draw_signs(correlation_rng, len(radio_kpis))
    progress_by_window = _radio_window_progress(context, records)
    window_values = records[context.attack_input.radio_window_col].astype(str)
    records["_progress"] = np.asarray([progress_by_window[value] for value in window_values], dtype=float)
    context.metadata["drift_progress_records"] = {
        "scope": "unique_radio_window_timestamp_within_scenario",
        "window_count": len(progress_by_window),
        "min": float(min(progress_by_window.values())) if progress_by_window else 0.0,
        "max": float(max(progress_by_window.values())) if progress_by_window else 0.0,
    }
    for kpi_index, kpi in enumerate(radio_kpis):
        eligible = pd.to_numeric(records[kpi], errors="coerce").notna().to_numpy()
        candidates = np.flatnonzero(eligible)
        count = _selection_count(len(candidates)) if len(candidates) else 0
        subset_radio = _rng(context, "subset", "radio", kpi=kpi, purpose="joint_drift_row_subset")
        selected_rows = candidates[_select_indices(subset_radio, len(candidates), count)] if count else np.array([], dtype=int)
        mask = np.zeros(len(records), dtype=bool)
        mask[selected_rows] = True
        context.metadata.setdefault("_modified_window_ids", []).extend(
            records.iloc[selected_rows][context.attack_input.radio_window_col].astype(str).tolist()
        )
        feature = f"{kpi}_mean"
        flag_lower, flag_upper = context.registry.flag_bounds(feature)
        magnitude_rows = severity * (flag_upper - flag_lower) * records["_progress"].to_numpy(dtype=float)
        values = pd.to_numeric(records[kpi], errors="coerce").to_numpy(dtype=float, copy=True)
        result = bounded_additive(
            values=values,
            mask=mask,
            lower=flag_lower,
            upper=flag_upper,
            magnitude=magnitude_rows,
            direction=int(radio_directions[kpi_index]),
            integer=kpi in INTEGER_RADIO_KPIS,
            sample_ids=[f"{context.attack_input.radio_window_col}:{row_index}" for row_index in range(len(records))],
            record_extra={"operation_domain": "C12", "block": "radio", "source_kpi": kpi, "sign_coupled_by": "correlation stream"},
        )
        records[kpi] = result.values
        _merge_primitive(
            context,
            result.record,
            requested=SELECTION_FRACTION,
            realized=(len(selected_rows) / len(candidates)) if len(candidates) else 0.0,
            fraction_scope=f"joint_radio_drift_rows_{kpi}",
        )
    records = records.drop(columns=["_progress"])
    radio_result = _recompute_radio_block(context, records, radio_kpis)
    context.metadata["drift_progress"] = {"network_scope": "row_index within scenario", "radio_scope": "timestamp_s within scenario", "labels_used": False}
    return {"network": network_result_values, "radio": radio_result["radio"]}


def _project_ordered_triplet(values: np.ndarray, bounds: Sequence[tuple[float, float]]) -> np.ndarray:
    projected = np.clip(np.asarray(values, dtype=float), [item[0] for item in bounds], [item[1] for item in bounds])
    x, y, z = (float(value) for value in projected)
    lower_x, upper_x = bounds[0]
    lower_y, upper_y = bounds[1]
    lower_z, upper_z = bounds[2]
    if x > z:
        lower_overlap = max(lower_x, lower_z)
        upper_overlap = min(upper_x, upper_z)
        if lower_overlap <= upper_overlap:
            x = z = float(np.clip((x + z) / 2.0, lower_overlap, upper_overlap))
        else:
            x = min(x, upper_x)
            z = max(z, lower_z)
    if x > upper_y and lower_x <= upper_y <= upper_x:
        x = upper_y
    if z < lower_y and lower_z <= lower_y <= upper_z:
        z = lower_y
    lower_candidate = max(lower_y, x)
    upper_candidate = min(upper_y, z)
    if lower_candidate <= upper_candidate:
        y = float(np.clip(y, lower_candidate, upper_candidate))
    else:
        lower_all = max(lower_x, lower_y, lower_z)
        upper_all = min(upper_x, upper_y, upper_z)
        value = float(np.clip(y, lower_all, upper_all))
        x = y = z = value
    return np.array([x, y, z], dtype=float)


def _repair_bounds(context: _Context, feature: str) -> tuple[float, float]:
    record = context.metadata["bound_source_records"].get(feature)
    if record is not None and "lower" in record and "upper" in record:
        return float(record["lower"]), float(record["upper"])
    return context.registry.empirical_bounds(feature)


def _repair_relationship_ordering(context: _Context, transformed: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    triples_by_block = {
        "network": [("min_len", "mean_len", "max_len")],
        "radio": [tuple(f"{kpi}_{suffix}" for suffix in ("min", "mean", "max")) for kpi in RADIO_SOURCE_KPIS],
    }
    modified_records = {str(value) for value in context.metadata.get("_modified_record_set", [])}
    repairs: list[dict] = []
    for block, triples in triples_by_block.items():
        if block not in transformed:
            continue
        values = transformed[block]
        names = list(context.attack_input.feature_names[block])
        sample_ids = context.attack_input.sample_ids[block]
        for triple in triples:
            if not all(name in names for name in triple):
                continue
            columns = [names.index(name) for name in triple]
            bounds = tuple(_repair_bounds(context, name) for name in triple)
            for row_index in range(values.shape[0]):
                sample_id = str(sample_ids[row_index])
                if sample_id not in modified_records:
                    continue
                before = np.asarray(values[row_index, columns], dtype=float)
                if np.any(~np.isfinite(before)):
                    continue
                after = _project_ordered_triplet(before, bounds)
                if np.allclose(before, after, rtol=0.0, atol=TOLERANCE):
                    continue
                values[row_index, columns] = after
                repairs.append(
                    {
                        "block": block,
                        "sample_id": sample_id,
                        "features": list(triple),
                        "before": before.tolist(),
                        "after": after.tolist(),
                        "reason": "restored documented min/mean/max ordering after bounded perturbation",
                        "bound_source": [context.metadata["bound_source_records"].get(name, {}).get("source", "training empirical min/max") for name in triple],
                    }
                )
    if repairs:
        record = {
            "operation": "relationship_ordering_projection",
            "selected_features": sorted({name for repair in repairs for name in repair["features"]}),
            "modified_records": sorted({repair["sample_id"] for repair in repairs}),
            "changed_count": len(repairs),
            "repairs": repairs,
        }
        _merge_primitive(context, record)
        context.metadata["support_notes"].append("documented min/mean/max ordering was restored only on records modified by the attack")
    else:
        context.metadata["support_notes"].append("no relationship repairs were required outside attacked records")
    return transformed


def _validate_result(context: _Context, transformed: dict[str, np.ndarray]) -> dict:
    frozen = load_frozen_preprocessing()
    checks = {
        "blocks_preserved": set(transformed) == set(context.attack_input.values),
        "shapes_preserved": all(transformed[block].shape == array.shape for block, array in context.attack_input.values.items()),
        "feature_order_preserved": all(
            list(context.attack_input.feature_names[block]) == list(context.registry.feature_order[block])
            and list(context.attack_input.feature_names[block]) == list(frozen[block]["feature_names"])
            for block in transformed
        ),
        "sample_ids_preserved": all(
            list(context.attack_input.sample_ids[block]) == list(ids)
            for block, ids in context.attack_input.sample_ids.items()
        ),
        "feature_space_declared": context.attack_input.feature_space in FEATURE_SPACES,
        "attack_domain_is_raw": context.metadata["attack_domain"] == "raw",
        "no_infinite_values": _check_no_infinite_values(transformed),
        "no_unpermitted_missing_values": _check_unpermitted_missing(context, transformed),
        "integer_semantics": _check_integer_semantics(context, transformed),
        "untouched_cells_preserved": _check_untouched_cells(context, transformed),
        "pusch_saturation_not_introduced": _check_pusch_saturation(context, transformed),
        "network_relationships": _check_network_relationships(context, transformed),
        "radio_stat_ordering": _check_radio_ordering(context, transformed),
    }
    roundtrips = {}
    for block, values in transformed.items():
        audit = roundtrip_audit(
            values,
            context.attack_input.feature_names[block],
            block,
            "raw",
            allow_attack_generated_nan=True,
        )
        roundtrips[block] = audit
        checks[f"{block}_raw_roundtrip"] = audit["roundtrip_ok"]
    checks["ok"] = all(value for value in checks.values() if isinstance(value, bool))
    return {"checks": checks, "roundtrips": roundtrips, "ok": checks["ok"]}


def _check_no_infinite_values(transformed: Mapping[str, np.ndarray]) -> bool:
    return all(not bool(np.isinf(array).any()) for array in transformed.values())


def _check_unpermitted_missing(context: _Context, transformed: Mapping[str, np.ndarray]) -> bool:
    allowed = context.metadata.get("_permitted_missing_features", {})
    for block, values in transformed.items():
        original = context.original_values[block]
        names = list(context.attack_input.feature_names[block])
        new_missing = np.isnan(values) & ~np.isnan(original)
        for index in np.flatnonzero(new_missing.any(axis=0)):
            if names[index] not in set(allowed.get(block, [])):
                return False
    return True


def _check_integer_semantics(context: _Context, transformed: Mapping[str, np.ndarray]) -> bool:
    for block, values in transformed.items():
        names = list(context.attack_input.feature_names[block])
        integer_names = set(_semantic_integer_features(context, block, names))
        if block == "network" and context.attack_input.raw_values is None:
            integer_names -= INVERSE_ROUNDING_UNSAFE_FEATURES
        for index, feature in enumerate(names):
            if feature not in integer_names:
                continue
            finite = values[:, index][np.isfinite(values[:, index])]
            if finite.size and np.any(np.abs(finite - np.rint(finite)) > TOLERANCE):
                return False
    return True


def _check_untouched_cells(context: _Context, transformed: Mapping[str, np.ndarray]) -> bool:
    changed_names = set(context.metadata["modified_feature_names"])
    for block, values in transformed.items():
        names = list(context.attack_input.feature_names[block])
        original = context.original_values[block]
        for index, feature in enumerate(names):
            if feature in changed_names:
                continue
            if not np.array_equal(values[:, index], original[:, index], equal_nan=True):
                return False
    return True


def _check_pusch_saturation(context: _Context, transformed: dict[str, np.ndarray]) -> bool:
    saturation = context.registry.saturation_code
    for block, values in transformed.items():
        original = context.original_values[block]
        names = list(context.attack_input.feature_names[block])
        for index, feature in enumerate(names):
            if not feature.startswith("puschSnr_"):
                continue
            introduced = (values[:, index] == saturation) & (original[:, index] != saturation)
            if np.any(introduced):
                return False
    return True


def _check_network_relationships(context: _Context, transformed: dict[str, np.ndarray]) -> bool:
    block = "network"
    if block not in transformed:
        return True
    values = transformed[block]
    names = list(context.attack_input.feature_names[block])
    if context.config.config_id == "C05":
        index_map = {name: names.index(name) for name in PROTOCOL_SHARE_FEATURES}
        shares = np.column_stack([values[:, index_map[name]] for name in PROTOCOL_SHARE_FEATURES])
        if np.any(shares < -TOLERANCE) or not np.allclose(shares.sum(axis=1), 1.0, atol=TOLERANCE):
            return False
    if context.config.config_id == "C06":
        flag_indices = [names.index(name) for name in TCP_FLAG_FEATURES]
        check = tcp_flag_consistency_check(values[:, flag_indices], values[:, [names.index("tcp_frac")]], TOLERANCE)
        if not check["ok"]:
            return False
    triples = (("min_len", "mean_len", "max_len"),)
    for lower_name, mean_name, upper_name in triples:
        if {lower_name, mean_name, upper_name}.issubset(names):
            lower_values = values[:, names.index(lower_name)]
            mean_values = values[:, names.index(mean_name)]
            upper_values = values[:, names.index(upper_name)]
            if context.config.config_id == "C09":
                valid = np.isfinite(lower_values) & np.isfinite(mean_values) & np.isfinite(upper_values)
                if np.any(lower_values[valid] > mean_values[valid] + TOLERANCE):
                    return False
                if np.any(mean_values[valid] > upper_values[valid] + TOLERANCE):
                    return False
                continue
            check = min_mean_max_ordering_check(lower_values, mean_values, upper_values, TOLERANCE)
            if not check["ok"]:
                return False
    return True


def _check_radio_ordering(context: _Context, transformed: dict[str, np.ndarray]) -> bool:
    block = "radio"
    if block not in transformed:
        return True
    values = transformed[block]
    names = list(context.attack_input.feature_names[block])
    for kpi in ("rsrq", "dlMcs", "ulMcs", "dlBler", "ulBler", "pcmax", "pucchSnr", "puschSnr"):
        triple = (f"{kpi}_min", f"{kpi}_mean", f"{kpi}_max")
        if all(name in names for name in triple):
            lower_values = values[:, names.index(triple[0])]
            mean_values = values[:, names.index(triple[1])]
            upper_values = values[:, names.index(triple[2])]
            if context.config.config_id in {"C07", "C08", "C10", "C12"}:
                valid = np.isfinite(lower_values) & np.isfinite(mean_values) & np.isfinite(upper_values)
                if np.any(lower_values[valid] > mean_values[valid] + TOLERANCE):
                    return False
                if np.any(mean_values[valid] > upper_values[valid] + TOLERANCE):
                    return False
                continue
            check = min_mean_max_ordering_check(lower_values, mean_values, upper_values, TOLERANCE)
            if not check["ok"]:
                return False
    return True
