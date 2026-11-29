from __future__ import annotations

import hashlib
from dataclasses import asdict, dataclass
from numbers import Integral
from typing import Iterable, Optional

import numpy as np

DESIGN_VERSION = "phase2a.v1"

STREAM_NAMES = frozenset(
    {
        "subset",
        "value",
        "noise",
        "direction",
        "missing_mask",
        "correlation",
        "drift",
        "bound_jitter",
        "record_sampling",
    }
)

MODALITIES = frozenset({"network", "radio", "multimodal"})
TARGET_BLOCKS = frozenset({"network", "radio", "both", "none"})


@dataclass(frozen=True)
class SeedSpec:
    design_version: str
    master_seed: int
    family: str
    config_id: str
    severity_id: str
    realization_id: str
    modality: str
    target_block: str
    stream_namespace: str


def stable_seed(*parts: object) -> int:
    preimage = "|".join(_normalize(part) for part in parts)
    digest = hashlib.sha256(preimage.encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "little") % (2**32)


def seed_from_spec(spec: SeedSpec) -> int:
    return stable_seed(
        spec.design_version,
        spec.master_seed,
        "attack",
        spec.family,
        spec.config_id,
        spec.severity_id,
        spec.realization_id,
        spec.modality,
        spec.target_block,
        spec.stream_namespace,
    )


def seed_preimage(spec: SeedSpec) -> str:
    return "|".join(
        _normalize(part)
        for part in (
            spec.design_version,
            spec.master_seed,
            "attack",
            spec.family,
            spec.config_id,
            spec.severity_id,
            spec.realization_id,
            spec.modality,
            spec.target_block,
            spec.stream_namespace,
        )
    )


def make_seed_spec(
    master_seed: int,
    family: str,
    config_id: str,
    severity_id: str,
    realization_id: str,
    modality: str,
    target_block: Optional[str],
    stream_namespace: str,
    design_version: str = DESIGN_VERSION,
    model_seed: Optional[int] = None,
    architecture: Optional[str] = None,
) -> SeedSpec:
    if model_seed is not None:
        raise ValueError("attack draws must not depend on model_seed")
    if architecture is not None:
        raise ValueError("attack draws must not depend on architecture")
    if not isinstance(master_seed, int) or isinstance(master_seed, bool):
        raise TypeError("master_seed must be an integer")
    if modality not in MODALITIES:
        raise ValueError(f"unsupported modality: {modality}")
    normalized_block = "none" if target_block is None else target_block
    if normalized_block not in TARGET_BLOCKS:
        raise ValueError(f"unsupported target_block: {target_block}")
    if stream_namespace not in STREAM_NAMES:
        raise ValueError(f"unsupported stream_namespace: {stream_namespace}")
    identifiers = (family, config_id, severity_id, realization_id, stream_namespace, design_version)
    if any(not isinstance(value, str) or not value for value in identifiers):
        raise ValueError("family, config_id, severity_id, realization_id, stream_namespace, and design_version must be non-empty strings")
    return SeedSpec(
        design_version=design_version,
        master_seed=int(master_seed),
        family=family,
        config_id=config_id,
        severity_id=severity_id,
        realization_id=realization_id,
        modality=modality,
        target_block=normalized_block,
        stream_namespace=stream_namespace,
    )


def make_generator(spec: SeedSpec) -> np.random.Generator:
    return np.random.default_rng(seed_from_spec(spec))


def reproducible_metadata(spec: SeedSpec) -> dict:
    record = asdict(spec)
    record["domain"] = "attack"
    record["stable_seed"] = seed_from_spec(spec)
    record["seed_preimage"] = seed_preimage(spec)
    record["excluded_inputs"] = {
        "test_labels": False,
        "model_predictions": False,
        "model_architecture": False,
        "model_seed": False,
    }
    return record


def draw_permutation(rng: np.random.Generator, n: int) -> np.ndarray:
    if n < 0:
        raise ValueError("n must be non-negative")
    return rng.permutation(n)


def draw_signs(rng: np.random.Generator, size: int | tuple[int, ...]) -> np.ndarray:
    return rng.choice(np.array([-1, 1], dtype=np.int8), size=size)


def draw_dirichlet(rng: np.random.Generator, concentration: Iterable[float], size: Optional[int] = None) -> np.ndarray:
    alpha = np.asarray(list(concentration), dtype=float)
    if alpha.ndim != 1 or alpha.size < 2 or np.any(alpha <= 0) or not np.isfinite(alpha).all():
        raise ValueError("concentration must be a finite positive vector of length at least 2")
    return rng.dirichlet(alpha, size=size)


def draw_uniform(rng: np.random.Generator, size: int | tuple[int, ...], low: float = 0.0, high: float = 1.0) -> np.ndarray:
    if not np.isfinite(low) or not np.isfinite(high) or high <= low:
        raise ValueError("require finite low < high")
    return rng.uniform(low, high, size=size)


def _normalize(part: object) -> str:
    if part is None:
        return "null"
    if isinstance(part, bool):
        return "bool:true" if part else "bool:false"
    if isinstance(part, Integral):
        return f"int:{int(part)}"
    if isinstance(part, float):
        return f"float:{part!r}"
    return f"str:{part}"
