# predictive-prompt-suggestions

**Version 0.1.0** — see [CHANGELOG.md](CHANGELOG.md) for what each release contains.

A system that predicts a user's next prompt to an AI agent — the decision,
status check, correction, or instruction they are about to type — prepares
it in advance as a small set of tappable candidates, and leaves the user
with only the judgment itself.

The design separates, strictly, what deterministic code decides from what
an LLM decides. Scripts own calibration, gating, checking, recording, and
aggregation. The LLM owns candidate wording and semantic judgment, and
nothing else. No additional model calls are made for prediction, and
nothing runs as a background fork: the procedure runs inside the reply
generation that is already happening.

The method is environment-agnostic. It was developed and measured inside
one agent harness, which is one environment among others; nothing in the
design depends on it.

## What the measurements say

The design was backtested before it was implemented: the system predicts,
from records cut at a point in the past, what the user actually did next.
Across a series of prediction backtests on fresh samples, and two further
component backtests:

- **Context reading carries the predictive effect.** Across the
  prediction backtests, reading the immediate context is what the
  measurements credit. Additional profile material — a compiled user
  profile, context-conditioned profiles, and cross-conversation episode
  summaries — added no measurable gain in any round. The design
  therefore builds on context reading and carries no separate profile
  layer as predictive material.
- **The open-items queue is an inventory, not a predictor.** Presenting
  the queue verbatim showed no measurable benefit as a predictor: users
  decide on presented options, but do not adopt them as written. In the
  design the queue serves as the inventory of what is decidable, and
  candidate wording is composed from the context.
- **The constraint is the cost per judgment, not their number.** A
  selective layer set aside decision points at which the user in fact
  made decisions, falling well short of its pre-fixed recall condition.
  The design therefore raises decision points by default and spends its
  effort on batching and preparation — the work that lowers the cost of
  each judgment.
- **The measured core of the design**: strong verbatim context reading,
  concrete candidates (names and numbers, not abstract directions), a
  decided-items gate that prevents re-presenting what is already settled
  (carried as the operating condition that keeps re-presentation at
  zero, an absence-of-harm role rather than a separately measured gain),
  abstention when the evidence is thin, and a calibration model that
  gates activation on a lower credible bound and abstains when two
  priors disagree.
- **The checker rests on a measurement as well**: a written procedure
  alone leaves presentation gaps, and the gaps are not reliably noticed
  by the writer. Presentation is therefore carried by structure
  (pre-declared decision points, a mandatory inventory in milestone
  reports) and by a mechanical conformance checker that scans all replies
  and flags the ones that closed without options or a suggestion.

Full method and per-round conclusions: [docs/backtests.md](docs/backtests.md).

## Layout

The folder layout is the architecture: it shows where the mechanical parts
end and the LLM-dependent part begins.

| Path | Role |
|---|---|
| `checker/` | Mechanical layer. `reply_options_check.py` applies the flag rules to turn-final replies (no LLM calls), records flags in the trial log, and maintains cursors and receipts. `trial_coverage_check.py` reconciles the record surfaces with the calibration model and checks the checker's own liveness. |
| `model/` | Calibration layer. `model.py` estimates each strategy's expected outcome under a Beta prior and implements the activation gate with its sensitivity check. `evaluate.py` runs the leave-one-out comparison against a fixed strategy. `self_update.py` appends live results, recalibrates, and bumps `MODEL_VERSION`. |
| `pipeline/` | Decision-point tooling. `consult.py` is the single entry point the LLM layer calls: it returns the gate recommendation and the decided-items check for each candidate. `decided_check.py` string-matches candidates against active decision records. `trial_aggregate.py` aggregates the trial log and judges automation-level promotion and demotion mechanically. |
| `llm/` | The only LLM-dependent part: the operating procedure, the defect-type catalog used for self-checking, and the demand taxonomy with its boundary definitions. |
| `config/` | `params.example.yaml`: every parameter of the system, commented, with its change history. Copy it to your state directory as `params.yaml`. |
| `data/` | Schemas and formats: the labeled-case dataset schema, a small synthetic sample dataset, example decision records, and the trial-log format. The real dataset derives from a private user's conversations and is not published. |
| `tests/` | Acceptance fixtures for the checker: synthetic input/expected-output pairs proving that each flag rule fires, and each suppression and hold rule holds. Run `python3 tests/run_tests.py`. |
| `docs/` | `design.md` (the design), `prior-work.md` (how shipped products and the research literature do this, with citations), `backtests.md` (evaluation method and the conclusions of each round). |

## Quick start

Requirements: Python 3.10+, PyYAML (the checker's only dependency).

```sh
# 1. Try the calibration model on the synthetic sample dataset
cp data/dataset.sample.jsonl model/dataset.jsonl
python3 model/model.py        # per-strategy estimates with credible bounds
python3 model/evaluate.py     # leave-one-out: gate selection vs. fixed strategy

# 2. Run the checker acceptance tests
python3 tests/run_tests.py    # 10 cases: flag, candidate, and suppression rules

# 3. Check a candidate against the decided items
python3 pipeline/decided_check.py "your candidate text" data/decisions.example.jsonl
```

To operate the system, place `config/params.example.yaml` as `params.yaml`
in a state directory of your own, keep your trial log and decision records
there (formats in `data/`), and follow `llm/procedure.md`. Runtime state
files (`trial-log.md`, `scan-state.json`, `decisions.jsonl`,
`model/dataset.jsonl`) are operator data and are not part of this
repository's content.

## Design in one paragraph

Candidates come from the open-items queue, from work-state transitions, and
— as the measured core — from the immediate verbatim context, made concrete
with real names and numbers. Before anything is presented it passes the
gates: no re-presentation of decided items, no revival of closed topics, no
repetition, neutrality, an attention budget, and abstention on thin
evidence. A calibration model with Beta posteriors decides which strategy
to activate, using lower credible bounds and abstaining when the estimate
is prior-sensitive. How much the system takes over is managed as automation
levels per demand kind and function, with asymmetric update rules: slow
promotion (residence time, consecutive windows, zero incidents), immediate
demotion. Metrics are split into decision metrics and observation-only
metrics that are never turned into targets; backtests serve as the gate a
design must pass, and adoption itself rests on live results. Three parts are fixed and never loosened by measurement: the
decided-item exclusion, the exclusion of sycophancy (personalization is
used for candidate selection and wording, never for the stance toward
facts), and the personal-information boundary.

Details: [docs/design.md](docs/design.md). Prior work:
[docs/prior-work.md](docs/prior-work.md).

## License

MIT. See [LICENSE](LICENSE).

Japanese README: [README.ja.md](README.ja.md).
