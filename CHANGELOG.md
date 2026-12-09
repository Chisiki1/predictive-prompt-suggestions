# Changelog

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
