from __future__ import annotations

import copy
from functools import lru_cache
import json
import math
import re
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Iterable, Mapping, Optional

from attack_rng import DESIGN_VERSION

BASE_DIR = Path(__file__).resolve().parent
DESIGN_PATH = BASE_DIR / "DESIGN_SPECIFICATION.md"
REGISTRY_PATH = BASE_DIR / "feature_constraints.json"

MASTER_SEED = 20260
REALIZATIONS = tuple(f"r{index:02d}" for index in range(1, 6))
ARCHITECTURES = ("mlp", "cnn", "lstm", "gru", "resmlp", "ft_transformer")
MODALITIES = ("network", "radio", "multimodal")
MODEL_SEEDS = (101, 202, 303, 404, 505)
CONDITIONS = (
    "network:network",
    "radio:radio",
    "multimodal:network",
    "multimodal:radio",
    "multimodal:both",
)

EXPECTED_CONFIG_IDS = tuple(f"C{index:02d}" for index in range(1, 13))

EXPECTED_EVALUATIONS = {
    "C01": 2700,
    "C02": 2700,
    "C03": 3600,
    "C04": 3600,
    "C05": 2700,
    "C06": 2700,
    "C07": 2700,
    "C08": 2700,
    "C09": 2700,
    "C10": 2700,
    "C11": 2700,
    "C12": 1350,
}

EXPECTED_FAMILY_LABELS = {
    "C01": "bounded_additive",
    "C02": "bounded_additive",
    "C03": "bounded_multiplicative",
    "C04": "bounded_multiplicative",
    "C05": "protocol_share",
    "C06": "tcp_flag_consistency",
    "C07": "radio_kpi_recompute",
    "C08": "radio_kpi_recompute",
    "C09": "feature_missingness",
    "C10": "feature_missingness",
    "C11": "bounded_drift",
    "C12": "bounded_drift",
}

EXPECTED_RNG_FAMILIES = {
    "C01": "bounded_additive",
    "C02": "bounded_additive",
    "C03": "bounded_multiplicative",
    "C04": "bounded_multiplicative",
    "C05": "protocol_share",
    "C06": "tcp_flag_consistency",
    "C07": "radio_kpi_recompute",
    "C08": "radio_kpi_recompute",
    "C09": "feature_missingness",
    "C10": "feature_missingness",
    "C11": "bounded_drift",
    "C12": "bounded_drift",
}

EXPECTED_FAMILIES = EXPECTED_RNG_FAMILIES

SEVERITY_COUNTS = {
    "C01": 3,
    "C02": 3,
    "C03": 4,
    "C04": 4,
    "C05": 3,
    "C06": 3,
    "C07": 3,
    "C08": 3,
    "C09": 3,
    "C10": 3,
    "C11": 3,
    "C12": 3,
}

DERIVED_STAT_SUFFIXES = ("mean", "std", "min", "max")
RADIO_SOURCE_KPIS = ("rsrq", "dlMcs", "ulMcs", "dlBler", "ulBler", "pcmax", "pucchSnr", "puschSnr")
RADIO_DEDUP_KEY = ("scenario", "ue_id", "timestamp_ms")
RADIO_SORT_COLUMNS = ("file_row",)
RADIO_PAYLOAD_COLUMNS = (
    "rsrp", "rssi", "rsrq", "sinr", "cqi", "dlMcs", "ulMcs", "dlBler", "ulBler",
    "ri", "phr", "pcmax", "pucchSnr", "puschSnr", "dlBytes", "ulBytes",
    "rnti", "cellid", "pmi", "in_sync",
)
EXPECTED_C12_NETWORK_FEATURES = ("pkts", "bytes", "tcp_payload_mean", "udp_len_mean")
EXPECTED_C12_RADIO_KPIS = ("rsrq", "pcmax", "pucchSnr")


