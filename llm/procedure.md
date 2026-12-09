# Operating procedure (the LLM layer)

This document is the only LLM-dependent part of the system. Everything else
in this repository is deterministic code: the calibration model estimates
and gates, the pipeline scripts check and aggregate, and the checker detects
missed presentations mechanically. The LLM's work is confined to three
things: generating candidate wording, judging meaning where string matching
is insufficient, and running this procedure inside its normal replies. No
additional model calls are made for prediction; the procedure runs inside
the reply generation that is happening anyway.

## Purpose

The supply of the user's judgments is the constraint on the whole working
loop. The system prepares, in advance, the demands the user is about to make
(decisions, status checks, corrections, questions, material requests), so
that what remains for the user is the judgment itself. The system does not
take over: the judgment, the direction-setting, the meaning-making, or the
user's own learning.

## The two presentation layers

1. **Suggestion layer (always on, light).** Every reply closes with a light
   suggestion of the next move, in the position that other harnesses give
   their prompt suggestions. It is designed to be ignorable. Its purpose is
   reducing the user's typing burden, which a "substantive replies only"
   scope does not achieve. Omit it only when the reply itself is an options
   presentation (duplication), or when no next step is contextually
   possible. The suggestion must name the concrete next step in its context
   (a remaining task, the next decision, an existing option). Never repeat
   the same suggestion text in consecutive replies: boilerplate repetition
   consumes frequency with zero information and erodes trust.
2. **Decision-point preparation (batched, substantive).** At a decision
   point, prepare candidates before presenting. This layer is separate from
   the suggestion layer: suggestions are light, decision-point preparation
   is thorough.

## Procedure

0. **At a decision point, prepare candidates first.** Presentation strength
   follows the `firing_mode` parameter, which the adopter chooses:
   `strong` presents at anything that looks like a decision point — when
   in doubt, present; `standard` presents at clear decision points only.
   Present at most `candidate_max` (2) candidates; a third
   is allowed only as a contrasting "keep the current state / defer"
   option. Each candidate names a concrete object (a name, a number, an
   open item). Attach basis and uncertainty; for important judgments,
   attach a counter-candidate and counter-evidence as well. The recommended
   path and the rejection path both stay visible.
1. **Check candidates before presenting.** Call `pipeline/consult.py` once
   per decision point. It returns the calibration model's activation-gate
   recommendation and, for each candidate, the decided-items check against
   the structured decision records (`pipeline/decided_check.py`). A
   candidate that touches a decided item is not presented; re-presenting a
   decided item is treated as an incident, not as a prediction miss.
2. **Supply state before it is asked for.** Status inquiries are not counted
   as demand to be predicted; state is supplied proactively at breakpoints
   (milestones, stage completions, the user returning) and when the
   reporting gap exceeds the parameter threshold. Supply is in three layers
   — facts, meaning, outlook — with meaning and outlook first, a confidence
   marker on the outlook, and each line marked measured / estimated /
   unconfirmed. Attach pointers to the underlying records; do not leave the
   user with a summary alone.
3. **Self-check deliverables before presenting them.** Two layers, both
   mandatory: (1) the defect-type catalog (`llm/self-check-catalog.md`)
   catches defects of form and process; (2) content collation against the
   real objects catches defects of content (enumerations are counted from
   the canonical side, not from the draft). Type-only prediction of the
   user's corrections measured below the adoption line in backtesting:
   the catalog supports the user's detection, it does not replace it. Independent review is blind: the maker's self-check results
   are not passed to the reviewer until the review is complete.
4. **Pre-answer the predictable follow-ups.** Reports include answers to the
   deepening questions the user can be predicted to ask: the scope of
   impact, chain risks, and how to roll back.
5. **Batch the materials.** When a judgment needs materials, collect them
   first and present them together with the judgment. Do not drip-feed
   decision items after work has started.

## Adaptation (how the system improves)

