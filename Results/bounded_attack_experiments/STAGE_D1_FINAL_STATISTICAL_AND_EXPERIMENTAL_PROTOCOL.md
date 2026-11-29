# Stage D.1 Final Statistical and Experimental Protocol

Status: finalized documentation-only protocol  
Prepared from: Stage C custodian-readiness document, Stage D.1 decisions supplied in this task, frozen design documentation, original attack report, and static attack-audit artifacts  
Scope: `Results/bounded_attack_experiments/`  
Protocol ID: `stage_d1.v1`

**Documentation approval does not authorize execution.**

This protocol does not approve or trigger data access, checkpoint loading, model training, inference, attacks, pilots, full-grid runs, tests, notebook execution, trust provisioning, replay-registry initialization, or experiment-runner enablement. No Stage D.1 independent review or experimental validation has occurred.

Original study artifacts and all historical results are preserved as read-only evidence. Stage D.1 outputs, if ever separately authorized, must be written to new, clearly identified Stage D.1 artifact paths and must not overwrite `Results/inference_time_attacks/`, `Results/inference_time_attacks_release/`, `Results/attack_audit/`, notebooks, datasets, checkpoints, frozen configurations, or Member 4 artifacts.

---

## 0. Evidence basis and status vocabulary

This document was prepared without modifying existing files and without executing source, notebooks, tests, inference, attacks, training, or experiments. Existing Stage D.1 documentation was searched; no prior `STAGE_D1*` or `Stage D.1` document existed at creation time. Naming and organization follow `STAGE_C_CUSTODIAN_DEPLOYMENT_READINESS.md`.

| Status label | Meaning in this document |
|---|---|
| Verified from source or documentation | Current source or existing documentation contains the referenced behavior or statement. This is not runtime evidence. |
| Verified from static artifact inspection | Existing static result artifacts support the described structure or count. No execution was performed. |
| Reported but not independently reproduced | A prior report or log states the claim, but Stage D.1 documentation did not reproduce it. |
| Requires separate approval | The action is outside documentation authority and needs explicit written authorization. |
| Requires deployment evidence | The control depends on filesystem, custody, platform, logging, or runtime configuration outside repository source. |
| Not verifiable under current restrictions | The question requires prohibited execution, real artifact access, external evidence, or independent review not performed here. |

Relevant existing evidence:

- Stage C verdict: Stage B.2 source closure PASS; production readiness NO-GO (`STAGE_C_CUSTODIAN_DEPLOYMENT_READINESS.md:7`, `:138-140`).
- Stage C explicitly states that documentation does not provision trust, access artifacts, execute attacks/inference, or enable the runner (`STAGE_C_CUSTODIAN_DEPLOYMENT_READINESS.md:9`).
- Frozen design applies only to new artifacts under `Results/bounded_attack_experiments/`; original notebooks, datasets, checkpoints, configurations, results, and audit reports are read-only evidence (`DESIGN_SPECIFICATION.md:6-10`).
- The frozen design states no physical realism, protocol validity, or real-world O-RAN feasibility claim (`DESIGN_SPECIFICATION.md:10`).
- Current release evidence reports 6 architectures, 3 modalities, 5 seeds, 22 attack configurations, 5 conditions, 90 clean reproduction runs, and 802 test windows (`README.md:59-74`; `Results/inference_time_attacks_release/attack_report.md:9`).
- The current test set has **7 scenarios: 6 attack scenarios and 1 benign scenario**. The benign window count is 229, so one false positive changes FPR by `1/229` (`Results/attack_audit/ATTACK_STATISTICAL_ANALYSIS.md:5`, `:63-90`; `Results/attack_audit/ATTACK_IMPLEMENTATION_AUDIT.md:93`).
- Capture date/session is confounded with class; scenario-based splitting does not eliminate that confounding (`Results/inference_time_attacks_release/attack_report.md:158-163`; `Results/attack_audit/ATTACK_STATISTICAL_ANALYSIS.md:93-100`).
- CNN/LSTM/GRU in the original study use feature-column representations, not genuine temporal sequences (`Results/inference_time_attacks_release/attack_report.md:160`; `Results/attack_audit/ATTACK_IMPLEMENTATION_AUDIT.md:117`).
- Historical statistics are descriptive under current constraints: scenario-cluster bootstrap is unstable with 7 clusters and one benign cluster; window-level confidence intervals are inappropriate (`Results/attack_audit/ATTACK_STATISTICAL_ANALYSIS.md:18`, `:63-100`).

