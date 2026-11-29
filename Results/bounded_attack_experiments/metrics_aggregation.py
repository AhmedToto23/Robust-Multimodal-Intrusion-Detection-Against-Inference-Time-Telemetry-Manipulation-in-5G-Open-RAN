from __future__ import annotations

from dataclasses import dataclass, field
import math
from typing import Mapping, Sequence

import numpy as np

POSITIVE_LABEL = 1
NEGATIVE_LABEL = 0
BINARY_LABELS = (NEGATIVE_LABEL, POSITIVE_LABEL)


@dataclass(frozen=True)
class PairedBatch:
    clean_sample_ids: Sequence[str]
    attacked_sample_ids: Sequence[str]
    scenario_ids: Sequence[str]
    session_ids: Sequence[str]
    labels_clean: Sequence[int]
    labels_attacked: Sequence[int]
    clean_probability: Sequence[float]
    attacked_probability: Sequence[float]
    threshold: float
    model_seed: int
    config_id: str
    severity_id: str
    realization_id: str
    architecture: str = "mlp"
    metadata: Mapping[str, object] = field(default_factory=dict)


def _safe_div(numerator: float, denominator: float) -> float | None:
    if denominator == 0:
        return None
    return float(numerator) / float(denominator)


def _difference(attacked: float | None, clean: float | None) -> float | None:
    if attacked is None or clean is None:
        return None
    return float(attacked) - float(clean)


def _as_int_tuple(values: Sequence[int], name: str) -> tuple[int, ...]:
    result = []
    for value in values:
        if type(value) is not int or value not in BINARY_LABELS:
            raise ValueError(f"{name} must contain only integer labels 0 or 1")
        result.append(value)
    return tuple(result)


def _as_float_tuple(values: Sequence[float], name: str) -> tuple[float, ...]:
    result = tuple(float(value) for value in values)
    if not all(math.isfinite(value) and 0.0 <= value <= 1.0 for value in result):
        raise ValueError(f"{name} must contain finite probabilities in [0, 1]")
    return result


def validate_paired_batch(batch: PairedBatch) -> dict:
    fields = {
        "clean_sample_ids": tuple(str(value) for value in batch.clean_sample_ids),
        "attacked_sample_ids": tuple(str(value) for value in batch.attacked_sample_ids),
        "scenario_ids": tuple(str(value) for value in batch.scenario_ids),
        "session_ids": tuple(str(value) for value in batch.session_ids),
        "labels_clean": _as_int_tuple(batch.labels_clean, "labels_clean"),
        "labels_attacked": _as_int_tuple(batch.labels_attacked, "labels_attacked"),
        "clean_probability": _as_float_tuple(batch.clean_probability, "clean_probability"),
        "attacked_probability": _as_float_tuple(batch.attacked_probability, "attacked_probability"),
    }
    lengths = {name: len(values) for name, values in fields.items()}
    if len(set(lengths.values())) != 1:
        raise ValueError(f"paired batch field lengths disagree: {lengths}")
    sample_count = lengths["clean_sample_ids"]
    if sample_count == 0:
        raise ValueError("paired batch is empty")
    if fields["clean_sample_ids"] != fields["attacked_sample_ids"]:
        raise ValueError("clean and attacked sample IDs or ordering differ")
    if len(set(fields["clean_sample_ids"])) != sample_count:
        raise ValueError("sample IDs are not unique")
    if fields["labels_clean"] != fields["labels_attacked"]:
        raise ValueError("clean and attacked labels differ")
    if not math.isfinite(float(batch.threshold)) or not 0.0 <= float(batch.threshold) <= 1.0:
        raise ValueError("threshold must be a finite probability in [0, 1]")
    return {
        "status": "VERIFIED",
        "sample_count": sample_count,
        "unique_sample_count": len(set(fields["clean_sample_ids"])),
        "sample_ids_identical_and_ordered": True,
        "labels_identical": True,
        "scenario_count": len(set(fields["scenario_ids"])),
        "session_count": len(set(fields["session_ids"])),
    }


