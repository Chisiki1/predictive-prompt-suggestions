# Changelog

## [0.1.1] - 2026-12-09

Fixes from an external code review: the deterministic code now matches the
design documents at five points, with regression tests for each.

### Fixed

- `pipeline/consult.py` surfaces subprocess errors from the decided-items
  check (non-zero exit with an explicit error instead of an empty result),
  and `pipeline/decided_check.py` matches keywords case-insensitively.
- `model/evaluate.py` rewritten: leave-one-case-out evaluation (no
  row-level leakage between strategies of the same case) calling the
  production `gate()` directly, with paired denominators and abstentions
  counted.
- `pipeline/trial_aggregate.py` judges promotion on the documented
  most-recent-10 window instead of cumulative totals; block parsing no
  longer absorbs checker-appended sections, compound kind labels are kept
  whole, and each promotion condition is reported separately (the
  residence condition is marked not judged — the log records outcomes,
  not level changes).
- `checker/trial_coverage_check.py` counts only the dated entry lines
  that `self_update.py` itself writes when reconciling the model
  CHANGELOG, so a missed self-update is no longer masked.
- `model/model.py` adds a minimum category count (`MIN_CATEGORY_N = 5`)
  before a per-category estimate replaces the global one, removing the
  abrupt switch that could rank a once-observed strategy below an
  untried one. Documented in `docs/design.md`.

### Added

- `tests/run_unit_tests.py`: regression tests for the five fixes and the
  promotion-judgment scope (21 checks).

Model version at release: 1.0.1. Parameter set version: 1.7.1 (unchanged).

## [0.1.0] - 2026-12-09

Initial public release. The system was developed and measured in a private
operating environment; this release publishes the method,
the reference implementation, and the evaluation record, generalized to be
environment-agnostic and with all private data removed.

- `checker/` — reply conformance checker (mechanical layer) and record
  coverage check.
- `model/` — calibration model (Beta posteriors, activation gate with
  sensitivity check), leave-one-out evaluation, self-update. Model version
  at release: 1.0.0 (see `model/CHANGELOG.md`).
- `pipeline/` — decision-point entry point, decided-items check, trial-log
  aggregation with automation-level promotion/demotion judgments.
- `llm/` — operating procedure, defect-type self-check catalog, demand
  taxonomy with boundary definitions.
- `config/` — full parameter set with change history (parameter version
  1.7.1).
- `data/` — dataset schema, synthetic sample dataset, example decision
  records, trial-log format.
- `tests/` — checker acceptance fixtures (10 cases, all passing).
- `docs/` — design, prior-work survey with citations, and the backtest
  record, including the negative results (profile-based prediction did
  not beat context-only; the decision-point filter was rejected) that
  shaped the shipped design.