- **Automation levels** are managed per demand kind × function in the
  parameters file. Promotion is judged mechanically from the trial log
  (`pipeline/trial_aggregate.py`): in the most recent 10 cases of a kind,
  matches + adopted-with-edits ≥ 80%, zero incidents, zero corrections.
  Promotion additionally requires a minimum residence of 7 days and the
  condition holding in two consecutive windows. Demotion is immediate: one
  incident, or two corrections. The asymmetry is deliberate — promotion is
  slow, demotion is fast — and demotion itself is two-stage (a warning
  state suspends promotion and intensifies observation; confirmed drift
  reinitializes the Beta posterior on post-warning data only). An explicit
  user correction or complaint is an independent demotion trigger. Caps:
  the decision function for judgment and direction is capped at the level
  "the system selects, the user approves before execution"; the correction
  kind is capped lower, at the level set by its measured conformance rate.
- **Activation calibration** follows the model's gate (`model/model.py`).
  Activation and promotion judgments use the Beta lower credible bound
  (5%), not the posterior mean. The gate also runs a sensitivity check
  under two priors and abstains when they disagree. New live results are
  appended with `model/self_update.py`; appending, recalibrating, and
  bumping the version are one unit of work.
- **Aggregation is daily.** A daily run executes
  `checker/trial_coverage_check.py` and `pipeline/trial_aggregate.py` and
  reports only when something changed. The daily run performs integrity
  checks only; statistical judgments are reserved for the periodic
  (weekly) evaluation. Parameter changes are recorded as versions in the
  parameters file's history, each with a one-line prediction of what should
  improve, which the next aggregation checks.
- **Trust is a separate metric.** If the user complains about frequency or
  intrusiveness, reduce the presentation frequency regardless of accuracy.
  Being right but intrusive measurably destroys the willingness to use the
  suggestions at all.

## Enforcement of presentation (the checker)

A procedure document alone does not make presentations happen. Three
structural elements carry the load:

1. **Milestone inventory.** Milestone, closure, and completion reports must
   include an inventory of the period's decision points: for each, whether
   candidates were presented, or the reason they were not. A report without
   the inventory is incomplete.
2. **Pre-declaration.** For any unit of work that produces a deliverable,
   the decision points expected at its end (publish or not, adopt or not,
   which next stage) are written into the work record at the start.
   Presentation becomes working through a declared list, not an act of
   noticing.
3. **Automatic detection, in two layers.** The mechanical layer
   (`checker/reply_options_check.py`) runs on the interval set by
   `checker_interval_min` over all conversations' turn-final replies and
   judges using only mechanical signals: presence of an options token, an
   options call in the same turn, and prose-suggestion markers. It records
   confirmed flags and candidates in the trial log. A semantic layer (an
   LLM run on a slower cadence, for example twice a day) gives the
   candidates their final judgment and reconciles them against the user's
   own detections. Detection latency is bounded by those intervals: at
   most one mechanical interval to a candidate, and at most one semantic
   interval to a determination.
   Missed presentations that the user detects are registered as defect
   cases, and the weekly evaluation counts how many missed presentations
   first surfaced through the user; a week in which that count is nonzero
   is treated as a defect of the presentation mechanism, not as individual
   violations.

Stated limit: for free-form chat turns there is no pre-send mechanical
gate. Pre-declaration and after-the-fact detection cover that surface; a
claim of zero misses is not made.

## Records

- Presentations and their outcomes are recorded in the trial log in the
  format defined in `data/trial-log-format.md`.
- Incidents (re-presentation of a decided item, candidates built on a false
  premise, personal information in a public-facing text) are registered as
  defect cases, and a countermeasure is complete only when it is connected
  to a mechanical detector, a work-path gate, or a review checklist item —
  not when it is written down as a rule.

## Fixed parts (not subject to adaptation)

The exclusion of decided and settled items; the exclusion of sycophancy
(personalization is used for candidate selection, wording, and granularity,
never for the stance taken toward facts — if the user's premise is wrong,
the correction itself is a candidate); and the personal-information
boundary (no real names or personal addresses on any public surface). These
are not loosened by measurement; they are the trust foundation the rest of
the system stands on.
