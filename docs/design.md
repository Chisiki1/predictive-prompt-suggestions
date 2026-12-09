# Design

## Purpose and non-purposes

The system prepares, in advance, the next move the user is about to make —
a decision, a status check, a correction, a question, a material request —
and presents it as a small set of tappable candidates, so that what remains
for the user is the judgment itself. What is saved is not typing but the
cost of reconstructing a decision: remembering what has to be decided and
putting it back into words.

Non-purposes: free-form ghost-text completion of what the user is typing
(a different lineage, with no display surface in this system's operating
environment); speculative execution with side effects; inventing decisions
the user is not facing.

The purpose is restated deliberately: the system is not a hit-rate contest.
Its measured backtests (see `backtests.md`) established reading the
immediate context as the layer that carries the predictive effect;
additional material layers measured no increment over it. The value is that the move
the user would have typed is already prepared and presented, leaving only
the judgment; the hit rate is a health indicator for that, not the goal.

## Architecture: three layers, separated by who decides

The repository layout is the architecture. Each concern is implemented
exactly once, in the layer that can decide it mechanically if that is
possible at all.

| Layer | Directory | Contents | LLM involved? |
|---|---|---|---|
| Mechanical detection and record keeping | `checker/` | The reply conformance checker (flag rules, receipts, cursors) and the coverage check that reconciles the record surfaces with the model | No |
| Calibration | `model/` | Beta-posterior estimates per strategy, the activation gate with its sensitivity check, leave-one-out evaluation, self-update with version bumps | No |
| Pipeline (checks and aggregation at decision points) | `pipeline/` | The decision-point entry point, the decided-items string check, the trial-log aggregator with promotion/demotion judgments | No |
| Procedure | `llm/` | The operating procedure, the self-check catalog, the taxonomy | Yes — this layer only |

Candidate generation itself — writing the wording of a candidate — is the
LLM's work and happens inside the reply generation that is already taking
place. Nothing runs in the background and no extra model calls are made for
prediction. The scripts decide everything that can be decided mechanically:
whether to present, which strategy the calibration supports, whether a
candidate collides with a decided item, whether the records are consistent,
and whether an automation level may rise or must fall.

## Candidate sources

Candidates are composed from three sources, in this order of reliability:

- **A. The open-items queue (deterministic).** The disposition of an item
  awaiting the user's judgment or approval is itself a candidate. The most
  reliable source, at zero generation cost. (Measured in backtest round 1:
  as a sole source it scores as an inventory, not a predictor — users
  decide on presented options without adopting them verbatim — and the
  inventory of what is decidable is the role it keeps in the design.)
- **B. Work-state transitions (deterministic).** Unit closures, milestones,
  and failures each have a fixed shape of next move.
- **C. Generation (context-adjusted).** Only when A and B yield nothing:
  candidates are written from the immediate verbatim context and the open
  items. This is the core source in the measured design (strategy B in the
  backtests).

Candidate wording must be concrete: a candidate names the object, a number,
or an open item it concerns. Abstract direction-only candidates are not
presented; the backtests showed partial matches pile up exactly there.
Candidates are at most 2; a third is permitted only as a contrasting
"keep the current state / defer" option.

## The user model, as measurement shaped it

The original design carried a deep compiled user model (several profile
layers, including a negative model), retrieved per turn by search rather
than read in full, and recompiled offline. The backtests measured the
profile layer, context-conditioned profiles,
and cross-conversation episode summaries as candidate material; on fresh
samples the predictive effect stayed with context-only prediction, and the
added material measured no increment. The shipped design therefore builds
prediction on context reading, with no profile layer as predictive material.
Memory serves factual correctness — preventing re-presentation and
completing context. Of the user model, the layer the design carries
forward is the negative model, which is a gate rather than a generator.

## The negative model (decided items)

The most valuable component is what the system must not present:

- **Decided items**, held as structured records (status, decision date,
  successor links, basis reference, revisit condition) in
  `decisions.jsonl`. There is no uniform expiry; revisiting is judged by
  whether the premises changed. Before presentation, every candidate is
  checked against the active records (`pipeline/decided_check.py`,
  string matching; the check names itself as string matching, because
  paraphrases are missed and a pass means only "no string-level conflict").
- **Closed topics**: topics the user has settled are not raised again until
  evidence appears that the situation changed.
- **Previously rejected proposals** of the same shape are penalized in
  ranking.

Re-presenting a decided item or reviving a closed topic is classified as an
incident, not a miss, with a target of zero; a single incident is a defect
of the gate and triggers demotion of the automation level for that kind.

## Gates before presentation

1. **Triggering.** Present only at genuine decision points (the suggestion
   layer, which is always on and light, is a separate mechanism; see the
   procedure).
2. **Decided-item exclusion.** As above.
3. **Closed-topic exclusion.** As above.
4. **Repetition limit.** The same candidate or shape is not repeated within
   a short window; consecutive ignores reduce frequency automatically.
5. **Neutrality.** Candidates are built only from decisions the user is
   actually facing; no candidate is written to be more attractive than
   another.
6. **Attention budget.** At most one option set per reply; a daily
   presentation count is kept as an observed quantity.
7. **Abstention.** When the evidence is thin, the correct output is no
   candidate. Abstention is part of the specification, and withheld
   presentations are recorded with reason codes so that coverage can be
   measured.

## The calibration model and the activation gate

The model (`model/model.py`) holds labeled cases (backtests plus live
results) and, per strategy and per conversation category, estimates the
expected outcome under a Beta(1,1) prior, treating outcomes (1.0 / 0.5 /
0.0) as fractional successes. Judgments use the 5% lower credible bound of
the posterior, not the mean: at small samples this is automatically
conservative, which is the correct direction for a system whose scarcest
resource is the user's attention.

