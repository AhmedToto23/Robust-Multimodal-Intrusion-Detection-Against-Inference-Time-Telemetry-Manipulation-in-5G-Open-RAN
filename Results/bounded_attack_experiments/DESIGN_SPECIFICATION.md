# Phase 2A Pilot Design Specification

Design version: `phase2a.v1`  
Status: frozen for foundation implementation only; no model inference is authorized in this phase.

## Scope and preservation

This design applies only to new artifacts under `Results/bounded_attack_experiments/`. Existing notebooks, datasets, checkpoints, attack configurations, attack results, and audit reports are read-only evidence.

The pilot evaluates bounded synthetic stress tests. It does not claim physical realism, protocol validity, or real-world O-RAN attack feasibility.

## Bound-source key

| Code | Meaning |
|---|---|
| `H` | Documented hard constraint or explicit validation check |
| `A` | Algebraic relationship implied by feature derivation |
| `F` | Flag-only plausibility check; verification only, not a physical limit |
| `E` | Training-only empirical range from checkpoint `feature_ranges_train_raw`; not a physical limit |

`R = 5` independent attack realizations are used for every configuration. A realization is uniquely identified by `(family, config_id, severity_id, realization_id, modality, target_block, stream_namespace)`. The same realization is reused across architectures and model seeds for paired comparisons; architecture and model seed are never seed inputs.

## Pilot grid summary

Expected evaluation count is:

```text
90 saved model runs × n_conditions × n_severities × R
```

Total pilot evaluations: `32,850`. If every paired prediction were stored, this would be `26,345,700` rows; this phase stores no model predictions.

| ID | Family | Model conditions | Severity count | Evaluations |
|---|---|---|---:|---:|
| C01 | bounded additive | network:network, multimodal:network | 3 | 2,700 |
| C02 | bounded additive | radio:radio, multimodal:radio | 3 | 2,700 |
| C03 | bounded multiplicative | network:network, multimodal:network | 4 | 3,600 |
| C04 | bounded multiplicative | radio:radio, multimodal:radio | 4 | 3,600 |
| C05 | protocol-share manipulation | network:network, multimodal:network | 3 | 2,700 |
| C06 | TCP flag consistency manipulation | network:network, multimodal:network | 3 | 2,700 |
| C07 | radio KPI recomputation | radio:radio, multimodal:radio | 3 | 2,700 |
| C08 | radio KPI recomputation | radio:radio, multimodal:radio | 3 | 2,700 |
| C09 | feature missingness | network:network, multimodal:network | 3 | 2,700 |
| C10 | radio KPI missingness | radio:radio, multimodal:radio | 3 | 2,700 |
| C11 | bounded sensor drift | network:network, multimodal:network | 3 | 2,700 |
| C12 | joint bounded sensor drift | multimodal:both | 3 | 1,350 |

## C01 — bounded additive network continuous perturbation

- Family: `bounded_additive`
- Target modality / block: network features in network and multimodal inputs
- Model conditions: `network:network`, `multimodal:network`
- Candidate features: `burst_cv`, `tcp_payload_mean`, `udp_len_mean`
- Severity levels: `s05=0.05`, `s10=0.10`, `s20=0.20` of feature-specific bound width
- Bound source: `E` training min/max; `H` nonnegative validation where documented
- Perturbation units: raw feature units
- Formula: `x' = clip(x + direction * s * (U - L), L, U)`
- `direction` is drawn from `{+1, -1}` per realization; selected features are drawn per realization.
- Realizations: `R=5`
- Stream identifiers: `family=bounded_additive`, `config_id=C01`, `severity_id={s05,s10,s20}`, `realization_id=r01..r05`, `modality=network`, `target_block=network`, `stream_namespace={subset,direction}`
- Expected evaluations: `2,700`

## C02 — bounded additive radio KPI-stat perturbation

