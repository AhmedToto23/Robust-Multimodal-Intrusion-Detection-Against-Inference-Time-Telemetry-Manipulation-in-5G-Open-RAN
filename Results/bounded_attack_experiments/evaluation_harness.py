from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Mapping as MappingABC
import copy
from dataclasses import dataclass, field
import json
from pathlib import Path
from typing import Iterable, Mapping, Optional, Sequence

from attack_executors import AttackInput, AttackResult, execute_attack, validate_multimodal_alignment
from attack_rng import DESIGN_VERSION
from phase2b_config import (
    ARCHITECTURES,
    MASTER_SEED,
    MODALITIES,
    MODEL_SEEDS,
    REALIZATIONS,
    AttackConfig,
    ConstraintRegistry,
    calculate_frozen_evaluation_count,
    calculate_valid_evaluation_count,
    condition_modality,
    condition_parts,
    frozen_config_by_id,
    load_configs,
    load_registry,
)

OUTPUT_SCHEMAS = {
    "attack_metadata.csv": (
        "design_version",
        "execution_id",
        "evaluation_id",
        "attack_execution_id",
        "configuration_id",
        "family",
        "severity_id",
        "severity_value",
        "realization_id",
        "modality",
        "target_block",
        "rng_seed",
        "rng_preimage",
        "rng_stream_count",
        "rng_streams_json",
        "bound_source",
        "confidence_class",
        "bound_source_record_count",
        "bound_source_records_json",
        "requested_perturbation_fraction",
        "realized_perturbation_fraction",
        "sample_count",
        "modified_record_count",
        "modified_feature_names",
        "validation_status",
        "run_identifier",
    ),
    "evaluation_metrics.csv": (
        "design_version",
        "execution_id",
        "evaluation_id",
        "configuration_id",
        "severity_id",
        "realization_id",
        "architecture",
        "modality",
        "model_seed",
        "condition",
        "accuracy",
        "precision",
        "recall",
        "f1",
        "macro_f1",
        "roc_auc",
        "pr_auc",
        "run_identifier",
    ),
    "per_scenario_metrics.csv": (
        "design_version",
        "execution_id",
        "evaluation_id",
        "configuration_id",
        "severity_id",
        "realization_id",
        "architecture",
        "modality",
        "model_seed",
        "condition",
        "scenario",
        "sample_count",
        "accuracy",
        "precision",
        "recall",
        "f1",
        "macro_f1",
        "roc_auc",
        "pr_auc",
        "run_identifier",
    ),
    "realization_summary.csv": (
        "design_version",
        "configuration_id",
        "family",
        "severity_id",
        "realization_id",
        "rng_seed",
        "sample_count",
        "modified_record_count",
        "validation_status",
        "run_identifier",
    ),
    "execution_manifest.json": (
        "design_version",
        "master_seed",
        "architectures",
        "modalities",
        "model_seeds",
        "conditions",
        "expanded_conditions",
        "condition_source",
        "configuration_ids",
        "severities",
        "realizations",
        "case_count",
        "frozen_evaluation_count",
        "valid_evaluation_count",
        "invalid_cartesian_combinations",
        "condition_to_modality",
        "case_count_matches_valid_count",
        "created_by",
    ),
}

REQUIRED_METADATA_FIELDS = frozenset(
    {
        "design_version",
        "config_id",
        "family",
        "severity_id",
        "realization_id",
        "modality",
        "target_block",
        "rng_streams",
        "bound_source_records",
        "requested_perturbation_fraction",
        "realized_perturbation_fraction",
        "sample_count",
        "modified_record_count",
        "modified_feature_names",
        "validation_status",
        "execution_id",
        "evaluation_id",
        "attack_execution_id",
        "evaluation_metadata",
    }
)


@dataclass(frozen=True)
class HarnessConfig:
    architectures: tuple[str, ...] = ARCHITECTURES
    modalities: tuple[str, ...] = MODALITIES
    model_seeds: tuple[int, ...] = MODEL_SEEDS
    config_ids: tuple[str, ...] = tuple(f"C{index:02d}" for index in range(1, 13))
    realizations: tuple[str, ...] = REALIZATIONS
    master_seed: int = MASTER_SEED
    design_path: Optional[Path] = None
    registry_path: Optional[Path] = None

    def validate(self) -> None:
        if self.architectures != ARCHITECTURES:
            raise ValueError("architecture dimension must match frozen harness dimensions")
        if self.modalities != MODALITIES:
            raise ValueError("modality dimension must match frozen harness dimensions")
        if self.model_seeds != MODEL_SEEDS:
            raise ValueError("model seed dimension must match frozen harness dimensions")
        if self.config_ids != tuple(f"C{index:02d}" for index in range(1, 13)):
            raise ValueError("configuration dimension must be exactly C01 through C12")
        if self.realizations != REALIZATIONS:
            raise ValueError("realization dimension must match pilot R=5")
        if type(self.master_seed) is not int:
            raise ValueError("harness master_seed must be an integer")
        if self.master_seed != MASTER_SEED:
            raise ValueError("harness master seed must match the frozen harness seed")


