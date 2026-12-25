from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Mapping, Optional, Sequence

import numpy as np
import pandas as pd

from phase2b_config import RADIO_SOURCE_KPIS

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parents[1]

SPLIT_MANIFEST_PATH = PROJECT_ROOT / "Results" / "split_manifest.csv"
NETWORK_CLEAN_PATH = PROJECT_ROOT / "Network Dataset" / "network_clean.csv"
RADIO_WINDOWS_PATH = PROJECT_ROOT / "Radio Dataset" / "radio_window_features_v2.csv"
RADIO_RECORDS_PATH = PROJECT_ROOT / "Radio Dataset" / "radio_clean.csv"
MULTIMODAL_PATH = PROJECT_ROOT / "Multimodal Datasets" / "multimodal_dataset_v2.csv"

SPLIT_MANIFEST_COLUMNS = (
    "row_index",
    "sample_id",
    "scenario",
    "partition",
    "is_attack",
    "class_fm",
    "mode",
    "split_seed",
    "outer_fold",
    "inner_fold",
)
NETWORK_CLEAN_COLUMNS = (
    "window_id",
    "scenario",
    "family",
    "mode",
    "class_fm",
    "is_attack",
    "window_start_epoch_utc",
    "window_start_utc",
    "window_start_wall_epoch",
    "tz_label",
    "tz_offset_assumed_s",
    "t_rel_s",
    "coverage_s",
    "is_partial",
    "pkts",
    "bytes",
    "mean_len",
    "std_len",
    "min_len",
    "max_len",
    "burst_cv",
    "tcp_frac",
    "udp_frac",
    "icmp_frac",
    "other_frac",
    "gtp_frac",
    "syn_frac",
    "synack_frac",
    "rst_frac",
    "fin_frac",
    "ackonly_frac",
    "tcp_payload_mean",
    "udp_len_mean",
    "n_src",
    "n_dst",
    "n_sport",
    "n_dport",
    "ent_src",
    "ent_dst",
    "ent_dport",
    "top_src_share",
    "top_dst_share",
    "top_dport_share",
    "diag_ttl_mean",
    "diag_tcp_win_mean",
)
RADIO_WINDOWS_COLUMNS = (
    "scenario",
    "timestamp_s",
    "first_timestamp_ms",
    "last_timestamp_ms",
    "n_records",
    "n_ue_reporting",
    "rsrp_mean",
    "rsrp_std",
    "rsrp_min",
    "rsrp_max",
    "rsrp_n",
    "rssi_mean",
    "rssi_std",
    "rssi_min",
    "rssi_max",
    "rssi_n",
    "rsrq_mean",
    "rsrq_std",
    "rsrq_min",
    "rsrq_max",
    "rsrq_n",
    "sinr_mean",
    "sinr_std",
    "sinr_min",
    "sinr_max",
    "sinr_n",
    "cqi_mean",
    "cqi_std",
    "cqi_min",
    "cqi_max",
    "cqi_n",
    "dlMcs_mean",
    "dlMcs_std",
    "dlMcs_min",
    "dlMcs_max",
    "dlMcs_n",
    "ulMcs_mean",
    "ulMcs_std",
    "ulMcs_min",
    "ulMcs_max",
    "ulMcs_n",
    "dlBler_mean",
    "dlBler_std",
    "dlBler_min",
    "dlBler_max",
    "dlBler_n",
    "ulBler_mean",
    "ulBler_std",
    "ulBler_min",
    "ulBler_max",
    "ulBler_n",
    "ri_mean",
    "ri_std",
    "ri_min",
    "ri_max",
    "ri_n",
    "phr_mean",
    "phr_std",
    "phr_min",
    "phr_max",
    "phr_n",
    "pcmax_mean",
    "pcmax_std",
    "pcmax_min",
    "pcmax_max",
    "pcmax_n",
    "pucchSnr_mean",
    "pucchSnr_std",
    "pucchSnr_min",
    "pucchSnr_max",
    "pucchSnr_n",
    "puschSnr_mean",
    "puschSnr_std",
    "puschSnr_min",
    "puschSnr_max",
    "puschSnr_n",
    "dlMcs_mean_nz",
    "dlMcs_std_nz",
    "dlMcs_min_nz",
    "dlMcs_max_nz",
    "dlMcs_n_nz",
    "ulMcs_mean_nz",
    "ulMcs_std_nz",
    "ulMcs_min_nz",
    "ulMcs_max_nz",
    "ulMcs_n_nz",
    "pcmax_mean_nz",
    "pcmax_std_nz",
    "pcmax_min_nz",
    "pcmax_max_nz",
    "pcmax_n_nz",
    "phr_mean_nz",
    "phr_std_nz",
    "phr_min_nz",
    "phr_max_nz",
    "phr_n_nz",
    "pucchSnr_mean_nz",
    "pucchSnr_std_nz",
    "pucchSnr_min_nz",
    "pucchSnr_max_nz",
    "pucchSnr_n_nz",
    "puschSnr_mean_nz",
    "puschSnr_std_nz",
    "puschSnr_min_nz",
    "puschSnr_max_nz",
    "puschSnr_n_nz",
    "dlBytes_delta_sum",
    "ulBytes_delta_sum",
    "n_valid_dl_delta",
    "n_valid_ul_delta",
    "delta_interval_start_ms_min",
    "delta_interval_end_ms_max",
    "n_counter_reset",
    "n_large_gap",
    "n_first_observation",
    "n_q_rssi_lt_rsrp",
    "n_q_phr_gt_40",
    "n_q_phr_gt_63",
    "n_q_pusch_saturated",
    "n_q_all_zero_ul",
    "n_oob_any",
    "n_oob_rsrp",
    "n_oob_rssi",
    "n_oob_rsrq",
    "n_oob_sinr",
    "n_oob_cqi",
    "n_oob_dlMcs",
    "n_oob_ulMcs",
    "n_oob_dlBler",
    "n_oob_ulBler",
    "n_oob_ri",
    "n_oob_phr",
    "n_oob_pcmax",
    "n_oob_pucchSnr",
    "n_oob_puschSnr",
    "family",
    "mode",
    "class_fm",
    "is_attack",
    "ddos",
    "source_fmt",
    "radio_window_id",
    "window_start_utc",
)
RADIO_RECORDS_COLUMNS = (
    "scenario",
    "folder",
    "family",
    "mode",
    "class_fm",
    "is_attack",
    "ddos",
    "ue_id",
    "timestamp_ms",
    "timestamp_s",
    "time_utc",
    "radio_window_id",
    "rsrp",
    "rssi",
    "rsrq",
    "sinr",
    "cqi",
    "dlMcs",
    "ulMcs",
    "dlBler",
    "ulBler",
    "ri",
    "phr",
    "pcmax",
    "pucchSnr",
    "puschSnr",
    "dlBytes",
    "ulBytes",
    "rnti",
    "rnti_int",
    "cellid",
    "pmi",
    "pmi_0",
    "pmi_1",
    "in_sync",
    "is_duplicate",
    "rsrp_flag_oob",
    "rsrq_flag_oob",
    "rssi_flag_oob",
    "sinr_flag_oob",
    "cqi_flag_oob",
    "dlMcs_flag_oob",
    "ulMcs_flag_oob",
    "dlBler_flag_oob",
    "ulBler_flag_oob",
    "ri_flag_oob",
    "phr_flag_oob",
    "pcmax_flag_oob",
    "pucchSnr_flag_oob",
    "puschSnr_flag_oob",
    "source_fmt",
    "file_row",
    "file_order_desc",
)
MULTIMODAL_COLUMNS = (
    "window_id",
    "scenario",
    "radio_scenario",
    "radio_window_id",
    "timestamp_s",
    "window_start_epoch_utc",
    "window_start_utc",
    "t_rel_s",
    "family",
    "mode",
    "class_fm",
    "is_attack",
    "is_partial",
    "coverage_s",
    "radio_n_records",
    "radio_n_ue_reporting",
    "radio_pusch_valid_reports",
    "pkts",
    "bytes",
    "mean_len",
    "std_len",
    "min_len",
    "max_len",
    "burst_cv",
    "tcp_frac",
    "udp_frac",
    "icmp_frac",
    "other_frac",
    "gtp_frac",
    "syn_frac",
    "synack_frac",
    "rst_frac",
    "fin_frac",
    "ackonly_frac",
    "tcp_payload_mean",
    "udp_len_mean",
    "n_src",
    "n_dst",
    "n_sport",
    "n_dport",
    "ent_src",
    "ent_dst",
    "ent_dport",
    "top_src_share",
    "top_dst_share",
    "top_dport_share",
    "rsrq_mean",
    "rsrq_std",
    "rsrq_min",
    "rsrq_max",
    "dlMcs_mean",
    "dlMcs_std",
    "dlMcs_min",
    "dlMcs_max",
    "ulMcs_mean",
    "ulMcs_std",
    "ulMcs_min",
    "ulMcs_max",
    "dlBler_mean",
    "dlBler_std",
    "dlBler_min",
    "dlBler_max",
    "ulBler_mean",
    "ulBler_std",
    "ulBler_min",
    "ulBler_max",
    "pcmax_mean",
    "pcmax_std",
    "pcmax_min",
    "pcmax_max",
    "pucchSnr_mean",
    "pucchSnr_std",
    "pucchSnr_min",
    "pucchSnr_max",
    "puschSnr_mean",
    "puschSnr_std",
    "puschSnr_min",
    "puschSnr_max",
    "sinr_mean",
    "sinr_std",
    "sinr_min",
    "sinr_max",
    "cqi_mean",
    "cqi_std",
    "cqi_min",
    "cqi_max",
)
EXPECTED_ROWS = {
    "split_manifest": 4139,
    "network_clean": 4190,
    "radio_windows": 4590,
    "radio_records": 7490,
    "multimodal": 4139,
}
DATASET_SPECS = {
    "split_manifest": (SPLIT_MANIFEST_PATH, SPLIT_MANIFEST_COLUMNS),
    "network_clean": (NETWORK_CLEAN_PATH, NETWORK_CLEAN_COLUMNS),
    "radio_windows": (RADIO_WINDOWS_PATH, RADIO_WINDOWS_COLUMNS),
    "radio_records": (RADIO_RECORDS_PATH, RADIO_RECORDS_COLUMNS),
    "multimodal": (MULTIMODAL_PATH, MULTIMODAL_COLUMNS),
}