---

## 1. Frozen Stage D.1 decisions

The following decisions are final for this protocol and must not be silently changed.

| Decision | Frozen status | Consequence |
|---|---|---|
| Existing dataset only | Final | No new capture, external dataset, synthetic session generation, relabeling, or test-driven dataset expansion is authorized. Use only the existing scenario-grouped dataset and split provenance. |
| Preserve original study and historical results | Final | Original notebooks, datasets, checkpoints, attack configurations, `Results/inference_time_attacks/`, `Results/inference_time_attacks_release/`, and `Results/attack_audit/` remain read-only historical evidence. |
| Synthetic attack track | Final | Retain label-independent standardized-feature stress tests as a reproducible comparison track. Do not interpret them as physical attacks. |
| Domain-constrained attack track | Final | Add feature-space perturbations constrained by documented hard bounds, algebraic relationships, plausibility flags, and training-only empirical ranges. These remain feature-space perturbations, not validated physical telemetry attacks. |
| Tabular model track | Final | Evaluate feature-vector/tabular and feature-column model representations separately from genuine temporal sequence models. No temporal robustness claims may arise from feature-column CNN/LSTM/GRU results. |
| Genuine temporal model track | Final | Temporal models require genuine timestamped sequences with documented ordering, sampling, sequence construction, and scenario/session-grouped splits. If such sequences are not available, the temporal track is `NOT VERIFIABLE` and must not be executed or claimed. |
| Scenario/session uncertainty | Final | The primary uncertainty unit is scenario or scenario-session cluster, not individual windows and not attack configurations. |
| One benign test scenario | Final | Current test evidence has one benign scenario; benign FPR and false-positive conclusions remain descriptive and single-scenario limited. |
| Execution authorization | Final | This protocol is documentation only. Any execution requires separate written authorization and all Stage C custody/deployment prerequisites. |

---

## 2. Research questions and falsifiability

Stage D.1 retains the original research questions and extends them to the two new attack/model tracks. Every question is descriptive unless enough independent scenario/session clusters and separate authorization exist for stronger inferential wording.

| ID | Research question | Primary outcome | Falsifiability / decision rule | Claim boundary |
|---|---|---|---|---|
| RQ1 | Which architecture is most sensitive to network manipulation? | Mean negative change in macro-F1 under matched network-target conditions. | Ranking is not accepted if confidence regions overlap materially or if leave-one-scenario-out reverses the ordering. | Descriptive within the approved dataset, track, and attack set. |
| RQ2 | Which architecture is most sensitive to radio manipulation? | Mean negative change in macro-F1 under matched radio-target conditions. | Same as RQ1. | Descriptive; no physical radio-layer claim. |
| RQ3 | Does manipulating one sensor affect multimodal performance? | Clean versus attacked macro-F1, recall, and flip rate per modality target. | Claim requires consistent negative deltas across scenarios/sessions, not only pooled windows. | Conditional on this dataset and attack construction. |
| RQ4 | Is network manipulation more damaging than radio manipulation? | Paired difference between network-target and radio-target degradation within architecture/track/seed/cluster. | General claim rejected if direction reverses by architecture, track, or scenario cluster. | Historical release reported network larger on average; not generalized as a law. |
| RQ5 | Does manipulating both sensors increase degradation beyond the worse single-sensor condition? | Both-sensor delta minus worse single-sensor delta. | Claim requires consistent direction under cluster-level uncertainty. | Historical result was descriptive only. |
| RQ6 | Which architecture maintains the highest attack recall and lowest evasion success rate? | Attack recall, FPR, and ESR with denominators shown. | ESR ranking rejected if denominators differ materially or clean recall differs materially. | ESR is conditional on clean detection; must be reported with recall and clean recall. |
| RQ7 | Does clean-data performance predict robustness? | Spearman or rank correlation between clean macro-F1 and attacked macro-F1. | With small architecture counts, report only as weak descriptive association. | No causal or general predictive claim. |
| RQ8 | Do conclusions change between synthetic standardized-feature attacks and domain-constrained feature-space attacks? | Paired difference in degradation between tracks under matched target block and severity rank. | Track-specific claim requires matched conditions and consistent direction; otherwise report divergence as track dependence. | Domain-constrained means feature-space plausibility constraints, not physical attack validity. |
| RQ9 | Do genuine temporal models show different sensitivity from tabular/feature-column models? | Paired or matched degradation difference where architecture/track pairing is defensible; otherwise descriptive comparison. | Temporal claim requires genuine timestamped sequences and scenario/session-preserving construction. If unavailable, answer is `NOT VERIFIABLE`. | Feature-column CNN/LSTM/GRU do not answer this question. |
| RQ10 | Is multimodal degradation conditional on target block and attack track? | Multimodal versus unimodal degradation difference under matched target blocks. | General superiority claim rejected unless robust across architecture, track, cluster, and clean-baseline adjustment. | Only conditional descriptive conclusions allowed. |
| RQ11 | How sensitive are benign-side conclusions to the single benign scenario? | FPR and benign-window flip rate under leave-one-scenario-out and attack-only analyses. | Any benign-side generalization claim is rejected under current one-benign-scenario evidence. | FPR resolution is `1/229`; single-scenario estimate only. |
| RQ12 | How sensitive are conclusions to aggregation and multiplicity choices? | Equal-configuration versus equal-family weighting; pooled versus cluster-level estimates; Holm/BH adjusted versus unadjusted findings. | Claim is robust only if direction survives pre-specified sensitivity analyses. | Report adjusted results as primary; unadjusted results as diagnostic only. |

