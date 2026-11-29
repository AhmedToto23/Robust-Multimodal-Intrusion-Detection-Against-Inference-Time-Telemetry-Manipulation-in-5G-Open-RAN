import numpy as np
import pandas as pd

from attack_executors import AttackInput
from perturbations import radio_statistics_from_records
from phase2b_config import RADIO_SOURCE_KPIS


NETWORK_BASE = {
    "pkts": 100.0,
    "bytes": 12000.0,
    "mean_len": 100.0,
    "std_len": 20.0,
    "min_len": 50.0,
    "max_len": 150.0,
    "burst_cv": 0.4,
    "tcp_frac": 0.4,
    "udp_frac": 0.3,
    "icmp_frac": 0.1,
    "other_frac": 0.1,
    "gtp_frac": 0.1,
    "syn_frac": 0.05,
    "synack_frac": 0.05,
    "rst_frac": 0.02,
    "fin_frac": 0.02,
    "ackonly_frac": 0.05,
    "tcp_payload_mean": 180.0,
    "udp_len_mean": 90.0,
    "n_src": 10.0,
    "n_dst": 10.0,
    "n_sport": 12.0,
    "n_dport": 12.0,
    "ent_src": 1.5,
    "ent_dst": 1.5,
    "ent_dport": 1.5,
    "top_src_share": 0.2,
    "top_dst_share": 0.2,
    "top_dport_share": 0.2,
}

KPI_LEVELS = {
    "rsrq": (-14.0, -10.0),
    "dlMcs": (5.0, 25.0),
    "ulMcs": (4.0, 24.0),
    "dlBler": (0.05, 0.15),
    "ulBler": (0.04, 0.12),
    "pcmax": (16.0, 24.0),
    "pucchSnr": (5.0, 25.0),
    "puschSnr": (10.0, 30.0),
}


def make_synthetic_input(registry, n_network=4, n_radio=4, with_zero_uplink=True):
    network_names = list(registry.feature_order["network"])
    radio_names = list(registry.feature_order["radio"])
    network_values = np.tile(np.asarray([NETWORK_BASE[name] for name in network_names], dtype=float), (n_network, 1))
    network_ids = [f"S{index // 2 + 1}@{index * 2}" for index in range(n_network)]
    radio_ids = [f"S{index // 2 + 1}@{index * 2 + 1}" for index in range(n_radio)]
    scenario_ids = [str(value).split("@")[0] for value in network_ids]
    row_index = list(range(n_network))
    records = _make_radio_records(radio_ids, with_zero_uplink)
    radio_values = _make_radio_values(records, registry, radio_names)
    paired = list(zip(network_ids, radio_ids, strict=True))
    radio_scenarios = [str(value).split("@")[0] for value in radio_ids]
    radio_row_index = [int(str(value).rsplit("@", 1)[1]) for value in radio_ids]
    return AttackInput(
        values={"network": network_values, "radio": radio_values},
        feature_names={"network": network_names, "radio": radio_names},
        sample_ids={"network": network_ids, "radio": radio_ids},
        scenario_ids=scenario_ids,
        row_index=row_index,
        paired_sample_ids=paired,
        radio_records=records,
        radio_window_col="radio_window_id",
        radio_scenario_col="scenario",
        radio_timestamp_col="timestamp_s",
        radio_mapping_verified=True,
        radio_scenario_ids=radio_scenarios,
        radio_row_index=radio_row_index,
    )


def _make_radio_records(radio_ids, with_zero_uplink):
    rows = []
    for index, window_id in enumerate(radio_ids):
        scenario = str(window_id).split("@")[0]
        timestamp = int(str(window_id).rsplit("@", 1)[1])
        zero_uplink = with_zero_uplink and index == 0
        for report in range(2):
            row = {
                "scenario": scenario,
                "timestamp_s": timestamp,
                "radio_window_id": window_id,
                "ue_id": f"ue{report}",
            }
            for kpi, (low, high) in KPI_LEVELS.items():
                if kpi == "ulMcs" and zero_uplink:
                    row[kpi] = 0.0
                else:
                    row[kpi] = low if report == 0 else high
            if "puschSnr" in KPI_LEVELS:
                row["pusch_saturation_flag"] = 0
            rows.append(row)
    records = pd.DataFrame(rows)
    saturation_row = records.iloc[-1].copy()
    saturation_row["puschSnr"] = 63.5
    records = pd.concat([records, pd.DataFrame([saturation_row])], ignore_index=True)
    return records


def _make_radio_values(records, registry, radio_names):
    values = np.zeros((len(set(records["radio_window_id"])), len(radio_names)), dtype=float)
    column_index = {name: index for index, name in enumerate(radio_names)}
    for kpi in RADIO_SOURCE_KPIS:
        stats, _ = radio_statistics_from_records(
            records=records,
            value_col=kpi,
            window_col="radio_window_id",
            saturation_code=registry.saturation_code if kpi == "puschSnr" else None,
            std_ddof=0,
        )
        for suffix in ("mean", "std", "min", "max"):
            feature = f"{kpi}_{suffix}"
            values[:, column_index[feature]] = stats[f"{kpi}_{suffix}"].to_numpy(dtype=float)
    return values