class ProductionDataValidationError(ValueError):
    pass


@dataclass(frozen=True)
class ValidationResult:
    status: str
    checks: dict
    errors: tuple[str, ...]
    metadata: dict

    @property
    def ok(self) -> bool:
        return self.status == "VERIFIED"

    def require_verified(self) -> "ValidationResult":
        if not self.ok:
            raise ProductionDataValidationError(
                "production data status is UNVERIFIED: " + "; ".join(self.errors)
            )
        return self


def _status(checks: Mapping[str, bool], errors: Sequence[str], metadata: Optional[Mapping[str, object]] = None) -> ValidationResult:
    ok = all(bool(value) for value in checks.values()) and not errors
    return ValidationResult(
        status="VERIFIED" if ok else "UNVERIFIED",
        checks=dict(checks),
        errors=tuple(errors),
        metadata=dict(metadata or {}),
    )


# Documented missing cells: two DDOSICMP2 windows have no PUSCH SNR reading. The frozen pipeline
# imputes them with training medians (Results/baseline_report.md, section 2), so exactly these
# counts are expected; any other missing value is still an error.
KNOWN_MISSING_COUNTS = {
    ("multimodal", f"puschSnr_{statistic}"): 2 for statistic in ("mean", "std", "min", "max")
}


def _numeric_column_errors(dataset_name: str, frame: pd.DataFrame, columns: Sequence[str]) -> list[str]:
    errors: list[str] = []
    for column in dict.fromkeys(str(value) for value in columns):
        if column not in frame.columns:
            errors.append(f"{dataset_name}.{column} is required for numeric validation but is absent")
            continue
        try:
            numeric = pd.to_numeric(frame.loc[:, column], errors="raise")
            values = numeric.to_numpy(dtype=np.float64)
        except (TypeError, ValueError) as exc:
            errors.append(f"{dataset_name}.{column} contains a malformed numeric value: {exc}")
            continue
        missing_count = int(np.isnan(values).sum())
        if missing_count != KNOWN_MISSING_COUNTS.get((dataset_name, column), 0):
            errors.append(f"{dataset_name}.{column} contains {missing_count} unexpected missing value(s)")
        infinite_count = int(np.isinf(values).sum())
        if infinite_count:
            errors.append(f"{dataset_name}.{column} contains {infinite_count} infinite value(s)")
    return errors