---

## 3. Experimental design

### 3.1 Overall structure

| Element | Frozen design |
|---|---|
| Dataset | Existing dataset only; preserve scenario grouping, split manifest, feature manifests, preprocessing provenance, and scenario/session metadata. |
| Test-set disclosure | Current test set: 7 scenarios, 6 attack and 1 benign; 802 windows; benign scenario has 229 windows. |
| Baseline | Clean predictions must be reproduced before attack evaluation. Saved clean predictions may be used only as a reproduction gate, not for selection. |
| Selection rule | No model, threshold, attack, severity, subset, realization, or statistical rule may be selected using test performance. |
| Pairing | Clean and attacked predictions must be paired at the same window/sample id. |
| Label independence | Attack construction must not use labels, predictions, thresholds, or evaluation outcomes. |
| Output isolation | Stage D.1 outputs must be new artifacts under an explicit Stage D.1 output directory; historical artifacts remain untouched. |
| Authorization | No Stage D.1 execution until separate approval and Stage C custody/deployment prerequisites are satisfied. |

### 3.2 Attack tracks

| Track | Status | Definition | Required controls | Allowed claims |
|---|---|---|---|---|
| S — synthetic standardized-feature | Final | Label-independent perturbations in standardized feature space, including the original 8 families / 22 configurations and documented streams. | Fixed seed, fixed threshold for historical reproduction, paired rows, untargeted block unchanged, scenario/session metadata retained, no clipping unless declared as a new preset. | Synthetic stress-test sensitivity only. |
| D — domain-constrained feature-space | Final | Perturbations constrained by documented hard constraints (`H`), algebraic relations (`A`), plausibility flags (`F`), and training-only empirical ranges (`E`) as defined in `DESIGN_SPECIFICATION.md:12-21`. | Constraint provenance per feature/config; raw-domain feasibility record; no use of test-derived ranges; no protocol change after test access. | Domain-constrained feature-space sensitivity only; not validated physical telemetry attacks. |
| Physical O-RAN attack | Excluded | Protocol-equipment, radio-access, transport, or UE-level attack implementation. | Not available in Stage D.1. | None. Do not claim physical attack validity. |

The domain-constrained track must preserve the distinction between:

- `H`: documented hard constraint or validation check;
- `A`: algebraic relationship implied by feature derivation;
- `F`: flag-only plausibility check, not a physical limit;
- `E`: training-only empirical range, not a physical limit.

`F` and `E` constraints must never be described as protocol-valid or physically achievable. A domain-constrained perturbation is a plausibility-bounded software perturbation in feature space.

### 3.3 Model tracks

