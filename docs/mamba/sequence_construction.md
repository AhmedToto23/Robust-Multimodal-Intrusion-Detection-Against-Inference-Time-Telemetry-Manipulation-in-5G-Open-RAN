# Sequence construction

Implemented in `data/sequence_builder.py`, verified by `data/sequence_validation.py` and `tests/test_data_pipeline.py`.

1. The frozen scenario split is kept. Rows are sorted by (scenario, timestamp). Sequences are built **after** the split and per scenario.
2. PRIMARY protocol: consecutive windows exactly 1 s apart (`max_step=1`); no sequence crosses a scenario boundary or a missing second; nothing is filled or interpolated.
3. Causal: input windows t-L+1..t, target = label of window t. No future window is ever included (validated: end row is the maximum row/timestamp).
4. Stride 1. Overlapping sequences are NOT independent samples; inference is clustered by scenario (`training/stats.py`) and sequence counts are never used as the sample size.
5. Normalisation: median imputation + standardisation (ddof=0) fitted on the training-fold **windows** only (`Preprocessor`, scope-checked by `assert_preprocessor_scope`).
6. Row masks (few-shot) remove rows before building; sequences never span a removed row, even in tolerant mode.
7. SENSITIVITY protocol (`max_step=2`, Experiment 7 only): tolerates one missing second, exposes `dt`, optional explicit channel `append_dt_channel`; kept separate from all primary results.
8. Shapes: network (N, L, 29), radio (N, L, 32), multimodal (N, L, 61); further ablation sets 37 and 8 features. `gather()` produces float32 tensors.
9. L=20/30 have no benign validation sequences (see audit); they are exploratory, never used for validation-based model selection, and use fixed-epoch development refits.