def normalize_scenario_label(value: object) -> str:
    return str(value).replace("_", "").upper()


def parse_radio_window_id(window_id: object) -> tuple[str, int]:
    text = str(window_id)
    if "@" not in text:
        raise ValueError(f"radio_window_id missing scenario/timestamp separator: {text}")
    scenario, timestamp = text.rsplit("@", 1)
    if not scenario or not timestamp.isdigit():
        raise ValueError(f"invalid radio_window_id: {text}")
    return scenario, int(timestamp)


def _is_missing_or_blank(value: object) -> bool:
    if value is None:
        return True
    if isinstance(value, str):
        return not value.strip()
    try:
        missing = pd.isna(value)
    except (TypeError, ValueError):
        return False
    return bool(missing) if isinstance(missing, (bool, np.bool_)) else False


def _format_row_positions(mask: np.ndarray, limit: int = 8) -> str:
    positions = [str(int(value)) for value in np.flatnonzero(mask)]
    shown = ", ".join(positions[:limit])
    return shown + (", ..." if len(positions) > limit else "")


def _radio_timestamp_values(records: pd.DataFrame, timestamp_col: str) -> tuple[Optional[np.ndarray], list[str]]:
    errors: list[str] = []
    raw = records[timestamp_col]
    missing_mask = np.asarray([_is_missing_or_blank(value) for value in raw], dtype=bool)
    try:
        numeric = pd.to_numeric(raw, errors="coerce")
        values = numeric.to_numpy(dtype=np.float64)
    except (TypeError, ValueError) as exc:
        errors.append(f"radio records.{timestamp_col} contains malformed timestamps that cannot be validated: {exc}")
        return None, errors
    malformed_mask = np.isnan(values) & ~missing_mask
    nan_mask = np.isnan(values) & missing_mask
    if malformed_mask.any():
        errors.append(
            f"radio records.{timestamp_col} contains {int(malformed_mask.sum())} malformed timestamp(s) at iloc row position(s) "
            f"{_format_row_positions(malformed_mask)}; use finite numeric timestamps"
        )
    if nan_mask.any():
        errors.append(
            f"radio records.{timestamp_col} contains {int(nan_mask.sum())} missing or NaN timestamp(s) at iloc row position(s) "
            f"{_format_row_positions(nan_mask)}; populate every radio timestamp"
        )
    infinite_mask = np.isinf(values)
    if infinite_mask.any():
        errors.append(
            f"radio records.{timestamp_col} contains {int(infinite_mask.sum())} infinite timestamp(s) at iloc row position(s) "
            f"{_format_row_positions(infinite_mask)}; use finite numeric timestamps"
        )
    return values, errors