| Track | Status | Definition | Required evidence | Allowed claims |
|---|---|---|---|---|
| T — tabular / feature-column | Final | Feature-vector models and feature-column CNN/LSTM/GRU representations evaluated per window. | Feature order, preprocessing identity, checkpoint identity, clean reproduction gate. | Tabular or feature-column robustness only. |
| Q — genuine temporal sequence | Final but conditional | Models that consume ordered timestamped sequences with explicit sequence length, time step, sampling rule, and session/scenario grouping. | Timestamped-sequence manifest; ordering proof; leakage-safe sequence construction; train/validation/test split by scenario/session; model input contract showing genuine time axis. | Temporal robustness only if all evidence is present. |
| Feature-column LSTM/GRU as temporal evidence | Prohibited | Treating per-window feature columns as a time axis. | None accepted. | None. |

If genuine timestamped sequences are unavailable or cannot be proven, RQ9 must be reported as `NOT VERIFIABLE UNDER CURRENT RESTRICTIONS`. No feature-column model may be renamed or reinterpreted as temporal.

### 3.4 Conditions and matched comparisons

The canonical conditions remain:

1. `network:network`
2. `radio:radio`
3. `multimodal:network`
4. `multimodal:radio`
5. `multimodal:both`

Cross-sensor conditions for unimodal models are not applicable because the input block is absent. Multimodal attacks must change only the targeted block; the untargeted block must remain bit-identical to clean input for that sample. Track comparisons must be matched on architecture, modality, target block, severity rank, realization namespace, and scenario/session cluster wherever possible. Unmatched comparisons are diagnostic only.

### 3.5 Randomness and realization control

- Historical reproduction retains attack seed `20260` and fixed threshold `0.5` (`attack_configuration.json:4-5`).
- Frozen design uses `R = 5` realizations per configuration with realization identity based on `(family, config_id, severity_id, realization_id, modality, target_block, stream_namespace)` (`DESIGN_SPECIFICATION.md:21`).
- Architecture and model seed must never be attack RNG inputs.
- Synthetic and domain-constrained tracks must use distinct, documented stream namespaces; accidental stream aliasing must be reported.
- Historical stream aliasing is known for generic bias/noise/corruption streams (`Results/attack_audit/ATTACK_IMPLEMENTATION_AUDIT.md:109`); new Stage D.1 tracks must either avoid it or disclose it as a limitation.
- Each run must record seed, RNG algorithm, library/version, stream namespace, realization id, and configuration hash.

### 3.6 Execution phases, if separately authorized

| Phase | Purpose | Gate |
|---:|---|---|
| 0 | Approve protocol, statistical plan, claim boundaries, and ownership. | Written approval; documentation approval alone is insufficient for execution. |
| 1 | Verify original artifact hashes, split integrity, clean reproduction capability, and Stage C security prerequisites. | Custodian/deployment evidence and separate approval. |
| 2 | Run synthetic tabular track. | Separate execution approval. |
| 3 | Run domain-constrained tabular track. | Constraint provenance approved before test access. |
| 4 | Run genuine temporal track only if timestamped-sequence evidence is approved. | Temporal sequence manifest and separate approval. |
| 5 | Produce Stage D.1 analysis pack and claim-boundary review. | Independent review before publication-facing use. |

No phase in this table has been performed.

### 3.7 Required output artifacts, if execution is later approved

| Artifact | Requirement |
|---|---|
| Run manifest | Protocol id, approval id, track, model track, architecture, modality, seed, condition, attack config, severity, realization, hashes, environment. |
| Per-window predictions | Clean and attacked probabilities and decisions paired by sample id; full precision retained. |
| Scenario/session table | Scenario id, class, session/capture metadata where available, window ids, cluster id. |
| Constraint provenance | Per domain-constrained feature/config: bound source code (`H/A/F/E`), value, and approval record. |
| Metric tables | Per-window, per-group, per-seed, per-scenario/session, condition-level, track-level, and architecture-level metrics. |
| Statistical analysis pack | Estimands, bootstraps, corrections, sensitivity analyses, random seeds, software versions. |
| Integrity record | Hashes, write timestamps, output directory immutability evidence, and reconciliation report. |
| Claim-boundary memo | Allowed and prohibited wording under Section 6. |

Historical AUC reconstruction discrepancies arose from `%.7g` probability serialization (`Results/attack_audit/ATTACK_IMPLEMENTATION_AUDIT.md:98-105`). Stage D.1 outputs, if ever produced, must retain full-precision probabilities and compute rank-based metrics from unrounded values.

---

## 4. Statistical methodology

### 4.1 Units of analysis

The hierarchy is:

```text
scenario / scenario-session cluster
  -> windows
    -> clean vs attacked paired observations
      -> attack configurations and realizations
        -> architecture / model seed
```

| Unit | Use | Restriction |
|---|---|---|
| Window | Paired prediction and descriptive per-window metrics. | Never treat 802 windows as independent scientific samples. |
| Attack configuration / realization | Repeated stress conditions within a seed/cluster. | Not independent seeds or scenarios; do not use as primary inferential unit. |
| Model seed | Checkpoint variability only. | Does not capture scenario, session, or real-world attack variability. |
| Scenario / scenario-session cluster | Primary uncertainty unit for bootstrap or mixed-effects analysis. | Current test set has only 7 clusters and one benign cluster; intervals are descriptive. |
| Architecture | Descriptive comparison unit with very small n. | No strong ranking claim without robust cluster-level evidence. |

### 4.2 Primary estimands

For each matched cell `(track, model_track, architecture, modality, condition, attack family/config)`:

- `Δ macro-F1 = macro-F1_attacked - macro-F1_clean`
- `Δ recall`
- `Δ FPR`
- `Δ probability`, signed and absolute, with class conditioning
- `flip rate`
- `ESR`, with numerator, denominator, clean recall, and attack recall reported
- `worst-case degradation` under pre-declared severity/config grouping

All deltas must retain direction and be reported with clean and attacked values, not only differences.

### 4.3 Primary uncertainty analysis

The primary method is cluster-level resampling over scenario or scenario-session clusters, preserving within-cluster window dependence.

- Report cluster bootstrap percentile intervals with explicit cluster count and cluster identities.
- With the current seven-scenario test set, intervals are descriptive only.
- If scenario-session clusters are available, resample at the scenario-session level; do not overwrite repeated sessions under a single scenario value.
- For temporal sequences, resample whole sequences/sessions, not individual time steps or windows.
- Provide attack-only and all-scenario analyses separately; never hide the single benign scenario inside pooled results.
- Provide leave-one-scenario-out sensitivity for all primary RQs.

A mixed-effects model with random effects for scenario/session and, where defensible, model seed may be reported as a secondary sensitivity analysis. It does not remove confounding between class and capture session.

### 4.4 Secondary seed-level analysis

Seed-level paired t-tests may be reported for checkpoint variability only.

- Historical analysis used 5 seeds and Holm adjustment across 30 tests (`Results/attack_audit/ATTACK_STATISTICAL_ANALYSIS.md:20-61`).
- Wilcoxon and sign tests with n=5 are underpowered; smallest achievable two-sided sign-test p is `0.0625` (`Results/attack_audit/ATTACK_STATISTICAL_ANALYSIS.md:14-16`).
- Seed-level confidence intervals must not be presented as scenario or population uncertainty.

### 4.5 Multiple comparisons

Primary families must be declared before test access:

1. Architecture sensitivity family: RQ1, RQ2, RQ6.
2. Modality composition family: RQ3, RQ4, RQ5.
3. Track-comparison family: RQ8, RQ9, RQ10.
4. Benign-side family: RQ11.
5. Aggregation sensitivity family: RQ12.

Use Holm correction within each declared family as primary. Benjamini-Hochberg may be reported as a sensitivity analysis but not substituted after seeing results. Unadjusted p-values are diagnostic only.

### 4.6 Weighting and aggregation

Report both:

- configuration-weighted degradation, matching the historical 22-configuration aggregation; and
- family-weighted degradation, giving equal weight to attack families.

Historical family averaging was unequal because families have different severity counts (`Results/attack_audit/ATTACK_IMPLEMENTATION_AUDIT.md:113`). Stage D.1 must disclose any weighting choice. Attack configurations within seed are averaged before seed-level statistics; they are not independent experimental units (`Results/attack_audit/ATTACK_STATISTICAL_ANALYSIS.md:8`).

### 4.7 Sensitivity analyses

Required sensitivity analyses, if execution is later approved:

- leave-one-scenario-out;
- attack scenarios only versus all scenarios;
- seed-level versus scenario-cluster uncertainty;
- configuration-weighted versus family-weighted aggregation;
- domain-constrained versus synthetic track paired differences;
- tabular versus genuine temporal track, only with matched evidence;
- ESR with denominator and clean-recall adjustment;
- FPR with explicit `1/229` resolution and single-benign-scenario disclosure;
- full-precision versus rounded probability recomputation as a diagnostic, not as the primary metric source.