- Family: `bounded_additive`
- Target modality / block: radio features in radio and multimodal inputs
- Model conditions: `radio:radio`, `multimodal:radio`
- Candidate features: `rsrq_mean`, `dlBler_mean`, `ulBler_mean`, `pcmax_mean`, `pucchSnr_mean`, `puschSnr_mean`
- Severity levels: `s05=0.05`, `s10=0.10`, `s20=0.20` of the intersection width between flag-only source range and training empirical range
- Bound source: `F` source-KPI plausibility flag; `E` training empirical range; `H` pusch saturation handling
- Perturbation units: raw source-KPI units; units are not otherwise documented
- Formula: `L = max(flag_low, train_min)`, `U = min(flag_high, train_max)`, `x' = clip(x + direction * s * (U - L), L, U)`
- `direction` is drawn per realization; selected features are drawn per realization. `puschSnr = 63.5` is never introduced.
- Realizations: `R=5`
- Stream identifiers: `family=bounded_additive`, `config_id=C02`, `severity_id={s05,s10,s20}`, `realization_id=r01..r05`, `modality=radio`, `target_block=radio`, `stream_namespace={subset,direction}`
- Expected evaluations: `2,700`

## C03 — bounded multiplicative network counts and volumes

- Family: `bounded_multiplicative`
- Target modality / block: network features in network and multimodal inputs
- Model conditions: `network:network`, `multimodal:network`
- Candidate features: `pkts`, `bytes`, `n_src`, `n_dst`, `n_sport`, `n_dport`, `tcp_payload_mean`, `udp_len_mean`
- Severity levels: `f050=0.50`, `f075=0.75`, `f125=1.25`, `f200=2.00`
- Bound source: `E` training min/max; `H` nonnegative validation; `A` integer/count semantics
- Perturbation units: dimensionless factor
- Formula: `x' = clip(x * factor, L, U)`; count-semantic features are rounded to integers before clipping.
- Selected features are drawn per realization.
- Realizations: `R=5`
- Stream identifiers: `family=bounded_multiplicative`, `config_id=C03`, `severity_id={f050,f075,f125,f200}`, `realization_id=r01..r05`, `modality=network`, `target_block=network`, `stream_namespace={subset}`
- Expected evaluations: `3,600`

## C04 — bounded multiplicative radio positive statistics

- Family: `bounded_multiplicative`
- Target modality / block: radio features in radio and multimodal inputs
- Model conditions: `radio:radio`, `multimodal:radio`
- Candidate features: `dlMcs_mean`, `dlMcs_min`, `dlMcs_max`, `pcmax_mean`, `pcmax_min`, `pcmax_max`, `pucchSnr_mean`, `pucchSnr_min`, `pucchSnr_max`, `puschSnr_mean`, `puschSnr_min`, `puschSnr_max`
- Severity levels: `f050=0.50`, `f075=0.75`, `f125=1.25`, `f200=2.00`
- Bound source: `F` source-KPI plausibility flag; `E` training empirical range; `A` integer source-type preservation for MCS/pcmax/pucchSnr extrema
- Perturbation units: dimensionless factor
- Formula: `L = max(flag_low, train_min)`, `U = min(flag_high, train_max)`, `x' = clip(x * factor, L, U)`
- Integer-source extrema are rounded before clipping. `puschSnr = 63.5` is never introduced.
- Realizations: `R=5`
- Stream identifiers: `family=bounded_multiplicative`, `config_id=C04`, `severity_id={f050,f075,f125,f200}`, `realization_id=r01..r05`, `modality=radio`, `target_block=radio`, `stream_namespace={subset}`
- Expected evaluations: `3,600`

## C05 — structured Network protocol-share manipulation

- Family: `protocol_share`
- Target modality / block: network features in network and multimodal inputs
- Model conditions: `network:network`, `multimodal:network`
- Target features: `tcp_frac`, `udp_frac`, `icmp_frac`, `other_frac`
- Severity levels: Dirichlet concentration `c08=8`, `c04=4`, `c02=2`; blend weight fixed at `w=0.5`
- Bound source: `H` each share in `[0,1]`; `A` protocol shares sum to one
- Perturbation units: dimensionless shares
- Formula: `q = (1 - w) * p + w * Dirichlet(c)`, followed by nonnegativity clipping and renormalization to sum one
- `gtp_frac` is intentionally not modified; packet-level recomputation is impossible without packet CSVs.
- Realizations: `R=5`
- Stream identifiers: `family=protocol_share`, `config_id=C05`, `severity_id={c08,c04,c02}`, `realization_id=r01..r05`, `modality=network`, `target_block=network`, `stream_namespace={value}`
- Expected evaluations: `2,700`

## C06 — TCP flag fraction consistency manipulation