def validate_csv_dataset(
    name: str,
    path: Path,
    expected_columns: Sequence[str],
    expected_rows: Optional[int] = None,
) -> ValidationResult:
    errors: list[str] = []
    checks: dict[str, bool] = {}
    metadata: dict[str, object] = {"path": str(path)}
    if not path.is_file():
        return _status({"exists": False}, [f"{name} file is missing"], metadata)
    checks["exists"] = True
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.reader(handle)
        try:
            header = tuple(next(reader))
        except StopIteration:
            return _status({"has_header": False}, [f"{name} is empty"], metadata)
        row_count = sum(1 for _ in reader)
    metadata["header"] = list(header)
    metadata["row_count"] = row_count
    checks["header_exact"] = header == tuple(expected_columns)
    if not checks["header_exact"]:
        errors.append(f"{name} header does not match the frozen schema")
    if expected_rows is not None:
        checks["row_count"] = row_count == expected_rows
        if not checks["row_count"]:
            errors.append(f"{name} row count is {row_count}, expected {expected_rows}")
    return _status(checks, errors, metadata)


def validate_radio_mapping(
    records: pd.DataFrame,
    window_ids: Iterable[str],
    window_col: str = "radio_window_id",
    scenario_col: str = "scenario",
    timestamp_col: str = "timestamp_s",
) -> ValidationResult:
    errors: list[str] = []
    checks: dict[str, bool] = {}
    raw_targets = list(window_ids)
    missing_target_mask = np.asarray([_is_missing_or_blank(value) for value in raw_targets], dtype=bool)
    targets = [str(value) for value, missing in zip(raw_targets, missing_target_mask) if not missing]
    checks["targets_nonempty"] = bool(raw_targets)
    if not raw_targets:
        errors.append("no target radio window IDs supplied")
    checks["targets_nonmissing"] = not bool(missing_target_mask.any())
    if missing_target_mask.any():
        errors.append(
            f"supplied target radio window IDs contain {int(missing_target_mask.sum())} missing or blank value(s) at position(s) "
            f"{_format_row_positions(missing_target_mask)}; repair or remove them before mapping"
        )
    required_columns = {window_col, scenario_col, timestamp_col, *RADIO_SOURCE_KPIS}
    missing_columns = sorted(required_columns - set(records.columns))
    checks["required_columns"] = not missing_columns
    if missing_columns:
        errors.append(f"radio records missing columns: {missing_columns}")
        return _status(checks, errors, {"target_count": len(targets), "available_window_count": None})
    checks["unique_targets"] = len(set(targets)) == len(targets)
    if not checks["unique_targets"]:
        errors.append("target radio window IDs are not unique")

    timestamp_values, timestamp_errors = _radio_timestamp_values(records, timestamp_col)
    checks["timestamps_valid"] = not timestamp_errors
    errors.extend(timestamp_errors)
    window_values = records[window_col]
    missing_window_mask = np.asarray([_is_missing_or_blank(value) for value in window_values], dtype=bool)
    checks["window_ids_nonmissing"] = not bool(missing_window_mask.any())
    if missing_window_mask.any():
        errors.append(
            f"radio records contain {int(missing_window_mask.sum())} missing or blank {window_col} value(s) at iloc row position(s) "
            f"{_format_row_positions(missing_window_mask)}; repair source radio records before mapping"
        )
    scenario_values = records[scenario_col]
    missing_scenario_mask = np.asarray([_is_missing_or_blank(value) for value in scenario_values], dtype=bool)
    checks["scenario_values_nonmissing"] = not bool(missing_scenario_mask.any())
    if missing_scenario_mask.any():
        errors.append(
            f"radio records contain {int(missing_scenario_mask.sum())} missing or blank {scenario_col} value(s) at iloc row position(s) "
            f"{_format_row_positions(missing_scenario_mask)}; repair source radio records before mapping"
        )
    if timestamp_errors or missing_window_mask.any() or missing_scenario_mask.any():
        return _status(
            checks,
            errors,
            {
                "target_count": len(targets),
                "available_window_count": None,
                "missing_window_ids": [],
                "mapping_verified": False,
            },
        )

    window_id_values = window_values.astype(str).to_numpy(dtype=object)
    available = set(window_id_values)
    missing_ids = sorted(set(targets) - available)
    checks["targets_present"] = not missing_ids
    if missing_ids:
        errors.append(
            f"radio records lack {len(missing_ids)} target window IDs: {', '.join(missing_ids[:5])}"
            + ("; ..." if len(missing_ids) > 5 else "")
        )

    parsed: dict[str, tuple[str, int]] = {}
    parse_errors: list[str] = []
    for window_id in targets:
        try:
            parsed[window_id] = parse_radio_window_id(window_id)
        except ValueError as exc:
            parse_errors.append(str(exc))
    checks["window_ids_parse"] = not parse_errors
    if parse_errors:
        errors.extend(parse_errors)
    consistent = True
    disagreement_details: list[str] = []
    grouped = records.groupby(window_id_values, sort=False)
    for window_id in targets:
        if window_id not in available or window_id not in parsed:
            consistent = False
            continue
        positions = grouped.indices.get(window_id)
        if positions is None or len(positions) == 0:
            consistent = False
            continue
        subset = records.iloc[positions]
        expected_scenario, expected_timestamp = parsed[window_id]
        scenarios = set(subset[scenario_col].astype(str))
        timestamps = set(timestamp_values[positions].tolist())
        if scenarios != {expected_scenario} or timestamps != {float(expected_timestamp)}:
            consistent = False
            disagreement_details.append(
                f"{window_id}: scenario={sorted(scenarios)}, {timestamp_col}={sorted(timestamps)}"
            )
    checks["scenario_timestamp_consistent"] = consistent
    if disagreement_details:
        errors.append(
            "radio records disagree with scenario@timestamp encoded in radio_window_id: "
            + "; ".join(disagreement_details[:5])
            + ("; ..." if len(disagreement_details) > 5 else "")
        )
    elif not consistent:
        errors.append("radio records disagree with scenario@timestamp encoded in radio_window_id")
    metadata = {
        "target_count": len(targets),
        "available_window_count": len(available),
        "missing_window_ids": missing_ids,
        "timestamps_valid": not timestamp_errors,
        "mapping_verified": not errors and bool(targets),
    }
    return _status(checks, errors, metadata)