### 4.8 Statistical decision rules

- A claim is descriptive if it holds on pooled means but not under cluster sensitivity.
- A claim is conditional if it holds across scenarios/sessions but only for one architecture, track, or condition.
- A claim is not supported if it reverses under leave-one-scenario-out, is driven by one benign scenario, depends on window-level pseudo-replication, or relies on post-hoc selection.
- No claim of causal attack-specific behavior is supported while class and capture session are confounded.

---

## 5. Member 3 / Member 4 responsibility boundary

| Area | Member 3 responsibility | Member 4 responsibility | Interface requirement |
|---|---|---|---|
| Attack definitions and constraints | Own attack families, synthetic track, domain-constrained feature-space definitions, RNG, and attack evaluation. | Not owner of Member 3 attacks. | Attack outputs must not modify defense artifacts. |
| Bounded framework | Own bounded attack framework and Stage D.1 protocol artifacts. | May review interfaces and hardened evaluation dependencies. | No merge of workstreams without explicit interface requirements. |
| Checkpoint trust and replay | Own source primitives under Stage B.2. | May audit custody/deployment interfaces. | No local trust generation; Stage C prerequisites remain separate. |
| Evaluator integration | Own adapter-facing attack/evaluation requirements. | Own trust-aware defense, trust estimation, adaptive fusion, sensor disagreement, modality dropout defense, and uncertainty/abstention. | Member 4 mechanisms must not be modified by Stage D.1; any defense-effect analysis requires explicit interface approval. |
| Publication wording | Member 3 prepares bounded, evidence-matched wording. | Member 4/independent owners review claims touching defense behavior. | No publication claim may imply Member 4 validation from Member 3 static or synthetic evidence. |

This document does not change either workstream, recommend merging them, or authorize modifications to Member 4 files.

---

## 6. Claim boundaries

### 6.1 Allowed claims

If future evidence is separately authorized and passes independent review:

- “Synthetic, label-independent standardized-feature attacks reduce macro-F1/recall in this dataset under this attack grid.”
- “Domain-constrained feature-space attacks produce these measured effects under documented `H/A/F/E` constraints.”
- “Feature-column CNN/LSTM/GRU results are tabular/feature-column evidence only.”
- “Genuine temporal model results, if produced, apply only to documented timestamped sequences.”
- “Multimodal degradation is conditional on architecture, target block, attack track, scenario/session cluster, and clean baseline.”
- “Current benign FPR estimates are based on one benign scenario and are descriptive only.”

### 6.2 Prohibited claims

No Stage D.1 output may claim:

- validated physical 5G/O-RAN attack feasibility;
- protocol-conformant radio or transport manipulation from feature-space perturbations;
- general robustness certification;
- general multimodal superiority;
- generalization beyond the existing dataset and frozen split;
- temporal robustness from feature-column CNN/LSTM/GRU;
- causal attack-specific effects while scenario/session and class are confounded;
- scenario or population uncertainty from window-level confidence intervals;
- production readiness from synthetic tests or source-level review;
- independent review or experimental validation on the basis of this protocol document.

### 6.3 Distinguishing domain-constrained from physical attacks

Domain-constrained perturbations are software manipulations of feature values bounded by documented constraints. They do not demonstrate that a real adversary can inject, forge, replay, or alter telemetry in a deployed O-RAN system. Flags and empirical ranges are plausibility aids, not physical feasibility proofs.

### 6.4 Distinguishing tabular from temporal evidence

A feature-column LSTM/GRU/CNN is not a temporal model for this protocol. A temporal model must consume genuine timestamped sequences where time ordering, sampling cadence, sequence boundaries, and session grouping are documented and preserved across splits.

---

## 7. Completion criteria

### 7.1 Protocol completion criteria

Stage D.1 documentation is complete when:

- this document exists at the exact required path;
- all frozen decisions, research questions, design, statistical methodology, claim boundaries, completion criteria, and checklist are present;
- the seven-scenario / one-benign-scenario limitation is explicit;
- domain-constrained perturbations are distinguished from physical attacks;
- genuine temporal sequence requirements are explicit;
- Member 3 / Member 4 boundaries are preserved;
- documentation approval is explicitly not execution authorization;
- no existing source, notebook, dataset, checkpoint, result, or Member 4 artifact was modified.