@dataclass(frozen=True)
class AttackConfig:
    config_id: str
    title: str
    family: str
    family_label: str
    modality: str
    target_block: str
    model_conditions: tuple[str, ...]
    severity_ids: tuple[str, ...]
    severity_values: dict
    features: tuple[str, ...]
    source_kpis: tuple[str, ...]
    derived_suffixes: tuple[str, ...]
    stream_namespaces: tuple[str, ...]
    bound_sources: tuple[str, ...]
    expected_evaluations: int
    network_features: tuple[str, ...]
    radio_features: tuple[str, ...]

    def severity_value(self, severity_id: str) -> object:
        if severity_id not in self.severity_values:
            raise ValueError(f"unknown severity_id {severity_id} for {self.config_id}")
        return self.severity_values[severity_id]

    def as_dict(self) -> dict:
        return {
            "config_id": self.config_id,
            "title": self.title,
            "family": self.family,
            "family_label": self.family_label,
            "modality": self.modality,
            "target_block": self.target_block,
            "model_conditions": list(self.model_conditions),
            "severity_ids": list(self.severity_ids),
            "severity_values": dict(self.severity_values),
            "features": list(self.features),
            "source_kpis": list(self.source_kpis),
            "derived_suffixes": list(self.derived_suffixes),
            "stream_namespaces": list(self.stream_namespaces),
            "bound_sources": list(self.bound_sources),
            "expected_evaluations": self.expected_evaluations,
            "network_features": list(self.network_features),
            "radio_features": list(self.radio_features),
        }

    @classmethod
    def from_dict(cls, payload: Mapping[str, object]) -> "AttackConfig":
        required = (
            "config_id",
            "title",
            "family",
            "family_label",
            "modality",
            "target_block",
            "model_conditions",
            "severity_ids",
            "severity_values",
            "features",
            "source_kpis",
            "derived_suffixes",
            "stream_namespaces",
            "bound_sources",
            "expected_evaluations",
            "network_features",
            "radio_features",
        )
        missing = [name for name in required if name not in payload]
        if missing:
            raise ValueError(f"serialized configuration missing fields: {missing}")
        for name in (
            "model_conditions",
            "severity_ids",
            "features",
            "source_kpis",
            "derived_suffixes",
            "stream_namespaces",
            "bound_sources",
            "network_features",
            "radio_features",
        ):
            if isinstance(payload[name], (str, bytes)):
                raise ValueError(f"serialized field {name} must be a sequence, not a string")
        restored = cls(
            config_id=str(payload["config_id"]),
            title=str(payload["title"]),
            family=str(payload["family"]),
            family_label=str(payload["family_label"]),
            modality=str(payload["modality"]),
            target_block=str(payload["target_block"]),
            model_conditions=tuple(str(value) for value in payload["model_conditions"]),
            severity_ids=tuple(str(value) for value in payload["severity_ids"]),
            severity_values=copy.deepcopy(dict(payload["severity_values"])),
            features=tuple(str(value) for value in payload["features"]),
            source_kpis=tuple(str(value) for value in payload["source_kpis"]),
            derived_suffixes=tuple(str(value) for value in payload["derived_suffixes"]),
            stream_namespaces=tuple(str(value) for value in payload["stream_namespaces"]),
            bound_sources=tuple(str(value) for value in payload["bound_sources"]),
            expected_evaluations=int(payload["expected_evaluations"]),
            network_features=tuple(str(value) for value in payload["network_features"]),
            radio_features=tuple(str(value) for value in payload["radio_features"]),
        )
        frozen = frozen_config_by_id().get(restored.config_id)
        validate_config_integrity(restored, registry=load_registry(), frozen=frozen)
        return restored