def validate_attack_input_mapping(
    radio_records: pd.DataFrame,
    radio_window_ids: Iterable[str],
    window_col: str = "radio_window_id",
    scenario_col: str = "scenario",
    timestamp_col: str = "timestamp_s",
) -> ValidationResult:
    return validate_radio_mapping(radio_records, radio_window_ids, window_col, scenario_col, timestamp_col)


def validate_production_data(root: Optional[Path] = None) -> ValidationResult:
    base = PROJECT_ROOT if root is None else Path(root)
    checks: dict[str, bool] = {}
    errors: list[str] = []
    metadata: dict[str, object] = {"root": str(base), "datasets": {}}
    frames: dict[str, pd.DataFrame] = {}
    for name, (_, columns) in DATASET_SPECS.items():
        path = base / Path(DATASET_SPECS[name][0]).relative_to(PROJECT_ROOT)
        result = validate_csv_dataset(name, path, columns, EXPECTED_ROWS[name])
        metadata["datasets"][name] = result.as_dict() if hasattr(result, "as_dict") else {
            "status": result.status,
            "checks": result.checks,
            "errors": list(result.errors),
            "path": result.metadata.get("path"),
            "row_count": result.metadata.get("row_count"),
        }
        checks[f"{name}_schema"] = result.ok
        if not result.ok:
            errors.extend(result.errors)
        if result.ok and name in {"split_manifest", "multimodal", "radio_records"}:
            frames[name] = pd.read_csv(path, low_memory=False)
        elif result.ok and name == "network_clean":
            frames[name] = pd.read_csv(path, usecols=["window_id", "scenario"], low_memory=False)

    try:
        from preprocessing import load_frozen_preprocessing

        frozen = load_frozen_preprocessing()
        checks["preprocessing_valid"] = True
    except (OSError, TypeError, ValueError) as exc:
        frozen = None
        checks["preprocessing_valid"] = False
        errors.append(f"frozen preprocessing is invalid: {exc}")
    if frozen is not None:
        numeric_specs = {
            "split_manifest": ["row_index"],
            "multimodal": [
                *frozen["network"]["feature_names"],
                *frozen["radio"]["feature_names"],
                "timestamp_s",
            ],
            "radio_records": ["timestamp_s", *RADIO_SOURCE_KPIS],
        }
        for dataset_name, columns in numeric_specs.items():
            if dataset_name not in frames:
                continue
            numeric_errors = _numeric_column_errors(dataset_name, frames[dataset_name], columns)
            checks[f"{dataset_name}_numeric_content"] = not numeric_errors
            if numeric_errors:
                errors.extend(numeric_errors)

    if {"split_manifest", "multimodal"}.issubset(frames):
        split_ids = set(frames["split_manifest"]["sample_id"].astype(str))
        multimodal_ids = set(frames["multimodal"]["window_id"].astype(str))
        checks["manifest_multimodal_ids_match"] = split_ids == multimodal_ids
        if not checks["manifest_multimodal_ids_match"]:
            errors.append("split_manifest sample_id values do not match multimodal window_id values")
    if {"split_manifest", "network_clean"}.issubset(frames):
        split_ids = set(frames["split_manifest"]["sample_id"].astype(str))
        network_ids = set(frames["network_clean"]["window_id"].astype(str))
        checks["manifest_network_ids_covered"] = split_ids.issubset(network_ids)
        if not checks["manifest_network_ids_covered"]:
            errors.append("network_clean does not cover every split_manifest sample_id")
    if "multimodal" in frames:
        scenario = frames["multimodal"]["scenario"].astype(str)
        radio_scenario = frames["multimodal"]["radio_scenario"].astype(str)
        normalized_match = scenario.map(normalize_scenario_label) == radio_scenario.map(normalize_scenario_label)
        checks["multimodal_scenarios_normalize_match"] = bool(normalized_match.all())
        if not checks["multimodal_scenarios_normalize_match"]:
            errors.append("multimodal scenario and radio_scenario disagree after normalization")
        window_scenarios = frames["multimodal"]["radio_window_id"].astype(str).map(
            lambda value: parse_radio_window_id(value)[0] if "@" in str(value) else ""
        )
        checks["radio_window_ids_match_radio_scenario"] = bool((window_scenarios == radio_scenario).all())
        if not checks["radio_window_ids_match_radio_scenario"]:
            errors.append("radio_window_id scenario prefixes disagree with radio_scenario")
    if {"multimodal", "radio_records"}.issubset(frames):
        mapping = validate_attack_input_mapping(
            frames["radio_records"],
            frames["multimodal"]["radio_window_id"].astype(str),
        )
        checks["radio_mapping_verified"] = mapping.ok
        metadata["radio_mapping"] = {
            "status": mapping.status,
            "checks": mapping.checks,
            "errors": list(mapping.errors),
            "target_count": mapping.metadata.get("target_count"),
            "available_window_count": mapping.metadata.get("available_window_count"),
        }
        if not mapping.ok:
            errors.extend(mapping.errors)
    return _status(checks, errors, metadata)
