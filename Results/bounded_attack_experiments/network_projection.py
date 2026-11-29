from __future__ import annotations

from dataclasses import replace
from typing import Mapping, Optional, Sequence

import numpy as np

from attack_executors import AttackInput
from preprocessing import load_frozen_preprocessing


NETWORK_BLOCK = "network"


def project_network_only_attack_input(
    attack_input: AttackInput,
    expected_feature_names: Optional[Sequence[str]] = None,
    expected_sample_ids: Optional[Sequence[str]] = None,
    expected_row_index: Optional[Sequence[int]] = None,
) -> tuple[AttackInput, dict]:
    if expected_feature_names is None:
        expected_feature_names = tuple(load_frozen_preprocessing()[NETWORK_BLOCK]["feature_names"])
    expected_names = tuple(str(value) for value in expected_feature_names)
    if len(expected_names) == 0 or len(set(expected_names)) != len(expected_names):
        raise ValueError("expected network feature names must be non-empty and unique")
    if NETWORK_BLOCK not in attack_input.values:
        raise KeyError("network-only projection requires a network feature block")

    actual_names = tuple(str(value) for value in attack_input.feature_names.get(NETWORK_BLOCK, ()))
    if actual_names != expected_names:
        unexpected = [name for name in actual_names if name not in expected_names]
        missing = [name for name in expected_names if name not in actual_names]
        raise ValueError(
            f"unexpected network feature order: unexpected={unexpected}, missing={missing}"
        )

    values = np.asarray(attack_input.values[NETWORK_BLOCK])
    if values.ndim != 2 or values.shape[1] != len(expected_names):
        raise ValueError(
            f"network projection input has shape {values.shape}; expected (n, {len(expected_names)})"
        )
    if not bool(np.isfinite(values).all()):
        raise ValueError("network projection input contains non-finite values")
    values = values.astype(np.float32, copy=False)

    sample_ids = tuple(str(value) for value in attack_input.sample_ids.get(NETWORK_BLOCK, ()))
    if len(sample_ids) != values.shape[0]:
        raise ValueError("network sample ID count does not match the feature matrix")
    row_index = tuple(int(value) for value in (attack_input.row_index or ()))
    if row_index and len(row_index) != values.shape[0]:
        raise ValueError("network row index count does not match the feature matrix")

    input_block_keys = set(attack_input.values)
    input_block_keys.update(attack_input.feature_names)
    input_block_keys.update(attack_input.sample_ids)
    if isinstance(attack_input.raw_values, Mapping):
        input_block_keys.update(attack_input.raw_values)
    removed_blocks = sorted(block for block in input_block_keys if block != NETWORK_BLOCK)
    projected_block_keys = {NETWORK_BLOCK}

    checks = {
        "network_block_present": NETWORK_BLOCK in attack_input.values,
        "unexpected_input_blocks": removed_blocks,
        "radio_blocks_removed": all(
            block in removed_blocks or block not in input_block_keys
            for block in ("radio", "multimodal")
        ),
        "network_feature_names_exact": actual_names == expected_names,
        "network_feature_count": int(values.shape[1]),
        "sample_ids_preserved": expected_sample_ids is None
        or sample_ids == tuple(str(value) for value in expected_sample_ids),
        "row_index_preserved": not row_index
        or expected_row_index is None
        or row_index == tuple(int(value) for value in expected_row_index),
        "dtype_float32": values.dtype == np.float32,
        "finite_values": True,
        "projected_blocks_exact": projected_block_keys == {NETWORK_BLOCK},
    }
    if not checks["sample_ids_preserved"] or not checks["row_index_preserved"]:
        raise ValueError("network projection would change sample IDs or row order")

    projected = replace(
        attack_input,
        values={NETWORK_BLOCK: values},
        feature_names={NETWORK_BLOCK: list(expected_names)},
        sample_ids={NETWORK_BLOCK: list(sample_ids)},
        raw_values=(
            {NETWORK_BLOCK: np.asarray(attack_input.raw_values[NETWORK_BLOCK]).copy()}
            if isinstance(attack_input.raw_values, Mapping) and NETWORK_BLOCK in attack_input.raw_values
            else None
        ),
        scenario_ids=None,
        paired_sample_ids=None,
        radio_records=None,
        radio_mapping_verified=False,
        radio_mapping_validation=None,
        radio_scenario_ids=None,
        radio_row_index=None,
        alignment_metadata=None,
        row_index=list(row_index) if row_index else None,
        feature_space="model",
    )
    audit = {
        "status": "VERIFIED",
        "scope": "network-only projection of a validation AttackInput; no attack semantics changed",
        "expected_feature_names": list(expected_names),
        "actual_feature_names": list(actual_names),
        "feature_count": int(values.shape[1]),
        "matrix_shape": list(values.shape),
        "dtype": str(values.dtype),
        "sample_id_count": len(sample_ids),
        "radio_blocks_removed": removed_blocks,
        "checks": checks,
    }
    return projected, audit