class ConstraintRegistry:
    def __init__(self, payload: dict):
        self.payload = payload
        self.features = {feature["feature_name"]: feature for feature in payload["features"]}
        self.feature_order = {
            "network": [name for name, feature in self.features.items() if feature["modality"] == "network"],
            "radio": [name for name, feature in self.features.items() if feature["modality"] == "radio"],
        }
        self.feature_order["multimodal"] = self.feature_order["network"] + self.feature_order["radio"]
        self.saturation_code = float(payload["pusch_saturation_code"])

    @classmethod
    def load(cls, path: Optional[Path] = None) -> "ConstraintRegistry":
        source = REGISTRY_PATH if path is None else path
        return cls(json.loads(source.read_text(encoding="utf-8")))

    def feature(self, name: str) -> dict:
        if name not in self.features:
            raise KeyError(f"feature not registered: {name}")
        return self.features[name]

    def assert_supported(self, names: Iterable[str], modality: Optional[str] = None) -> None:
        for name in names:
            feature = self.feature(name)
            if modality is not None and feature["modality"] != modality:
                raise ValueError(f"feature {name} belongs to {feature['modality']}, not {modality}")
            if not feature["raw_domain_perturbation_supported"]:
                raise ValueError(f"raw-domain perturbation unsupported for {name}")

    def empirical_bounds(self, name: str) -> tuple[float, float]:
        empirical = self.feature(name)["training_empirical"]
        lower = float(empirical["min"])
        upper = float(empirical["max"])
        if not math.isfinite(lower) or not math.isfinite(upper) or lower > upper:
            raise ValueError(f"invalid empirical bounds for {name}")
        return lower, upper

    def flag_bounds(self, name: str) -> tuple[float, float]:
        feature = self.feature(name)
        for statement in feature["documented_hard_constraints"]:
            match = re.search(r"flag-only plausibility check:\s*(-?\d+(?:\.\d+)?)\s*<=\s*source\s+\S+\s*<=\s*(-?\d+(?:\.\d+)?)", statement)
            if match:
                lower = float(match.group(1))
                upper = float(match.group(2))
                if not math.isfinite(lower) or not math.isfinite(upper) or lower > upper:
                    raise ValueError(f"invalid flag bounds for {name}")
                return lower, upper
        raise ValueError(f"no flag-only plausibility range registered for {name}")

    def radio_intersection_bounds(self, name: str) -> tuple[float, float]:
        flag_lower, flag_upper = self.flag_bounds(name)
        empirical_lower, empirical_upper = self.empirical_bounds(name)
        lower = max(flag_lower, empirical_lower)
        upper = min(flag_upper, empirical_upper)
        if lower > upper:
            raise ValueError(f"flag and empirical ranges do not intersect for {name}")
        return lower, upper

    def confidence(self, name: str) -> str:
        return str(self.feature(name)["constraint_confidence"])

    def report_recompute_supported(self, name: str) -> bool:
        return bool(self.feature(name)["consistent_recomputation_supported"])


def load_registry(path: Optional[Path] = None) -> ConstraintRegistry:
    return ConstraintRegistry.load(path)


def load_configs(path: Optional[Path] = None, registry: Optional[ConstraintRegistry] = None) -> tuple[AttackConfig, ...]:
    design_path = DESIGN_PATH if path is None else path
    text = design_path.read_text(encoding="utf-8")
    sections = _split_sections(text)
    if tuple(sections) != EXPECTED_CONFIG_IDS:
        raise ValueError("frozen design does not contain exactly C01 through C12")
    registry_instance = registry if registry is not None else load_registry()
    configs = tuple(_parse_config(config_id, sections[config_id], registry_instance) for config_id in EXPECTED_CONFIG_IDS)
    ids = [config.config_id for config in configs]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate configuration IDs")
    for config in configs:
        validate_config_integrity(config, registry_instance)
    return configs


def get_config(config_id: str, configs: Optional[tuple[AttackConfig, ...]] = None) -> AttackConfig:
    source = configs if configs is not None else load_configs()
    for config in source:
        if config.config_id == config_id:
            return config
    raise KeyError(f"unknown configuration {config_id}")


@lru_cache(maxsize=1)
def frozen_config_by_id() -> Mapping[str, AttackConfig]:
    return MappingProxyType({config.config_id: config for config in load_configs()})


def condition_parts(condition: str) -> tuple[str, str]:
    parts = tuple(condition.split(":"))
    if len(parts) != 2 or parts[0] not in MODALITIES or parts[1] not in ("network", "radio", "both"):
        raise ValueError(f"invalid model condition: {condition}")
    return parts[0], parts[1]


def condition_modality(condition: str) -> str:
    return condition_parts(condition)[0]


def _duplicates(values: Iterable[str]) -> tuple[str, ...]:
    seen: set[str] = set()
    duplicates: list[str] = []
    for value in values:
        if value in seen and value not in duplicates:
            duplicates.append(value)
        seen.add(value)
    return tuple(duplicates)