- Family: `tcp_flag_consistency`
- Target modality / block: network features in network and multimodal inputs
- Model conditions: `network:network`, `multimodal:network`
- Target features: `syn_frac`, `synack_frac`, `rst_frac`, `fin_frac`, `ackonly_frac`
- Severity levels: cap fraction `u25=0.25`, `u50=0.50`, `u75=0.75` of `tcp_frac`
- Bound source: `H` each flag fraction in `[0,1]`; `A` each flag fraction `<= tcp_frac` and total flag share `<= tcp_frac`
- Perturbation units: dimensionless packet fractions
- Formula: `q = u * tcp_frac * Dirichlet(c=4)`; validate `q_j <= tcp_frac` and `sum(q) <= tcp_frac`
- `tcp_frac` itself is not modified in this configuration.
- Realizations: `R=5`
- Stream identifiers: `family=tcp_flag_consistency`, `config_id=C06`, `severity_id={u25,u50,u75}`, `realization_id=r01..r05`, `modality=network`, `target_block=network`, `stream_namespace={value}`
- Expected evaluations: `2,700`

## C07 — Radio KPI recomputation for MCS and pcmax

- Family: `radio_kpi_recompute`
- Target modality / block: radio features in radio and multimodal inputs
- Model conditions: `radio:radio`, `multimodal:radio`
- Source KPIs: `dlMcs`, `ulMcs`, `pcmax`
- Target derived features: all `mean`, `std`, `min`, `max` statistics for those KPIs
- Severity levels: report-unit magnitude `d1=1`, `d2=2`, `d4=4`
- Bound source: `F` flag-only source-KPI plausibility ranges; `A` integer source types and window-statistic recomputation
- Perturbation units: source-KPI report units; units are not otherwise documented
- Formula: perturb selected report-level values by `direction * d`, clip to source plausibility range, round to integer source type, then recompute window mean/std/min/max with `ddof=0`.
- All-zero uplink reports are preserved as a block and skipped.
- Realizations: `R=5`
- Stream identifiers: `family=radio_kpi_recompute`, `config_id=C07`, `severity_id={d1,d2,d4}`, `realization_id=r01..r05`, `modality=radio`, `target_block=radio`, `stream_namespace={subset,direction}`
- Required source data: report-level `radio_clean.csv` rows with scenario and window mapping
- Expected evaluations: `2,700`

## C08 — Radio KPI recomputation for BLER and SNR

- Family: `radio_kpi_recompute`
- Target modality / block: radio features in radio and multimodal inputs
- Model conditions: `radio:radio`, `multimodal:radio`
- Source KPIs: `dlBler`, `ulBler`, `puschSnr`
- Target derived features: all `mean`, `std`, `min`, `max` statistics for those KPIs
- Severity levels: BLER `d005=0.05`, `d010=0.10`, `d020=0.20`; puschSnr `d2=2`, `d5=5`, `d10=10` paired by level index
- Bound source: `F` flag-only source-KPI plausibility ranges; `H` pusch saturation exclusion; `A` window-statistic recomputation
- Perturbation units: source-KPI report units; units are not otherwise documented
- Formula: perturb selected valid report-level values by `direction * d`, clip to plausibility range, preserve NaNs, exclude `puschSnr == 63.5`, then recompute window statistics.
- Realizations: `R=5`
- Stream identifiers: `family=radio_kpi_recompute`, `config_id=C08`, `severity_id={d005,d010,d020}`, `realization_id=r01..r05`, `modality=radio`, `target_block=radio`, `stream_namespace={subset,direction}`
- Required source data: report-level `radio_clean.csv` rows with scenario and window mapping
- Expected evaluations: `2,700`

## C09 — Network feature missingness

- Family: `feature_missingness`
- Target modality / block: network features in network and multimodal inputs
- Model conditions: `network:network`, `multimodal:network`
- Candidate features: all 29 network features
- Severity levels: `frac10`, `frac25`, `frac50`; realized counts `ceil(frac * 29) = 3, 8, 15`
- Bound source: `A` feature-count severity; `H` no NaN/inf rule applies before attack only
- Perturbation units: number of features set missing
- Formula: set selected raw feature cells to `NaN`; saved preprocessing then median-imputes them.
- Missingness is deliberately feature-level and relation-breaking; it tests imputation sensitivity, not sensor-failure semantics.
- Realizations: `R=5`
- Stream identifiers: `family=feature_missingness`, `config_id=C09`, `severity_id={frac10,frac25,frac50}`, `realization_id=r01..r05`, `modality=network`, `target_block=network`, `stream_namespace={subset}`
- Expected evaluations: `2,700`

