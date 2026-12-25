# Erratum -- post-RC2 documents (standalone; the documents it refers to are preserved unchanged)
Applies to: `experiment_8_closure_record.md`, `experiment_1_proposal.md`, `experiment_1_review_brief.md` (and, for item 3, `experiment_8_analyst_notes.md` line 13). **None of them was edited.** Where this erratum and those documents differ in wording, this erratum governs. Status unchanged by this file: Experiment 8 is closed with **C0 as the primary selection for all eight architectures** (C1 = predefined secondary comparison only); **Experiment 1 is neither approved nor executed**; no approval file for it exists.

## 1. Runtime figures are extrapolations, not bounds or confidence intervals
Affected wording: proposal line 42 ("low 1.1 / mean 2.9 / high 6.5") and the surrounding "about 2.9 CPU-hours"; review brief lines 32-33 and 43 (columns/phrases "upper bound", "1.1-6.5 h", "1.5-8.6 h", "2.9 h to 3.8 h"); proposal and brief mentions of refits (about 0.7 h).
Correct reading:
- **The only measured timings** are Table A of the review brief: Experiment 8, configuration C0, multimodal input, L=10, 10 fits per architecture, one CPU thread of the authoring sandbox.
- **Every other runtime figure** (CV totals, "low/mean/high", "ratio" vs "upper bound" columns, the +-30% remark, the refit figure) is an **extrapolation under stated assumptions** (brief assumptions A1-A4: network/radio inputs cost the same as multimodal; 75 fits per architecture and L; epochs and cap behaviour as in Table A; L=5 cost either scaled by a stored micro-benchmark ratio or set equal to L=10).
- "Low"/"high" mean only "the assumptions applied to each architecture's fastest/slowest measured fit". "Upper bound" means only "the scenario in which L=5 costs the same as L=10". Neither is a guaranteed maximum or minimum, and neither is a confidence, prediction or tolerance interval; actual runtimes could fall outside them.
- "+-30%" is an informal description of the timing variability observed between repeated sandbox measurements, not a computed interval.
- The refit figure rests on an unmeasured assumption (a refit costs about 1.2 x a CV fit) and refits are outside the proposed Experiment 1 scope.
- Wall-clock time on the user's hardware, and any speed-up from parallel processes, are unknown; no hardware benchmark and no parallel run has been performed.

## 2. Selection optimism: potentially present, of unknown magnitude
Affected wording: closure record line 31 ("mildly optimistic"), proposal line 51 ("mild optimism"), review brief line 52 ("mildly optimistic").
Correct reading: because Experiment 8's configuration choice and any later Experiment 1 cross-validation use the same 28 development scenarios (with different fold partitions), later development-CV scores **may be optimistically biased**. The **magnitude is unknown** -- no analysis estimated it -- and the words "mild"/"mildly" must not be read as a quantified claim. The bias could also be negligible; this has not been shown either way. The frozen test split has not been used.

## 3. Memory figures
Affected: proposal line 30 ("783-946 MB", "Mamba ~0.91-0.95 GB"); analyst notes line 13 ("783-946 MB").
Stored records (per-fit peak process RSS, all 400 Experiment 8 fits, including the torch baseline): **minimum 775 MB, median 830 MB, maximum 946 MB; TemporalMamba 895-946 MB.** The stored values supersede the figures quoted above.

## 4. Statements that are heuristic or hypothesis, not established results
- Proposal line 47 and brief line 8: "architecture rankings within about 0.02 balanced error should be treated as unresolved" is a rule of thumb inspired by the observed seed gaps, not a computed threshold.
- Proposal line 48: "stopping on a loss plateau yields smaller-margin models" is a hypothesis supported by a mechanism argument and by two diagnostic fits in which one development-evaluation sequence differed; it is not established.
- Closure record / proposal / brief: the transfer of C0 to L=5, single-modality inputs, dual-stream models and the frozen test split is an **untested assumption**; only multimodal L=10 was measured.

## 5. Checked against the stored records in this pass (no correction needed)
| Statement (document) | Records |
|---|---|
| C0 retained for 8 of 8 architectures; best alternative 1.97 SE (TemporalLSTM, C3) (closure record) | `selection.json` |
| Secondary C1: 0.0289 -> 0.0221, gain 0.0068, SE 0.0028, 2.4 SE (closure record) | `selection.json` |
| 71 of 400 cap hits; C0 9 of 80 (FlattenedMLP 5, TemporalMamba 2, TemporalLSTM 1, TemporalTransformer 1); by configuration 9/7/9/25/21 (closure record, proposal) | cell files |
| Seed variability: median gap 0.0061, max 0.0399 (TemporalTCN, C0), TemporalGRU C0 gap 0.0243; largest alternative gain 0.0245 (closure record) | `config_summary.csv` |
| 26 evaluated development scenarios (21 attack, 5 benign) | `scenario_errors.csv` |
| DDOSUDP1 mean error 0.525-0.552 across configurations ("~0.52-0.55") | `scenario_errors.csv` |
| Benign3: 16 sequences at L=10, 42 at L=5 (proposal, brief) | recounted from the frozen data (development scenario, read-only) |
| C2 identical to C0 macro-F1 in 10/10 fits for five architectures; max difference 0.0247 elsewhere (analyst notes) | cell files |

## 6. Not re-verified in this pass (flagged, not asserted)
The per-scenario error values for TCP1, SYN1 and Benign5 in `experiment_8_analyst_notes.md`; the statement that PortScan2 is too short at L=5 (expected from its 4 windows, not re-run); the Experiment 1 extrapolated hours themselves (they can be recomputed from the stored records but are, by nature, not measurable until runs exist). 