def validate_config_integrity(
    config: AttackConfig,
    registry: Optional[ConstraintRegistry] = None,
    frozen: Optional[AttackConfig] = None,
) -> None:
    registry_instance = registry if registry is not None else load_registry()
    errors: list[str] = []
    if config.config_id not in EXPECTED_CONFIG_IDS:
        errors.append(f"unknown configuration id {config.config_id}")
    for field_name, values in (
        ("features", config.features),
        ("network_features", config.network_features),
        ("radio_features", config.radio_features),
        ("model_conditions", config.model_conditions),
        ("severity_ids", config.severity_ids),
        ("source_kpis", config.source_kpis),
        ("derived_suffixes", config.derived_suffixes),
        ("stream_namespaces", config.stream_namespaces),
    ):
        duplicates = _duplicates(values)
        if duplicates:
            errors.append(f"duplicate {field_name}: {list(duplicates)}")

    if config.target_block not in ("network", "radio", "both"):
        errors.append(f"invalid target block {config.target_block}")
    expected_modality = "multimodal" if config.target_block == "both" else config.target_block
    if config.modality != expected_modality:
        errors.append(f"modality {config.modality} does not match target block {config.target_block}")
    if tuple(config.network_features) + tuple(config.radio_features) != tuple(config.features):
        errors.append("feature groups do not reconstruct the configured feature order exactly")
    if set(config.network_features) & set(config.radio_features):
        errors.append("network and radio feature groups overlap")

    for condition in config.model_conditions:
        condition_model, condition_block = condition_parts(condition)
        if condition_block == "both":
            if config.config_id != "C12":
                errors.append(f"joint condition {condition} is valid only for C12")
            if condition_model != "multimodal":
                errors.append(f"joint condition {condition} must use the multimodal model")
        elif condition_block != config.target_block:
            errors.append(f"condition {condition} target block disagrees with {config.target_block}")
    if config.config_id == "C12":
        if tuple(config.model_conditions) != ("multimodal:both",):
            errors.append("C12 conditions must be exactly multimodal:both")
        if tuple(config.network_features) != EXPECTED_C12_NETWORK_FEATURES:
            errors.append("C12 network feature group does not match the frozen design")
        if tuple(config.source_kpis) != EXPECTED_C12_RADIO_KPIS:
            errors.append("C12 radio KPI group does not match the frozen design")
        expected_radio_features = tuple(
            f"{kpi}_{suffix}" for kpi in EXPECTED_C12_RADIO_KPIS for suffix in DERIVED_STAT_SUFFIXES
        )
        if tuple(config.radio_features) != expected_radio_features:
            errors.append("C12 radio feature group does not match the declared KPIs and suffixes")
    elif any(condition.endswith(":both") for condition in config.model_conditions):
        errors.append(f"non-C12 configuration {config.config_id} cannot declare a joint condition")

    if len(config.severity_ids) != SEVERITY_COUNTS.get(config.config_id, -1):
        errors.append(f"severity count mismatch for {config.config_id}")
    if set(config.severity_values) != set(config.severity_ids):
        errors.append("severity_values keys do not match severity_ids")
    if config.expected_evaluations != EXPECTED_EVALUATIONS.get(config.config_id, -1):
        errors.append(f"expected evaluation count mismatch for {config.config_id}")
    if config.family_label != EXPECTED_FAMILY_LABELS.get(config.config_id):
        errors.append(f"family label mismatch for {config.config_id}")
    if config.family != EXPECTED_RNG_FAMILIES.get(config.config_id):
        errors.append(f"RNG family mismatch for {config.config_id}")
    unsupported_kpis = sorted(set(config.source_kpis) - set(RADIO_SOURCE_KPIS))
    if unsupported_kpis:
        errors.append(f"unsupported source KPIs: {unsupported_kpis}")

    try:
        registry_instance.assert_supported(config.network_features, "network")
    except (KeyError, ValueError) as exc:
        errors.append(f"invalid network feature group: {exc}")
    try:
        registry_instance.assert_supported(config.radio_features, "radio")
    except (KeyError, ValueError) as exc:
        errors.append(f"invalid radio feature group: {exc}")

    if frozen is not None and config.as_dict() != frozen.as_dict():
        changed = sorted(
            name
            for name in config.as_dict()
            if config.as_dict()[name] != frozen.as_dict()[name]
        )
        errors.append(f"serialized configuration differs from the frozen registry: {changed}")
    if errors:
        raise ValueError(f"configuration integrity validation failed for {config.config_id}: " + "; ".join(errors))


def calculate_valid_evaluation_count(
    configs: tuple[AttackConfig, ...],
    architectures: tuple[str, ...] = ARCHITECTURES,
    model_seeds: tuple[int, ...] = MODEL_SEEDS,
    realizations: tuple[str, ...] = REALIZATIONS,
) -> int:
    total = 0
    for config in configs:
        for condition in config.model_conditions:
            condition_modality(condition)
            total += len(architectures) * len(model_seeds) * len(config.severity_ids) * len(realizations)
    return total