### 7.2 Future experimental completion criteria

Future Stage D.1 experimental work, if separately authorized, is complete only when:

- clean reproduction gate passes under the approved protocol;
- original artifacts are proven unchanged;
- run manifests, hashes, seeds, environment records, and output inventories are complete;
- all attack configs and constraints have provenance;
- all clean/attacked predictions remain paired and full precision;
- scenario/session cluster analyses and required sensitivity analyses are complete;
- multiple-comparison families and corrections match this protocol;
- temporal results, if any, have genuine timestamped-sequence evidence;
- claim-boundary review is signed by an independent reviewer;
- no claim exceeds Section 6.

Failure of any criterion yields `INCOMPLETE` or `NOT VERIFIABLE`, not PASS.

---

## 8. Independent review checklist

No item below has been completed by this documentation task. All review statuses are pending.

| ID | Checklist item | Required evidence | Review status |
|---|---|---|---|
| IR-01 | Protocol authority and execution boundary | Written approval distinguishing documentation approval from execution authorization. | Pending independent review. |
| IR-02 | Original study preservation | Hashes and read-only evidence that original notebooks, datasets, checkpoints, configurations, predictions, and reports are unchanged. | Pending independent review. |
| IR-03 | Dataset and split integrity | Existing dataset only; scenario-grouped split manifest; no test-driven selection. | Pending independent review. |
| IR-04 | Seven-scenario disclosure | Explicit record of 7 test scenarios, 6 attack and 1 benign; 229 benign windows; FPR resolution `1/229`. | Pending independent review. |
| IR-05 | Scenario/session confounding | Documentation that class and capture session remain confounded and no causal claim is made. | Pending independent review. |
| IR-06 | Research question registration | All RQ1-RQ12 frozen before test access; no post-hoc rewording. | Pending independent review. |
| IR-07 | Synthetic track controls | Label independence, fixed seed, paired rows, untargeted-block identity, and known stream aliasing disclosure. | Pending independent review. |
| IR-08 | Domain-constrained provenance | Per-feature/per-config `H/A/F/E` source; no test-derived ranges; no physical-validity wording. | Pending independent review. |
| IR-09 | Tabular/temporal separation | Feature-column models not described as temporal; genuine temporal track has timestamped-sequence evidence. | Pending independent review. |
| IR-10 | RNG and realization control | Seeds, stream namespaces, realization ids, library versions, and architecture/model-seed exclusion recorded. | Pending independent review. |
| IR-11 | Clean reproduction gate | 100% approved reproduction condition; saved predictions used only as gate. | Pending independent review. |
| IR-12 | Metric definitions | Macro-F1, recall, FPR, FNR, AUC/AP, flip rate, probability shift, ESR numerator/denominator, and clean/attacked values recorded. | Pending independent review. |
| IR-13 | Statistical units | Windows not treated as independent samples; cluster bootstrap or mixed-effects analysis uses scenario/session clusters. | Pending independent review. |
| IR-14 | Seed uncertainty wording | Seed-level intervals labeled checkpoint variability only. | Pending independent review. |
| IR-15 | Multiple comparisons | Pre-declared families; Holm primary; BH/unadjusted only as diagnostics. | Pending independent review. |
| IR-16 | Sensitivity analyses | Leave-one-scenario-out, attack-only, equal-family weighting, track comparison, ESR denominator, and benign-scenario analyses completed. | Pending independent review. |
| IR-17 | Output integrity | Full-precision probabilities, hashes, manifests, environment, and reconciliation records complete. | Pending independent review. |
| IR-18 | Member boundary | No Member 4 file modified; no defense claim implied from Member 3 evidence. | Pending independent review. |
| IR-19 | Stage C prerequisites | Custodian, POSIX, replay, evaluator, and authorization requirements satisfied under separate approval. | Pending independent review. |
| IR-20 | Claim-boundary approval | Publication-facing wording checked against Section 6. | Pending independent review. |

---

## 9. Final boundary statement

Stage D.1 finalizes the statistical and experimental protocol only. It preserves the original study, records all required decisions, and defines what evidence would be needed before stronger conclusions could be considered. It does not authorize execution, does not establish production readiness, does not provision trust, does not validate attacks, and does not constitute independent review.

END OF STAGE D.1 PROTOCOL