def binary_metrics(y_true: Sequence[int], y_pred: Sequence[int]) -> dict:
    labels = _as_int_tuple(y_true, "y_true")
    predictions = _as_int_tuple(y_pred, "y_pred")
    if len(labels) != len(predictions):
        raise ValueError("y_true and y_pred lengths disagree")
    if not labels:
        raise ValueError("binary metrics require at least one observation")

    tn = sum(1 for actual, predicted in zip(labels, predictions) if actual == 0 and predicted == 0)
    fp = sum(1 for actual, predicted in zip(labels, predictions) if actual == 0 and predicted == 1)
    fn = sum(1 for actual, predicted in zip(labels, predictions) if actual == 1 and predicted == 0)
    tp = sum(1 for actual, predicted in zip(labels, predictions) if actual == 1 and predicted == 1)

    class_metrics = {}
    for label in BINARY_LABELS:
        class_tp = tp if label == 1 else tn
        class_fp = fp if label == 1 else fn
        class_fn = fn if label == 1 else fp
        precision_denominator = class_tp + class_fp
        recall_denominator = class_tp + class_fn
        f1_denominator = 2 * class_tp + class_fp + class_fn
        class_metrics[str(label)] = {
            "precision": _safe_div(class_tp, precision_denominator),
            "recall": _safe_div(class_tp, recall_denominator),
            "f1": _safe_div(2 * class_tp, f1_denominator),
            "true_positive": class_tp,
            "false_positive": class_fp,
            "false_negative": class_fn,
            "precision_denominator": precision_denominator,
            "recall_denominator": recall_denominator,
            "f1_denominator": f1_denominator,
        }

    macro_f1_values = [item["f1"] if item["f1"] is not None else 0.0 for item in class_metrics.values()]
    observed_classes = sorted(set(labels))
    missing_classes = [str(label) for label in BINARY_LABELS if label not in observed_classes]
    return {
        "confusion_matrix": {"tn": tn, "fp": fp, "fn": fn, "tp": tp},
        "denominators": {
            "accuracy": len(labels),
            "precision": class_metrics["1"]["precision_denominator"],
            "recall": class_metrics["1"]["recall_denominator"],
            "f1": class_metrics["1"]["f1_denominator"],
            "macro_f1": len(BINARY_LABELS),
            "attack_recall": class_metrics["1"]["recall_denominator"],
            "benign_fpr": tn + fp,
        },
        "accuracy": _safe_div(tn + tp, len(labels)),
        "precision": class_metrics["1"]["precision"],
        "recall": class_metrics["1"]["recall"],
        "f1": class_metrics["1"]["f1"],
        "macro_f1": float(sum(macro_f1_values) / len(macro_f1_values)),
        "attack_recall": class_metrics["1"]["recall"],
        "benign_fpr": _safe_div(fp, tn + fp),
        "class_metrics": class_metrics,
        "observed_classes": [str(label) for label in observed_classes],
        "missing_classes": missing_classes,
        "independence_note": "Window-level metrics; repeated windows from one scenario/session are not independent scenario-level observations.",
    }


def paired_sample_comparisons(batch: PairedBatch) -> dict:
    validation = validate_paired_batch(batch)
    clean_pred = [int(value >= float(batch.threshold)) for value in batch.clean_probability]
    attacked_pred = [int(value >= float(batch.threshold)) for value in batch.attacked_probability]
    rows = []
    for index, sample_id in enumerate(batch.clean_sample_ids):
        rows.append(
            {
                "sample_id": str(sample_id),
                "scenario_id": str(batch.scenario_ids[index]),
                "session_id": str(batch.session_ids[index]),
                "label": int(batch.labels_clean[index]),
                "clean_probability": float(batch.clean_probability[index]),
                "attacked_probability": float(batch.attacked_probability[index]),
                "clean_prediction": clean_pred[index],
                "attacked_prediction": attacked_pred[index],
                "prediction_changed": clean_pred[index] != attacked_pred[index],
                "probability_delta": float(batch.attacked_probability[index]) - float(batch.clean_probability[index]),
            }
        )
    return {
        "status": validation["status"],
        "sample_count": validation["sample_count"],
        "threshold": float(batch.threshold),
        "prediction_change_count": sum(row["prediction_changed"] for row in rows),
        "attack_to_benign_count": sum(row["clean_prediction"] == 1 and row["attacked_prediction"] == 0 for row in rows),
        "benign_to_attack_count": sum(row["clean_prediction"] == 0 and row["attacked_prediction"] == 1 for row in rows),
        "rows": rows,
    }


def aggregate_paired_batch(batch: PairedBatch) -> dict:
    validation = validate_paired_batch(batch)
    clean_pred = [int(value >= float(batch.threshold)) for value in batch.clean_probability]
    attacked_pred = [int(value >= float(batch.threshold)) for value in batch.attacked_probability]
    clean = binary_metrics(batch.labels_clean, clean_pred)
    attacked = binary_metrics(batch.labels_attacked, attacked_pred)
    degradation = {
        name: _difference(attacked[name], clean[name])
        for name in (
            "accuracy",
            "precision",
            "recall",
            "f1",
            "macro_f1",
            "attack_recall",
            "benign_fpr",
        )
    }
    paired = paired_sample_comparisons(batch)
    groups: dict[tuple[str, str], list[int]] = {}
    for index, (scenario, session) in enumerate(zip(batch.scenario_ids, batch.session_ids)):
        groups.setdefault((str(scenario), str(session)), []).append(index)
    per_scenario = []
    for (scenario, session), indices in sorted(groups.items()):
        group_clean = binary_metrics([batch.labels_clean[i] for i in indices], [clean_pred[i] for i in indices])
        group_attacked = binary_metrics([batch.labels_attacked[i] for i in indices], [attacked_pred[i] for i in indices])
        per_scenario.append(
            {
                "scenario_id": scenario,
                "session_id": session,
                "sample_count": len(indices),
                "clean": group_clean,
                "attacked": group_attacked,
                "degradation": {
                    name: _difference(group_attacked[name], group_clean[name])
                    for name in ("accuracy", "precision", "recall", "f1", "macro_f1", "attack_recall", "benign_fpr")
                },
                "independence_note": "Describes repeated windows inside one scenario/session; not an independent scenario-level observation.",
            }
        )
    return {
        "status": "VERIFIED WITH LIMITATIONS",
        "validation": validation,
        "case": {
            "config_id": batch.config_id,
            "severity_id": batch.severity_id,
            "realization_id": batch.realization_id,
            "architecture": batch.architecture,
            "model_seed": batch.model_seed,
        },
        "threshold": float(batch.threshold),
        "clean": clean,
        "attacked": attacked,
        "degradation_attacked_minus_clean": degradation,
        "paired_sample_comparisons": paired,
        "per_scenario_session": per_scenario,
    }