def calculate_frozen_evaluation_count(
    configs: tuple[AttackConfig, ...],
    architectures: tuple[str, ...] = ARCHITECTURES,
    modalities: tuple[str, ...] = MODALITIES,
    model_seeds: tuple[int, ...] = MODEL_SEEDS,
    realizations: tuple[str, ...] = REALIZATIONS,
) -> int:
    total = 0
    for config in configs:
        total += (
            len(config.model_conditions)
            * len(architectures)
            * len(modalities)
            * len(model_seeds)
            * len(config.severity_ids)
            * len(realizations)
        )
    return total


def _split_sections(text: str) -> dict[str, str]:
    matches = list(re.finditer(r"^## (C\d{2}) — (.+)$", text, flags=re.MULTILINE))
    sections = {}
    for index, match in enumerate(matches):
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        sections[match.group(1)] = text[start:end]
    return sections


def _line_value(section: str, label: str) -> str:
    pattern = rf"^- {re.escape(label)}:\s*(.+)$"
    match = re.search(pattern, section, flags=re.MULTILINE)
    if not match:
        raise ValueError(f"missing frozen design line: {label}")
    return match.group(1).strip()


def _ticks(value: str) -> list[str]:
    return re.findall(r"`([^`]+)`", value)


def _parse_config(config_id: str, section: str, registry: ConstraintRegistry) -> AttackConfig:
    title = _section_title(section, config_id)
    family_label = _single_tick(_line_value(section, "Family"))
    if family_label != EXPECTED_FAMILY_LABELS[config_id]:
        raise ValueError(f"family label mismatch for {config_id}")
    stream_line = _line_value(section, "Stream identifiers")
    family = _parse_rng_family(stream_line)
    if family != EXPECTED_RNG_FAMILIES[config_id]:
        raise ValueError(f"RNG family mismatch for {config_id}")
    conditions = tuple(_ticks(_line_value(section, "Model conditions")))
    for condition in conditions:
        condition_modality(condition)
    target_block = _target_block(conditions)
    modality = "multimodal" if target_block == "both" else target_block
    severity_ids, severity_values = _parse_severities(config_id, _line_value(section, "Severity levels"))
    if len(severity_ids) != SEVERITY_COUNTS[config_id]:
        raise ValueError(f"severity count mismatch for {config_id}")
    features = _parse_features(config_id, section, registry)
    source_kpis = _parse_source_kpis(config_id, section)
    derived_suffixes = _parse_derived_suffixes(config_id, section)
    network_features = tuple(name for name in features if name in registry.feature_order["network"])
    radio_features = tuple(name for name in features if name in registry.feature_order["radio"])
    if set(network_features) | set(radio_features) != set(features):
        raise ValueError(f"unclassified features in {config_id}")
    stream_namespaces = _parse_namespaces(stream_line)
    bound_sources = tuple(re.findall(r"`([HAFE])`", _line_value(section, "Bound source")))
    expected_evaluations = int(_single_tick(_line_value(section, "Expected evaluations")).replace(",", ""))
    if expected_evaluations != EXPECTED_EVALUATIONS[config_id]:
        raise ValueError(f"evaluation count mismatch for {config_id}")
    if config_id == "C12":
        registry.assert_supported(network_features, "network")
        registry.assert_supported(radio_features, "radio")
    elif config_id == "C09":
        registry.assert_supported(features, "network")
    elif config_id in {"C07", "C08", "C10", "C12"}:
        registry.assert_supported(features, "radio")
    else:
        registry.assert_supported(features, modality)
    return AttackConfig(
        config_id=config_id,
        title=title,
        family=family,
        family_label=family_label,
        modality=modality,
        target_block=target_block,
        model_conditions=conditions,
        severity_ids=severity_ids,
        severity_values=severity_values,
        features=tuple(features),
        source_kpis=tuple(source_kpis),
        derived_suffixes=tuple(derived_suffixes),
        stream_namespaces=stream_namespaces,
        bound_sources=bound_sources,
        expected_evaluations=expected_evaluations,
        network_features=network_features,
        radio_features=radio_features,
    )


def _section_title(section: str, config_id: str) -> str:
    match = re.search(r"^## " + re.escape(config_id) + r" — (.+)$", section, flags=re.MULTILINE)
    return match.group(1).strip() if match else config_id


def _single_tick(value: str) -> str:
    ticks = _ticks(value)
    if len(ticks) != 1:
        raise ValueError(f"expected exactly one backtick value in: {value}")
    return ticks[0]