The activation gate returns the strategy with the highest lower bound, with
a **sensitivity gate**: the recommendation is computed under both Beta(1,1)
and Beta(2,2) priors, and if the two disagree the gate abstains with
"insufficient data" rather than recommending on a knife's edge.

A per-category estimate replaces the global one only once the category can
stand on its own: `MIN_CATEGORY_N = 5` observations of that strategy in
that category. Below the floor, the global estimate is used. The floor
prevents an abrupt-switch failure: without it, the first observation in a
category would discard the strategy's whole global record, and since a
lower credible bound falls as the sample thins, a strategy observed once
in the category (a single miss, say) could rank below a strategy never
tried there at all — the ranking inverts exactly where the evidence is
thinnest. The switch is deterministic, and it is a gate-internal
stabilization, separate from hierarchical pooling (see Metrics
discipline), which remains unintroduced. New live
results are appended by `model/self_update.py`, which recalibrates and bumps
the model version in the same step; the coverage check verifies that the
number of live rows and the number of changelog lines agree, so a missed
self-update is detected mechanically.

Triggering uses an expected-value rule per demand kind — savings when
adopted × calibrated probability − presentation cost — rather than a fixed
threshold; thresholds are derived backwards from a target coverage.
Preparation and presentation are thresholded separately: preparation is cast
wide and cheap (collect materials, draft candidates; a miss costs only
computation), presentation is strict. Heavy preparation (anything that
prepares an outward action) requires the signal to pass the higher
presentation-side threshold.

## Automation levels and their update rules

How much the system takes over is managed per demand kind × function
(information gathering / analysis / decision / action) on a five-level
scale: 1 observe, 2 prepare, 3 draft, 4 execute with review, 5 execute and
report afterwards. The two-dimensional form follows the levels-of-automation
literature: information and action functions may rise quickly; functions
that touch decisions are held low. Caps are defined by meaning, not by
number alone: for judgment and direction, the decision function is capped at
"the system selects, the user approves before execution". The correction
kind's cap is set low because backtesting showed type-catalog prediction
of corrections falls below the threshold for standing on its own (see
`docs/backtests.md`, the correction-prediction round).

The update rules are asymmetric, and the asymmetry is the design:

- **Promotion** requires, for that kind: the most recent 10 cases with
  matches + adopted-with-edits ≥ 80%, zero incidents, zero corrections —
  plus a minimum residence of 7 days at the current level, plus the
  condition holding in two consecutive windows (hysteresis against
  oscillation and against the out-of-the-loop failure mode, in which a user
  who stops touching the real objects loses the ability to recover from
  anomalies).
- **Demotion** is immediate on a single incident, and two-stage in the
  drift case: a warning state (error rate at roughly 2σ) suspends promotion
  and intensifies observation; confirmed drift (roughly 3σ) reinitializes
  the Beta posterior using only post-warning data. An explicit user
  correction or complaint is an independent demotion trigger, including
  complaints about frequency: trust is measured separately from accuracy,
  and a frequency complaint lowers the presentation frequency regardless of
  how accurate the presentations are.

The trial-log aggregator (`pipeline/trial_aggregate.py`) judges the rate
window and the two-consecutive-windows condition mechanically, reporting
each separately; the residence condition it marks not judged — the trial
log records outcomes, not level-change history — so its overall promotion
verdict never reads "met" while a stated condition is unjudged.

Level decisions are evaluated with a loss form that includes the user's
side: the cost of an error when the system handles the item, the
probability that the user is right on that kind, and the cost of asking
(stagnation plus attention). If the user's own calibration shows signs of
degrading (rising post-adoption corrections), the level is lowered even when
the system's scores are good.

## Metrics discipline

- Metrics are split into **decision metrics** and **observation-only
  metrics**. Observation-only metrics are never turned into targets; in
  particular, a zero target for unpresented items is prohibited.
- Adoption rate is read together with proposal difficulty; the two are
  meaningless apart.
- Backtests are the **gate** a design must pass: a design that does not
  pass is not carried forward, and passing is never by itself the evidence
  for adoption. Adoption decisions rest on live results.
- Every parameter change requires a prior declaration of its impact model
  (level change or slope change), and kinds not targeted by the change are
  read as the control series.
- Hierarchical pooling is deliberately not introduced until its stated
  condition is met (roughly 100 live cases, or n ≥ 20 in one category);
  even then, promotion gates are judged on the category's own data only.
- Exploration is limited: untried kinds may be triggered probabilistically
  in proportion to their posterior probability, at low risk only.
  Contextual bandits and isotonic/Platt calibration were evaluated for
  this sample scale and set aside, with reasons recorded.

## Cost design

| Tier | Processing | Added cost |
|---|---|---|
| 0 | Candidate generation from the open-items queue and work transitions; gate checks; recording and aggregation | 0 model calls. Scripts and existing state files only |
| 1 | Candidate wording and ranking inside the reply generation | 0 added calls. A small increase in generated tokens |
| 2 | Retrieval of relevant record fragments | Uses the existing search facility; at most once per turn |
| 3 | Offline compilation (record consolidation, decision-record maintenance) | Periodic, riding on the existing evaluation cycle; no new scheduled LLM runs are created for prediction |

Prohibited: a background fork per turn (a shipped product's background
suggestion requests are billed to the user; see `prior-work.md`), speculative
execution for prediction, and reading the whole record set every turn
(retrieve fragments only).

## Fixed parts

Three parts are excluded from adaptation and are not loosened by
measurement: the decided-item and closed-topic exclusions; the exclusion of
sycophancy (personalization is used for candidate selection, wording, and
granularity, never for the stance toward facts — when the user's premise is
wrong, the correction is itself a candidate); and the personal-information
boundary. These are the trust foundation, not tuning parameters.
