# Changelog

## 0.1.0 (2026-12-19)

- Build script for AnTT pinned to Rattle commit `3237c14`.
- Fixture runner: every core fixture under `antt-core --kernel new`, `proved` and `both`.
- Baseline on 2,293 fixtures: 0 accept/reject disagreements between the main and proved kernels,
  18 differing error kinds (allowed by AnTT's docs), 2 header mismatches that `antt-core` refuses on
  purpose.
- Notes on AnTT's trusted base, checked against the source.