def aggregate_by_model_seed(batches: Sequence[PairedBatch]) -> dict:
    if not batches:
        raise ValueError("at least one paired batch is required")
    grouped: dict[int, list[PairedBatch]] = {}
    for batch in batches:
        validate_paired_batch(batch)
        grouped.setdefault(int(batch.model_seed), []).append(batch)
    results = []
    for model_seed, seed_batches in sorted(grouped.items()):
        clean_labels: list[int] = []
        attacked_labels: list[int] = []
        clean_pred: list[int] = []
        attacked_pred: list[int] = []
        for batch in seed_batches:
            clean_labels.extend(int(value) for value in batch.labels_clean)
            attacked_labels.extend(int(value) for value in batch.labels_attacked)
            clean_pred.extend(int(value >= float(batch.threshold)) for value in batch.clean_probability)
            attacked_pred.extend(int(value >= float(batch.threshold)) for value in batch.attacked_probability)
        results.append(
            {
                "model_seed": model_seed,
                "batch_count": len(seed_batches),
                "sample_count": len(clean_labels),
                "clean": binary_metrics(clean_labels, clean_pred),
                "attacked": binary_metrics(attacked_labels, attacked_pred),
            }
        )
    return {
        "status": "VERIFIED WITH LIMITATIONS",
        "seed_variability_note": "Model-seed summaries are distinct from scenario variability; do not pool them as independent scenario observations.",
        "per_seed": results,
    }


def cluster_bootstrap_confidence_interval(
    group_values: Mapping[str, float],
    confidence_level: float,
    n_bootstraps: int,
    seed: int,
) -> dict:
    level = float(confidence_level)
    draws = int(n_bootstraps)
    if not 0.0 < level < 1.0:
        raise ValueError("confidence_level must be between 0 and 1")
    if draws <= 0:
        raise ValueError("n_bootstraps must be positive")
    if type(seed) is not int:
        raise ValueError("seed must be an integer")
    items = [(str(key), float(value)) for key, value in group_values.items()]
    if not all(math.isfinite(value) for _, value in items):
        raise ValueError("group_values must be finite")
    if len(items) < 2:
        return {
            "status": "UNVERIFIED",
            "reason": "fewer than two independent groups",
            "group_count": len(items),
            "confidence_interval": None,
        }
    values = np.asarray([value for _, value in items], dtype=float)
    rng = np.random.default_rng(seed)
    resampled_means = np.empty(draws, dtype=float)
    for index in range(draws):
        sampled = rng.choice(values, size=values.size, replace=True)
        resampled_means[index] = float(np.mean(sampled))
    lower_percentile = (1.0 - level) * 50.0
    upper_percentile = (1.0 + level) * 50.0
    return {
        "status": "VERIFIED WITH LIMITATIONS",
        "method": "cluster_bootstrap",
        "confidence_level": level,
        "n_bootstraps": draws,
        "seed": seed,
        "group_count": len(items),
        "groups": [key for key, _ in items],
        "confidence_interval": [
            float(np.percentile(resampled_means, lower_percentile)),
            float(np.percentile(resampled_means, upper_percentile)),
        ],
        "independence_note": "Resamples scenario/session group values, not individual repeated windows.",
    }


def multiple_comparison_correction(
    p_values: Mapping[str, float],
    method: str,
    approved_methods: Sequence[str],
) -> dict:
    if method not in tuple(approved_methods):
        raise ValueError(f"correction method is not approved by the frozen analysis plan: {method}")
    items = [(str(key), float(value)) for key, value in p_values.items()]
    if not items:
        raise ValueError("p_values must not be empty")
    if not all(0.0 <= value <= 1.0 for _, value in items):
        raise ValueError("p_values must be in [0, 1]")
    count = len(items)
    if method == "bonferroni":
        adjusted = {key: min(1.0, value * count) for key, value in items}
    elif method == "holm":
        ordered = sorted(items, key=lambda item: item[1])
        running = 0.0
        adjusted_ordered = []
        for index, (key, value) in enumerate(ordered):
            running = max(running, min(1.0, (count - index) * value))
            adjusted_ordered.append((key, running))
        adjusted = dict(adjusted_ordered)
    else:
        raise ValueError(f"unsupported correction method: {method}")
    return {
        "status": "VERIFIED WITH LIMITATIONS",
        "method": method,
        "comparison_count": count,
        "adjusted_p_values": adjusted,
        "note": "Correction runs only when the method is explicitly approved by the frozen analysis plan; no hypothesis or threshold is introduced here.",
    }
