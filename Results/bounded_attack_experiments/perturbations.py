from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Optional, Sequence

import numpy as np
import pandas as pd

from attack_rng import draw_dirichlet
from phase2b_config import RADIO_DEDUP_KEY, RADIO_PAYLOAD_COLUMNS, RADIO_SORT_COLUMNS


@dataclass(frozen=True)
class PerturbationResult:
    values: np.ndarray
    record: dict


def validate_feature_order(feature_names: Sequence[str], expected: Sequence[str]) -> bool:
    actual = list(feature_names)
    required = list(expected)
    if actual != required:
        raise ValueError("feature order mismatch")
    return True


def bounded_additive(
    values: np.ndarray,
    mask: np.ndarray,
    lower: np.ndarray | float,
    upper: np.ndarray | float,
    magnitude: np.ndarray | float,
    direction: Optional[np.ndarray | float] = None,
    integer: bool = False,
    feature_names: Optional[Sequence[str]] = None,
    sample_ids: Optional[Sequence[object]] = None,
    record_extra: Optional[dict] = None,
) -> PerturbationResult:
    arr, mask_array, meta = _prepare(values, mask, feature_names, sample_ids)
    if not integer and np.issubdtype(arr.dtype, np.integer):
        raise TypeError("bounded_additive requires integer=True for integer arrays")
    lo, hi, mag = _broadcast_checked(lower, upper, magnitude, arr.shape, "magnitude")
    delta = mag if direction is None else mag * np.asarray(direction, dtype=float)
    if integer:
        delta = np.rint(delta)
    candidate = np.rint(arr.astype(float) + delta) if integer else arr.astype(float) + delta
    candidate = np.clip(candidate, lo, hi)
    out = arr.copy()
    out[mask_array] = candidate[mask_array]
    if integer and np.issubdtype(arr.dtype, np.integer):
        out = out.astype(arr.dtype, copy=False)
    _check_output(out, mask_array, lo, hi)
    record = _base_record(arr, out, mask_array, meta, "bounded_additive", record_extra)
    record.update({"lower": _shape_summary(lo), "upper": _shape_summary(hi), "magnitude": _shape_summary(mag), "integer": integer})
    return PerturbationResult(values=out, record=record)


def bounded_multiplicative(
    values: np.ndarray,
    mask: np.ndarray,
    factor: np.ndarray | float,
    lower: np.ndarray | float,
    upper: np.ndarray | float,
    integer: bool = False,
    feature_names: Optional[Sequence[str]] = None,
    sample_ids: Optional[Sequence[object]] = None,
    record_extra: Optional[dict] = None,
) -> PerturbationResult:
    arr, mask_array, meta = _prepare(values, mask, feature_names, sample_ids)
    if not integer and np.issubdtype(arr.dtype, np.integer):
        raise TypeError("bounded_multiplicative requires integer=True for integer arrays")
    lo, hi, fac = _broadcast_checked(lower, upper, factor, arr.shape, "factor")
    if np.any(fac < 0):
        raise ValueError("factor must be finite and non-negative")
    candidate = arr.astype(float) * fac
    if integer:
        candidate = np.rint(candidate)
    candidate = np.clip(candidate, lo, hi)
    out = arr.copy()
    out[mask_array] = candidate[mask_array]
    if integer and np.issubdtype(arr.dtype, np.integer):
        out = out.astype(arr.dtype, copy=False)
    _check_output(out, mask_array, lo, hi)
    record = _base_record(arr, out, mask_array, meta, "bounded_multiplicative", record_extra)
    record.update({"factor": _shape_summary(fac), "lower": _shape_summary(lo), "upper": _shape_summary(hi), "integer": integer})
    return PerturbationResult(values=out, record=record)


def integer_preserving_perturbation(
    values: np.ndarray,
    mask: np.ndarray,
    delta: np.ndarray | float,
    lower: np.ndarray | float,
    upper: np.ndarray | float,
    feature_names: Optional[Sequence[str]] = None,
    sample_ids: Optional[Sequence[object]] = None,
    record_extra: Optional[dict] = None,
) -> PerturbationResult:
    return bounded_additive(
        values=values,
        mask=mask,
        lower=lower,
        upper=upper,
        magnitude=delta,
        direction=None,
        integer=True,
        feature_names=feature_names,
        sample_ids=sample_ids,
        record_extra=record_extra,
    )