## C10 — Radio KPI missingness with recomputation

- Family: `feature_missingness`
- Target modality / block: radio features in radio and multimodal inputs
- Model conditions: `radio:radio`, `multimodal:radio`
- Source KPIs: `rsrq`, `dlMcs`, `ulMcs`, `dlBler`, `ulBler`, `pcmax`, `pucchSnr`, `puschSnr`
- Severity levels: `k2`, `k4`, `k6` source KPIs set missing
- Bound source: `A` KPI-count severity; `F` pusch saturation handling; `A` recomputation
- Perturbation units: number of source KPIs set missing
- Formula: set selected report-level KPI values to `NaN`, preserve existing NaNs and pusch saturation exclusion, then recompute window statistics.
- Realizations: `R=5`
- Stream identifiers: `family=feature_missingness`, `config_id=C10`, `severity_id={k2,k4,k6}`, `realization_id=r01..r05`, `modality=radio`, `target_block=radio`, `stream_namespace={subset}`
- Required source data: report-level `radio_clean.csv` rows with scenario and window mapping
- Expected evaluations: `2,700`

## C11 — Network bounded sensor drift

- Family: `bounded_drift`
- Target modality / block: network features in network and multimodal inputs
- Model conditions: `network:network`, `multimodal:network`
- Candidate features: `pkts`, `bytes`, `tcp_payload_mean`, `udp_len_mean`
- Severity levels: `s05=0.05`, `s10=0.10`, `s20=0.20` of training empirical range width
- Bound source: `E` training min/max; `H` nonnegative validation
- Perturbation units: raw feature units accumulated across scenario-ordered windows
- Formula: `x_t' = clip(x_t + direction * s * (U - L) * progress_t, L, U)`, where `progress_t` is the within-scenario order percentile.
- Scenario order uses `row_index` from `Results/split_manifest.csv`; labels are not used.
- Realizations: `R=5`
- Stream identifiers: `family=bounded_drift`, `config_id=C11`, `severity_id={s05,s10,s20}`, `realization_id=r01..r05`, `modality=network`, `target_block=network`, `stream_namespace={subset,direction}`
- Expected evaluations: `2,700`

## C12 — Joint bounded sensor drift

- Family: `bounded_drift`
- Target modality / block: both network and radio blocks in multimodal inputs only
- Model conditions: `multimodal:both`
- Network features: `pkts`, `bytes`, `tcp_payload_mean`, `udp_len_mean`
- Radio KPIs: `rsrq`, `pcmax`, `pucchSnr`, with all derived `mean/std/min/max` statistics targeted after recomputation
- Severity levels: `s05=0.05`, `s10=0.10`, `s20=0.20` of feature/KPI bound width
- Bound source: `E` network training min/max; `F` radio flag-only plausibility ranges; `A` recomputation
- Perturbation units: raw feature/KPI units
- Formula: independent bounded drift per block with signs coupled by a correlation stream; radio report values are recomputed into window statistics.
- Realizations: `R=5`
- Stream identifiers: `family=bounded_drift`, `config_id=C12`, `severity_id={s05,s10,s20}`, `realization_id=r01..r05`, `modality=multimodal`, `target_block=both`, `stream_namespace={subset,correlation,direction}`
- Expected evaluations: `1,350`

## Excluded methods

| Method | Reason for exclusion |
|---|---|
| Packet-level network recomputation | Original packet CSVs are absent; only derived 1 s window features are available. |
| Physical radio bounds from units | KPI units are not documented; only flag-only plausibility ranges and empirical training ranges are available. |
| Protocol-valid 5G/O-RAN attacks | No protocol semantics, UE mapping, or deployment constraints are documented in the repository. |
| UE-level cross-sensor correlation | Network and radio alignment is UTC-second level and does not establish packet-to-UE correspondence. |
| True temporal-model attacks | CNN/LSTM/GRU use feature-column representations, not genuine temporal sequences. |
| Unbounded z-space attacks | They are outside the bounded-suite objective and can create physically inconsistent values. |

## Readiness decision

The pilot grid is frozen for foundation implementation. It uses only documented hard constraints, algebraic relationships, flag-only checks, and training-only empirical ranges, with no physical-validity claim.
