# Experiment 8 executor: changes during the run (scheduling only)
`experiments/run_experiment_8.py` decides only WHEN the next cell may start inside a ~300 s tool call (start only if estimated duration fits in the remaining budget). It does not touch the grid, folds, seeds, training code, stopping policy, hyper-parameters or selection rule; it is not among the hash-pinned design files, while the plan fingerprint and the design-file hashes were re-verified at the start of every call and again by `verify_experiment_8.py` at the end (all unchanged). Fits are deterministic, so a different schedule cannot change a result.
| After | Estimate rule (per model and lr) | Fallback when no fit of that model/lr was observed | Typical budget |
|---|---|---|---|
| initial | 1.4 x slowest observed fit | TemporalMamba 210 s, others 35 s | 265-270 s |
| call 2 | 1.2 x | TemporalMamba 200 s, others 35 s | 280 s |
| call 3 | 1.08 x | unchanged | 282-284 s |
| call 8 | 1.0 x | unchanged | 289 s |
Reason: the conservative margin left 100-170 s of every call unused when a slow TemporalMamba cell was next. Result: 0 failed fits and 0 interrupted attempts (every START in `attempts.log` has an END ok). The run was split over many calls and resumed from the checkpoint; completed cells were never rerun or overwritten (cell files are created exclusively).