def bounded_missingness(
    values: np.ndarray,
    mask: np.ndarray,
    missing_value: object = np.nan,
    feature_names: Optional[Sequence[str]] = None,
    sample_ids: Optional[Sequence[object]] = None,
    record_extra: Optional[dict] = None,
) -> PerturbationResult:
    arr, mask_array, meta = _prepare(values, mask, feature_names, sample_ids)
    out = arr.copy()
    if np.issubdtype(out.dtype, np.integer) and _is_nan(missing_value):
        out = out.astype(float, copy=False)
    out[mask_array] = missing_value
    record = _base_record(arr, out, mask_array, meta, "bounded_missingness", record_extra)
    record["missing_value"] = "NaN" if _is_nan(missing_value) else str(missing_value)
    return PerturbationResult(values=out, record=record)


def fraction_clip_projection(
    values: np.ndarray,
    lower: float = 0.0,
    upper: float = 1.0,
    handle_nan: str = "raise",
    feature_names: Optional[Sequence[str]] = None,
    sample_ids: Optional[Sequence[object]] = None,
    record_extra: Optional[dict] = None,
) -> PerturbationResult:
    if handle_nan not in {"raise", "preserve"}:
        raise ValueError("handle_nan must be raise or preserve")
    arr = np.array(values, copy=True, dtype=float)
    if not np.isfinite(lower) or not np.isfinite(upper) or lower > upper:
        raise ValueError("require finite lower <= upper")
    nan_mask = np.isnan(arr)
    if nan_mask.any() and handle_nan == "raise":
        raise ValueError("fraction_clip_projection encountered NaN")
    out = np.clip(arr, lower, upper)
    out[nan_mask] = np.nan
    mask_array = np.ones(arr.shape, dtype=bool)
    meta = _metadata(feature_names, sample_ids, arr.shape)
    record = _base_record(arr, out, mask_array, meta, "fraction_clip_projection", record_extra)
    record.update({"lower": lower, "upper": upper, "nan_count": int(nan_mask.sum()), "handle_nan": handle_nan})
    return PerturbationResult(values=out, record=record)


def protocol_share_normalization(
    shares: np.ndarray,
    rng: np.random.Generator,
    weight: float,
    concentration: Iterable[float],
    feature_names: Optional[Sequence[str]] = None,
    sample_ids: Optional[Sequence[object]] = None,
    record_extra: Optional[dict] = None,
) -> PerturbationResult:
    arr = np.array(shares, copy=True, dtype=float)
    if arr.ndim < 1 or arr.shape[-1] < 2:
        raise ValueError("shares must have at least two components on the last axis")
    if not np.isfinite(weight) or weight < 0 or weight > 1:
        raise ValueError("weight must be in [0,1]")
    if np.any(~np.isfinite(arr)):
        raise ValueError("shares must be finite")
    if np.any(arr < 0):
        raise ValueError("shares must be non-negative")
    alpha = np.asarray(list(concentration), dtype=float)
    if alpha.shape[0] != arr.shape[-1]:
        raise ValueError("concentration length must match share count")
    base_sum = arr.sum(axis=-1, keepdims=True)
    if np.any(base_sum <= 0):
        raise ValueError("share rows must have positive sums")
    base = arr / base_sum
    draw = draw_dirichlet(rng, alpha, size=arr.shape[:-1])
    blended = np.clip((1.0 - weight) * base + weight * draw, 0.0, 1.0)
    out = blended / blended.sum(axis=-1, keepdims=True)
    if np.any(~np.isfinite(out)) or np.any(out < 0):
        raise ValueError("protocol share projection produced invalid values")
    mask_array = np.ones(arr.shape, dtype=bool)
    meta = _metadata(feature_names, sample_ids, arr.shape)
    record = _base_record(arr, out, mask_array, meta, "protocol_share_normalization", record_extra)
    record.update({"weight": weight, "concentration": alpha.tolist(), "sum_tolerance": float(np.max(np.abs(out.sum(axis=-1) - 1.0)))})
    return PerturbationResult(values=out, record=record)