def build_evaluation_id(
    config_id: str,
    condition: str,
    severity_id: str,
    realization_id: str,
    architecture: str,
    modality: str,
    model_seed: int,
    master_seed: int = MASTER_SEED,
) -> str:
    if type(master_seed) is not int:
        raise ValueError("master_seed must be an integer")
    parts = [
        config_id,
        condition.replace(":", "_"),
        severity_id,
        realization_id,
        architecture,
        modality,
        str(model_seed),
    ]
    if master_seed != MASTER_SEED:
        parts.append(f"testseed{master_seed}")
    return "__".join(parts)


def deterministic_json(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), default=str)


def _validate_provenance_mapping(value: object, field_name: str) -> MappingABC:
    if not isinstance(value, MappingABC):
        raise ValueError(f"attack metadata {field_name} must be a mapping")
    for key, record in value.items():
        if not isinstance(record, MappingABC):
            raise ValueError(f"attack metadata {field_name}[{key!r}] must be a mapping")
    return value


def _reject_test_only_provenance(metadata: MappingABC) -> None:
    evaluation_metadata = metadata.get("evaluation_metadata", {})
    if not isinstance(evaluation_metadata, MappingABC):
        raise ValueError("attack metadata evaluation_metadata must be a mapping")
    if "test_only_master_seed" in evaluation_metadata:
        flag = evaluation_metadata["test_only_master_seed"]
        if type(flag) is not bool:
            raise ValueError("test_only_master_seed metadata must be a boolean")
        if flag:
            raise ValueError("test-only master seed override cannot be recorded as production provenance")
    master_seed = metadata.get("master_seed")
    if type(master_seed) is int and master_seed != MASTER_SEED:
        raise ValueError("non-frozen master seed cannot be recorded as production provenance")


@dataclass(frozen=True)
class EvaluationCase:
    architecture: str
    modality: str
    model_seed: int
    condition: str
    config_id: str
    severity_id: str
    realization_id: str
    master_seed: int
    execution_id: str
    target_block: Optional[str] = None
    test_only_master_seed: bool = False

    def __post_init__(self) -> None:
        if type(self.master_seed) is not int:
            raise ValueError("master_seed must be an integer")
        if type(self.test_only_master_seed) is not bool:
            raise ValueError("test_only_master_seed must be a boolean")
        configs = frozen_config_by_id()
        if self.config_id not in configs:
            raise ValueError(f"unknown configuration {self.config_id}")
        config = configs[self.config_id]
        condition_modality, condition_block = condition_parts(self.condition)
        if condition_block == "both" and self.config_id != "C12":
            raise ValueError(f"joint condition {self.condition} is valid only for C12")
        if self.severity_id not in config.severity_ids:
            raise ValueError(f"severity {self.severity_id} is not valid for {self.config_id}")
        if self.condition not in config.model_conditions:
            raise ValueError(f"condition {self.condition} is not valid for {self.config_id}")
        if self.modality != condition_modality:
            raise ValueError(
                f"condition {self.condition} is valid only for model modality {condition_modality}, not {self.modality}"
            )
        if self.target_block is None:
            object.__setattr__(self, "target_block", condition_block)
        elif self.target_block != condition_block:
            raise ValueError(
                f"target block {self.target_block} disagrees with condition {self.condition}"
            )
        if condition_block != config.target_block:
            raise ValueError(
                f"condition target block {condition_block} disagrees with {self.config_id} target block {config.target_block}"
            )
        if self.architecture not in ARCHITECTURES:
            raise ValueError(f"unknown architecture {self.architecture}")
        if self.model_seed not in MODEL_SEEDS:
            raise ValueError(f"unknown model seed {self.model_seed}")
        if self.realization_id not in REALIZATIONS:
            raise ValueError(f"unknown realization {self.realization_id}")
        if self.test_only_master_seed and self.master_seed == MASTER_SEED:
            raise ValueError("test_only_master_seed is set but master_seed is the frozen seed")
        if self.master_seed != MASTER_SEED:
            if not self.test_only_master_seed:
                raise ValueError("non-frozen master seed requires explicit test-only override")
            if self.master_seed < 0:
                raise ValueError("test-only master seed must be a non-negative integer")
        expected = build_evaluation_id(
            self.config_id,
            self.condition,
            self.severity_id,
            self.realization_id,
            self.architecture,
            self.modality,
            self.model_seed,
            self.master_seed,
        )
        if self.execution_id != expected:
            raise ValueError(f"evaluation identifier {self.execution_id} does not match case dimensions")

    @property
    def evaluation_id(self) -> str:
        return self.execution_id

    def as_dict(self) -> dict:
        return {
            "architecture": self.architecture,
            "modality": self.modality,
            "model_seed": self.model_seed,
            "condition": self.condition,
            "config_id": self.config_id,
            "severity_id": self.severity_id,
            "realization_id": self.realization_id,
            "master_seed": self.master_seed,
            "execution_id": self.execution_id,
            "evaluation_id": self.evaluation_id,
            "target_block": self.target_block,
            "test_only_master_seed": self.test_only_master_seed,
        }


