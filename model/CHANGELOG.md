# Calibration model changelog

The model version is bumped by `self_update.py` each time a labeled live
result is appended to the dataset and the estimates are recalibrated.

- v1.0.0: initial calibration from the backtest dataset (see `docs/backtests.md`)
- Subsequent versions: trial results appended, one per version bump;
  dataset recalibrated at each step. Per-case records are kept in the trial
  log of the operating environment and are not reproduced here.

- v1.0.1: minimum category count (MIN_CATEGORY_N = 5) added to the per-category fallback in _lower_bounds; see the repository CHANGELOG [0.1.1].