def tcp_flag_consistency_check(flag_shares: np.ndarray, tcp_frac: np.ndarray | float, tolerance: float = 1e-9) -> dict:
    flags = np.asarray(flag_shares, dtype=float)
    tcp = np.asarray(tcp_frac, dtype=float)
    if not np.isfinite(tolerance) or tolerance < 0:
        raise ValueError("tolerance must be finite and non-negative")
    finite = bool(np.isfinite(flags).all() and np.isfinite(tcp).all())
    nonnegative = bool(np.all(flags >= 0)) if finite else False
    unit_bounded = bool(np.all(flags <= 1)) if finite else False
    cap_ok = bool(np.all(flags <= tcp + tolerance)) if finite else False
    total = flags.sum(axis=-1) if flags.ndim > 0 else float(flags)
    total_ok = bool(np.all(total <= tcp + tolerance)) if finite else False
    return {
        "ok": bool(finite and nonnegative and unit_bounded and cap_ok and total_ok),
        "finite": finite,
        "nonnegative": nonnegative,
        "unit_bounded": unit_bounded,
        "each_leq_tcp_frac": cap_ok,
        "sum_leq_tcp_frac": total_ok,
        "max_flag": float(np.nanmax(flags)) if flags.size else None,
        "max_total": float(np.nanmax(total)) if np.size(total) else None,
    }


def min_mean_max_ordering_check(
    min_values: np.ndarray,
    mean_values: np.ndarray,
    max_values: np.ndarray,
    tolerance: float = 1e-6,
) -> dict:
    lo = np.asarray(min_values, dtype=float)
    mid = np.asarray(mean_values, dtype=float)
    hi = np.asarray(max_values, dtype=float)
    if not np.isfinite(tolerance) or tolerance < 0:
        raise ValueError("tolerance must be finite and non-negative")
    finite = bool(np.isfinite(lo).all() and np.isfinite(mid).all() and np.isfinite(hi).all())
    lower_ok = bool(np.all(lo <= mid + tolerance)) if finite else False
    upper_ok = bool(np.all(mid <= hi + tolerance)) if finite else False
    return {
        "ok": bool(finite and lower_ok and upper_ok),
        "finite": finite,
        "min_leq_mean": lower_ok,
        "mean_leq_max": upper_ok,
        "max_violation_lower": float(np.max(lo - mid)) if finite and lo.size else 0.0,
        "max_violation_upper": float(np.max(mid - hi)) if finite and mid.size else 0.0,
    }


def deduplicate_radio_records(
    records: pd.DataFrame,
    key_columns: Sequence[str] = RADIO_DEDUP_KEY,
    sort_columns: Sequence[str] = RADIO_SORT_COLUMNS,
    payload_columns: Optional[Sequence[str]] = RADIO_PAYLOAD_COLUMNS,
) -> tuple[pd.DataFrame, dict]:
    if not isinstance(records, pd.DataFrame):
        raise TypeError("records must be a pandas DataFrame")
    key_columns = tuple(str(value) for value in key_columns)
    sort_columns = tuple(str(value) for value in sort_columns)
    if not key_columns:
        raise ValueError("duplicate key columns must not be empty")
    missing_keys = sorted(set(key_columns) - set(records.columns))
    if missing_keys:
        raise KeyError(f"records missing duplicate key columns: {missing_keys}")
    missing_sort = sorted(set(sort_columns) - set(records.columns))
    if missing_sort:
        raise KeyError(f"records missing deterministic sort columns: {missing_sort}")

    work = records.copy()
    work["_phase2d_input_row"] = np.arange(len(work), dtype=np.int64)
    ordered = work.sort_values(list(key_columns) + list(sort_columns), kind="mergesort").reset_index(drop=True)
    duplicate_mask = ordered.duplicated(list(key_columns), keep=False)
    duplicate_groups = ordered.loc[duplicate_mask]
    conflicts: list[dict] = []
    if len(duplicate_groups):
        checked_payload = tuple(str(value) for value in (payload_columns or ()))
        if not checked_payload:
            raise ValueError("duplicate rows found but no payload columns were supplied for conflict checking")
        missing_payload = sorted(set(checked_payload) - set(ordered.columns))
        if missing_payload:
            raise KeyError(f"records missing duplicate payload columns: {missing_payload}")
        grouped = duplicate_groups.groupby(list(key_columns), dropna=False, sort=False)
        for column in checked_payload:
            distinct = grouped[column].nunique(dropna=False)
            for key in distinct[distinct > 1].index:
                key_tuple = key if isinstance(key, tuple) else (key,)
                conflicts.append(
                    {
                        "key": {name: value for name, value in zip(key_columns, key_tuple)},
                        "conflicting_column": column,
                    }
                )
    if conflicts:
        raise ValueError(f"ambiguous radio duplicates with conflicting payload: {conflicts[:5]}")

    extra_mask = ordered.duplicated(list(key_columns), keep="first")
    removed = ordered.loc[extra_mask]
    kept = ordered.loc[~extra_mask].reset_index(drop=True)
    report = {
        "operation": "deduplicate_radio_records",
        "dedup_equivalent_to_source": True,
        "duplicate_key": list(key_columns),
        "sort_columns": list(sort_columns),
        "payload_columns": list(payload_columns or ()),
        "input_rows": int(len(records)),
        "duplicate_groups": int(duplicate_groups.groupby(list(key_columns), dropna=False).ngroups) if len(duplicate_groups) else 0,
        "extra_duplicate_rows": int(extra_mask.sum()),
        "kept_rows": int(len(kept)),
        "removed_rows": int(len(removed)),
        "conflicting_groups": len(conflicts),
        "removed_input_rows": [int(value) for value in removed["_phase2d_input_row"].tolist()],
        "kept_input_rows": [int(value) for value in ordered.loc[~extra_mask, "_phase2d_input_row"].tolist()],
        "removed_file_rows": removed["file_row"].astype(str).tolist() if "file_row" in removed.columns else [],
        "kept_file_rows": ordered.loc[~extra_mask, "file_row"].astype(str).tolist() if "file_row" in ordered.columns else [],
    }
    return kept, report