@dataclass
class EvaluationHarness:
    config: HarnessConfig = field(default_factory=HarnessConfig)
    configs: tuple[AttackConfig, ...] = field(init=False)
    registry: ConstraintRegistry = field(init=False)

    def __post_init__(self) -> None:
        self.config.validate()
        self.configs = load_configs(self.config.design_path)
        self.registry = load_registry(self.config.registry_path)
        loaded_ids = tuple(item.config_id for item in self.configs)
        if loaded_ids != self.config.config_ids:
            raise ValueError("loaded configurations do not match harness configuration")

    def _validate_production_case(self, case: EvaluationCase) -> None:
        if type(case.test_only_master_seed) is not bool or case.test_only_master_seed:
            raise ValueError("test-only master seed override cannot enter the normal execution path")
        if type(case.master_seed) is not int or case.master_seed != self.config.master_seed:
            raise ValueError("frozen production execution requires the harness master seed")

    def expand_cases(self) -> tuple[EvaluationCase, ...]:
        cases = []
        by_id = {item.config_id: item for item in self.configs}
        for config_id in self.config.config_ids:
            config = by_id[config_id]
            for condition in config.model_conditions:
                modality = condition_modality(condition)
                for severity_id in config.severity_ids:
                    for realization_id in self.config.realizations:
                        for architecture in self.config.architectures:
                            for model_seed in self.config.model_seeds:
                                execution_id = build_evaluation_id(
                                    config_id,
                                    condition,
                                    severity_id,
                                    realization_id,
                                    architecture,
                                    modality,
                                    model_seed,
                                    self.config.master_seed,
                                )
                                cases.append(
                                    EvaluationCase(
                                        architecture=architecture,
                                        modality=modality,
                                        model_seed=model_seed,
                                        condition=condition,
                                        config_id=config_id,
                                        severity_id=severity_id,
                                        realization_id=realization_id,
                                        master_seed=self.config.master_seed,
                                        execution_id=execution_id,
                                        target_block=condition_parts(condition)[1],
                                        test_only_master_seed=False,
                                    )
                                )
        return tuple(cases)

    def validate_alignment(self, attack_input: AttackInput) -> dict:
        return validate_multimodal_alignment(attack_input)

    def generate_attack(self, case: EvaluationCase, attack_input: AttackInput) -> AttackResult:
        self._validate_production_case(case)
        return execute_attack(
            config_id=case.config_id,
            severity_id=case.severity_id,
            realization_id=case.realization_id,
            attack_input=attack_input,
            master_seed=case.master_seed,
            configs=self.configs,
            registry=self.registry,
            evaluation_id=case.evaluation_id,
            evaluation_metadata=case.as_dict(),
        )

    def collect_attack_metadata(self, result: AttackResult) -> dict:
        missing = REQUIRED_METADATA_FIELDS - set(result.metadata)
        if missing:
            raise ValueError(f"attack metadata missing required fields: {sorted(missing)}")
        _reject_test_only_provenance(result.metadata)
        rng_streams = _validate_provenance_mapping(result.metadata["rng_streams"], "rng_streams")
        bound_records = _validate_provenance_mapping(result.metadata["bound_source_records"], "bound_source_records")
        if not rng_streams:
            raise ValueError("attack metadata rng_streams is empty")
        first_stream = next(iter(rng_streams.values()), {})
        first_bound = next(iter(bound_records.values()), {})
        return {
            "design_version": result.metadata["design_version"],
            "execution_id": result.metadata["execution_id"],
            "evaluation_id": result.metadata["evaluation_id"],
            "attack_execution_id": result.metadata["attack_execution_id"],
            "configuration_id": result.metadata["config_id"],
            "family": result.metadata["family"],
            "severity_id": result.metadata["severity_id"],
            "severity_value": str(result.metadata["severity_value"]),
            "realization_id": result.metadata["realization_id"],
            "modality": result.metadata["modality"],
            "target_block": result.metadata["target_block"],
            "rng_seed": first_stream.get("stable_seed"),
            "rng_preimage": first_stream.get("seed_preimage"),
            "rng_stream_count": len(rng_streams),
            "rng_streams_json": deterministic_json(rng_streams),
            "bound_source": first_bound.get("source"),
            "confidence_class": first_bound.get("confidence_class"),
            "bound_source_record_count": len(bound_records),
            "bound_source_records_json": deterministic_json(bound_records),
            "requested_perturbation_fraction": str(result.metadata["requested_perturbation_fraction"]),
            "realized_perturbation_fraction": str(result.metadata["realized_perturbation_fraction"]),
            "sample_count": str(result.metadata["sample_count"]),
            "modified_record_count": result.metadata["modified_record_count"],
            "modified_feature_names": "|".join(result.metadata["modified_feature_names"]),
            "validation_status": str(result.metadata["validation_status"]["ok"]),
            "run_identifier": result.metadata["evaluation_id"],
        }

    def collect_attack_provenance(self, result: AttackResult, case: Optional[EvaluationCase] = None) -> dict:
        _reject_test_only_provenance(result.metadata)
        _validate_provenance_mapping(result.metadata.get("rng_streams"), "rng_streams")
        _validate_provenance_mapping(result.metadata.get("bound_source_records"), "bound_source_records")
        provenance = copy.deepcopy(result.metadata)
        if case is not None:
            if case.evaluation_id != result.metadata["evaluation_id"]:
                raise ValueError("evaluation case does not match attack result")
            provenance["case"] = case.as_dict()
        provenance["provenance_complete"] = {
            "rng_streams": dict(provenance["rng_streams"]),
            "bound_source_records": dict(provenance["bound_source_records"]),
            "severity": {
                "id": provenance["severity_id"],
                "value": provenance["severity_value"],
            },
            "configuration_id": provenance["config_id"],
            "target_block": provenance["target_block"],
            "realization_id": provenance["realization_id"],
            "design_version": provenance["design_version"],
        }
        return provenance

    def execution_manifest(self) -> dict:
        cases = self.expand_cases()
        for case in cases:
            self._validate_production_case(case)
        declared_conditions = tuple(
            dict.fromkeys(condition for item in self.configs for condition in item.model_conditions)
        )
        expanded_conditions = tuple(dict.fromkeys(case.condition for case in cases))
        if set(declared_conditions) != set(expanded_conditions):
            raise ValueError("manifest conditions disagree with expanded cases")
        frozen_count = calculate_frozen_evaluation_count(
            configs=self.configs,
            architectures=self.config.architectures,
            modalities=self.config.modalities,
            model_seeds=self.config.model_seeds,
            realizations=self.config.realizations,
        )
        valid_count = calculate_valid_evaluation_count(
            configs=self.configs,
            architectures=self.config.architectures,
            model_seeds=self.config.model_seeds,
            realizations=self.config.realizations,
        )
        if len(cases) != valid_count:
            raise ValueError(
                f"case count {len(cases)} does not match frozen valid evaluation count {valid_count}"
            )
        return {
            "design_version": DESIGN_VERSION,
            "master_seed": self.config.master_seed,
            "architectures": list(self.config.architectures),
            "modalities": list(self.config.modalities),
            "model_seeds": list(self.config.model_seeds),
            "conditions": list(declared_conditions),
            "expanded_conditions": list(expanded_conditions),
            "condition_source": "AttackConfig.model_conditions",
            "configuration_ids": list(self.config.config_ids),
            "severities": {item.config_id: list(item.severity_ids) for item in self.configs},
            "realizations": list(self.config.realizations),
            "case_count": len(cases),
            "frozen_evaluation_count": frozen_count,
            "valid_evaluation_count": valid_count,
            "invalid_cartesian_combinations": frozen_count - valid_count,
            "condition_to_modality": {
                condition: condition_modality(condition) for condition in declared_conditions
            },
            "case_count_matches_valid_count": len(cases) == valid_count,
            "created_by": "evaluation_harness.scatter",
        }

    def output_schema(self, name: str) -> tuple[str, ...]:
        if name not in OUTPUT_SCHEMAS:
            raise KeyError(f"unknown output schema: {name}")
        return OUTPUT_SCHEMAS[name]


class ModelEvaluationInterface(ABC):
    @abstractmethod
    def predict_proba(self, case: EvaluationCase, features: object) -> object:
        raise NotImplementedError


class MetricAggregationInterface(ABC):
    @abstractmethod
    def aggregate(self, rows: Iterable[dict]) -> tuple[dict, ...]:
        raise NotImplementedError