def _target_block(conditions: tuple[str, ...]) -> str:
    if "multimodal:both" in conditions:
        return "both"
    if any(condition.endswith(":network") for condition in conditions):
        return "network"
    if any(condition.endswith(":radio") for condition in conditions):
        return "radio"
    raise ValueError("cannot determine target block from model conditions")


def _parse_severities(config_id: str, value: str) -> tuple[tuple[str, ...], dict]:
    ticks = [item for item in _ticks(value) if re.match(r"^[a-z]+\d+(?:=|$)", item)]
    if config_id == "C08":
        bler_pairs = ticks[:3]
        snr_pairs = ticks[3:]
        bler = [_split_named_value(item) for item in bler_pairs]
        snr = [_split_named_value(item) for item in snr_pairs]
        ids = tuple(name for name, _ in bler)
        severity_values = {
            name: {"dlBler": value_number, "ulBler": value_number, "puschSnr": snr[index][1]}
            for index, (name, value_number) in enumerate(bler)
        }
        return ids, severity_values
    parsed = [_split_named_value(item) for item in ticks]
    ids = tuple(name for name, _ in parsed)
    severity_values = {name: number for name, number in parsed}
    return ids, severity_values


def _split_named_value(item: str) -> tuple[str, float]:
    if "=" in item:
        name, raw = item.split("=", 1)
        return name, float(raw)
    digits = re.sub(r"[^0-9]", "", item)
    if not digits:
        raise ValueError(f"cannot parse severity: {item}")
    if item.startswith("frac"):
        return item, float(int(digits)) / 100.0
    return item, float(int(digits))


def _parse_features(config_id: str, section: str, registry: ConstraintRegistry) -> list[str]:
    values: list[str] = []
    for label in ("Candidate features", "Target features", "Network features", "Radio KPIs", "Source KPIs"):
        try:
            line = _line_value(section, label)
        except ValueError:
            continue
        values.extend(_ticks(line))
    if config_id == "C09":
        values = list(registry.feature_order["network"])
    if config_id == "C07":
        values = [f"{kpi}_{suffix}" for kpi in _parse_source_kpis(config_id, section) for suffix in DERIVED_STAT_SUFFIXES]
    if config_id == "C08":
        values = [f"{kpi}_{suffix}" for kpi in _parse_source_kpis(config_id, section) for suffix in DERIVED_STAT_SUFFIXES]
    if config_id == "C10":
        values = [f"{kpi}_{suffix}" for kpi in RADIO_SOURCE_KPIS for suffix in DERIVED_STAT_SUFFIXES]
    if config_id == "C12":
        network_features = _ticks(_line_value(section, "Network features"))
        radio_kpis = _parse_source_kpis(config_id, section)
        radio_features = [f"{kpi}_{suffix}" for kpi in radio_kpis for suffix in DERIVED_STAT_SUFFIXES]
        registry.assert_supported(network_features, "network")
        registry.assert_supported(radio_features, "radio")
        values = network_features + radio_features
    return list(dict.fromkeys(values))


def _parse_source_kpis(config_id: str, section: str) -> tuple[str, ...]:
    if config_id == "C12":
        values = _ticks(_line_value(section, "Radio KPIs"))
        return tuple(value for value in values if value in RADIO_SOURCE_KPIS)
    try:
        line = _line_value(section, "Source KPIs")
    except ValueError:
        return ()
    return tuple(_ticks(line))


def _parse_derived_suffixes(config_id: str, section: str) -> tuple[str, ...]:
    if config_id not in {"C07", "C08", "C10", "C12"}:
        return ()
    try:
        line = _line_value(section, "Target derived features")
    except ValueError:
        return DERIVED_STAT_SUFFIXES
    found = tuple(value for value in _ticks(line) if value in DERIVED_STAT_SUFFIXES)
    return found if found else DERIVED_STAT_SUFFIXES


def _parse_rng_family(value: str) -> str:
    match = re.search(r"family=([^,]+)", value)
    if not match:
        raise ValueError("missing family in stream identifiers")
    return match.group(1).strip().strip("`")


def _parse_namespaces(value: str) -> tuple[str, ...]:
    match = re.search(r"stream_namespace=\{([^}]+)\}", value)
    if not match:
        raise ValueError("missing stream_namespace declaration")
    return tuple(part.strip() for part in match.group(1).split(","))
