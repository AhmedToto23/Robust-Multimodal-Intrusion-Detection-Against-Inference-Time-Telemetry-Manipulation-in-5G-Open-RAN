# Architecture design

## Mamba reference block (`models/mamba_block.py`)  -- reference implementation, not yet compared with official kernels
x,z = in_proj(u); x = SiLU(causal depthwise Conv1d(x)); [dt,B,C] = x_proj(x); Delta = softplus(dt_proj(dt)); A = -exp(A_log);
h_t = exp(Delta_t A) * h_{t-1} + (Delta_t B_t) x_t ; y_t = <C_t, h_t> + D x_t ; out = out_proj(y * SiLU(z)).
Input-dependent (Delta, B, C) make it selective; the scan is a python loop (L <= 30). `step()` is the O(1) recurrent form. Parameter names follow the official module
for a future weight-copy comparison. It is not a GRU/LSTM and is tested against an independent NumPy loop and an O(L^2) closed form (NumPy and torch tests in `tests/`; comparison with official kernels still pending, needs CUDA).

## Models
- TemporalMamba (early fusion when F=61): Linear -> 2 x [RMSNorm, Mamba, Dropout, residual] -> RMSNorm -> final-step state -> MLP head. d_model 32, d_state 16, d_conv 4, expand 2, dropout 0.1
  (~22-23k parameters, analytic count in `models/param_estimates.py`).
- DualStreamMamba_late: separate network/radio encoders, concatenated representations (~44.0k parameters).
- DualStreamMamba_adaptive: `alpha = softmax(W[h_net, h_rad])`, `h = a_n h_net + a_r h_rad` (gate zero-initialised -> alpha=(.5,.5) at start; ~43.1k parameters).
- Temporal baselines (new, distinct from the frozen pseudo-sequence models): TemporalGRU, TemporalLSTM, TemporalTCN (causal dilated, no normalisation layers),
  TemporalTransformer (causal mask, sinusoidal positions). Controls: CurrentWindowMLP, FlattenedMLP, MovingAverageMLP.
- Widths of the 7 baselines/controls are set by analytic parameter matching to ~23,000 (+-20%; `models/param_matching.py`, `param_matching_report.md`); TemporalMamba (the anchor) and the dual-stream models (~43-44k by design, reported separately) are not adjusted.

## What the gate is and is not
The gate sees representations of possibly manipulated inputs, so alpha reflects apparent informativeness, not sensor trustworthiness. The model is therefore **not** called trust-aware.
Planned analysis: compare alpha (clean vs manipulated network / radio / both) and its correlation with the manipulated modality, reported as descriptive evidence.