def radio_statistics_from_records(
    records: pd.DataFrame,
    value_col: str,
    window_col: str,
    valid_mask: Optional[np.ndarray] = None,
    saturation_code: Optional[float] = None,
    std_ddof: int = 0,
    duplicate_key: Optional[Sequence[str]] = None,
    sort_columns: Optional[Sequence[str]] = None,
    payload_columns: Optional[Sequence[str]] = RADIO_PAYLOAD_COLUMNS,
    deduplicate: bool = False,
) -> tuple[pd.DataFrame, dict]:
    if not isinstance(records, pd.DataFrame):
        raise TypeError("records must be a pandas DataFrame")
    if value_col not in records.columns or window_col not in records.columns:
        raise KeyError("records must contain value_col and window_col")
    if std_ddof < 0:
        raise ValueError("std_ddof must be non-negative")

    original_rows = int(len(records))
    dedup_report: dict = {
        "operation": "deduplicate_radio_records",
        "dedup_equivalent_to_source": False,
        "applied": False,
        "reason": "caller supplied already-deduplicated records" if deduplicate is False else "not_requested",
    }
    if deduplicate:
        records, dedup_report = deduplicate_radio_records(
            records,
            key_columns=RADIO_DEDUP_KEY if duplicate_key is None else duplicate_key,
            sort_columns=RADIO_SORT_COLUMNS if sort_columns is None else sort_columns,
            payload_columns=payload_columns,
        )
        work = records.copy()
        input_rows = work.pop("_phase2d_input_row").to_numpy()
    else:
        work = records.copy()
        input_rows = np.arange(original_rows, dtype=np.int64)

    values = pd.to_numeric(work[value_col], errors="coerce").astype(float)
    work[value_col] = values
    numeric = values.to_numpy(dtype=float)
    keep = np.isfinite(numeric)
    finite_excluded = int((~keep).sum())
    if valid_mask is not None:
        vm = np.asarray(valid_mask)
        if vm.shape[0] != original_rows:
            raise ValueError("valid_mask length must match the original records")
        mask_excluded = int((~vm[input_rows].astype(bool)).sum())
        keep &= vm[input_rows].astype(bool)
    else:
        mask_excluded = 0
    saturation_excluded = 0
    if saturation_code is not None:
        saturation_mask = numeric != float(saturation_code)
        saturation_excluded = int((keep & ~saturation_mask).sum())
        keep &= saturation_mask
    work = work.loc[keep]
    grouped = work.groupby(window_col, sort=True)[value_col]
    agg = grouped.agg(
        count="count",
        mean="mean",
        std=lambda x: x.std(ddof=std_ddof) if len(x) > std_ddof else np.nan,
        min="min",
        max="max",
    ).reset_index()
    result = agg.rename(
        columns={
            "count": f"{value_col}_n",
            "mean": f"{value_col}_mean",
            "std": f"{value_col}_std",
            "min": f"{value_col}_min",
            "max": f"{value_col}_max",
        }
    )
    record = {
        "operation": "radio_statistics_from_records",
        "value_col": value_col,
        "window_col": window_col,
        "input_rows": original_rows,
        "rows_after_dedup": int(len(work)) if not deduplicate else int(len(records)),
        "finite_excluded_rows": finite_excluded,
        "valid_mask_excluded_rows": mask_excluded,
        "saturation_excluded_rows": saturation_excluded,
        "valid_rows": int(len(work)),
        "excluded_rows": original_rows - int(len(work)),
        "saturation_code": saturation_code,
        "std_ddof": std_ddof,
        "deduplication": dedup_report,
        "output_columns": list(result.columns),
    }
    return result, record


def _prepare(values: np.ndarray, mask: np.ndarray, feature_names: Optional[Sequence[str]], sample_ids: Optional[Sequence[object]]) -> tuple[np.ndarray, np.ndarray, dict]:
    arr = np.array(values, copy=True)
    mask_array = np.asarray(mask, dtype=bool)
    if mask_array.shape != arr.shape:
        raise ValueError("mask shape must match values shape")
    return arr, mask_array, _metadata(feature_names, sample_ids, arr.shape)


def _metadata(feature_names: Optional[Sequence[str]], sample_ids: Optional[Sequence[object]], shape: tuple[int, ...]) -> dict:
    meta = {"shape": list(shape), "selected_features": [], "modified_records": []}
    if feature_names is not None:
        names = list(feature_names)
        if len(names) != shape[-1]:
            raise ValueError("feature_names length must match last axis")
        meta["feature_names"] = names
    if sample_ids is not None:
        ids = list(sample_ids)
        if len(ids) != shape[0]:
            raise ValueError("sample_ids length must match first axis")
        meta["sample_ids"] = [str(value) for value in ids]
    return meta


def _broadcast_checked(first: np.ndarray | float, second: np.ndarray | float, third: np.ndarray | float, shape: tuple[int, ...], label: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    a = np.asarray(first, dtype=float)
    b = np.asarray(second, dtype=float)
    c = np.asarray(third, dtype=float)
    try:
        a = np.broadcast_to(a, shape)
        b = np.broadcast_to(b, shape)
        c = np.broadcast_to(c, shape)
    except ValueError as exc:
        raise ValueError(f"{label}, lower, and upper must broadcast to values shape") from exc
    if np.any(~np.isfinite(a)) or np.any(~np.isfinite(b)) or np.any(~np.isfinite(c)):
        raise ValueError("bounds and perturbation parameters must be finite")
    if np.any(a > b):
        raise ValueError("lower bound exceeds upper bound")
    return a, b, c


def _check_output(out: np.ndarray, mask: np.ndarray, lower: np.ndarray, upper: np.ndarray) -> None:
    selected = out[mask]
    if np.any(~np.isfinite(selected)):
        raise ValueError("perturbation produced non-finite selected values")
    if np.any(selected < lower[mask]) or np.any(selected > upper[mask]):
        raise ValueError("perturbation produced out-of-bound values")


def _base_record(
    before: np.ndarray,
    after: np.ndarray,
    mask: np.ndarray,
    meta: dict,
    operation: str,
    record_extra: Optional[dict],
) -> dict:
    selected_positions = np.argwhere(mask).tolist()
    selected_features = []
    modified_records = []
    if "feature_names" in meta:
        axis = len(meta["shape"]) - 1
        indices = sorted({int(pos[axis]) for pos in selected_positions}) if selected_positions else []
        selected_features = [meta["feature_names"][idx] for idx in indices]
    if "sample_ids" in meta:
        indices = sorted({int(pos[0]) for pos in selected_positions}) if selected_positions else []
        modified_records = [meta["sample_ids"][idx] for idx in indices]
    changed = int(np.count_nonzero(before != after))
    record = {
        "operation": operation,
        "shape": meta["shape"],
        "selected_count": int(mask.sum()),
        "changed_count": changed,
        "selected_positions": selected_positions,
        "selected_features": selected_features,
        "modified_records": modified_records,
    }
    if record_extra:
        record.update(record_extra)
    return record


def _shape_summary(value: np.ndarray | float) -> dict:
    arr = np.asarray(value, dtype=float)
    return {"shape": list(arr.shape), "min": float(arr.min()), "max": float(arr.max())}


def _is_nan(value: object) -> bool:
    try:
        return bool(np.isnan(value))
    except (TypeError, ValueError):
        return False
