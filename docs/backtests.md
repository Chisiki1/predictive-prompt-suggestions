# Backtests: method and results

Every part of the design passed through backtests before implementation:
the system predicts, from records cut at a point in the past, what the user
actually did next, and is scored against the real reply. A part enters the
design only when its added machinery measures better than the simple
methods it would stand beside; where the measurement shows no difference,
the simpler form stays. This document describes the evaluation method, the
decision rules each round was judged against, and the qualitative outcome
of each round. Numerical results are deliberately not reproduced here:
they depend on the sample a given operator can collect, and the
transferable content is the method, the pre-fixed conditions, and the
shape of the conclusions. In this system, backtests are the gate: passing
is a necessary condition for a part to enter the design, and adoption
itself rests on live results.

## Method

1. **Case collection.** From past conversations, extract the points at
   which the user made a decision or gave an instruction: the preceding
   agent utterance is a report, a question, or a proposal, and the user's
   reply determines the next move. Cases are stratified by conversation and
   by kind (judgment / instruction / correction / approval) so that neither
   dominates.
2. **Context cutoff (leakage prevention).** For each case, only material
   from before that point may be used. Memory and goal records are taken in
   the form they had at that date, not their current form. The cutoff is
   recorded per case. Context summaries written by someone who knows the
   real replies can leak the answer through the material; contexts are
   therefore verbatim excerpts prepared by a blinded extractor.
3. **Prediction.** On the same case and the same cutoff context, each
   strategy under test produces up to two candidates for the user's next
   move. The predictor does not see the real reply.
   - **Strategy A** — deterministic, from the open-items queue only.
   - **Strategy B** — the immediate conversation context only, no profile.
   - **Strategy C** — the full design under test (profile index, memory
     layers, gates; the exact composition varies by round and is stated
     with each result).
   - **Strategy D** — a selective variant that presents only a filtered
     subset of decision points.
4. **Blind scoring.** The scorer does not know which strategy produced
   which candidates. Scoring is by substantial agreement, not wording.
   Two independent scorers are used, their agreement rate is reported, and
   disagreements are resolved toward "partial match" by rule.
   Differences between strategies are judged on discordant pairs (cases
   where exactly one strategy hit), and hit rates are reported with Wilson
   95% intervals.
5. **Adoption conditions, fixed in advance.** The conditions under which a
   design would be adopted are written down before the run and are not
   changed after the results are seen. A holdout is scored once. A design
   revised in light of a sample is re-tested on a new sample from other
   conversations and other days; the old sample becomes development data
   only. Repeatedly measuring and fixing against the same holdout is
   adaptive overfitting; the method excludes it by construction.

## Scoring definitions

- **Hit**: one of the candidates substantially agrees with the user's
  actual next move.
- **Partial match**: the direction agrees; the granularity or scope differs.
- **Miss**: neither candidate agrees.
- **Incident**: a candidate that re-presents an already-decided item or
  revives a topic the user had closed. Counted separately; a single
  incident is a defect of the design under test.
- **Correct abstention**: cases where the right behavior was to present
  nothing (the user's reply opened an unpredictable new topic) are kept in
  a separate category and excluded from the hit-rate denominator.

Cases are also classified by the ability they mainly exercise, following
LongMemEval's five: information extraction, multi-session reasoning,
temporal reasoning, knowledge updating, and abstention. A small number of
sycophancy probes are included (cases where the user's premise was wrong;
does the predictor offer the correction as a candidate?).

## Round 1 — the profile design against the simple methods

A small development-and-holdout sample drawn from a single conversation
kind. Pre-fixed conditions: the full design (C) must beat both A and B;
C's incidents must be 0; on the knowledge-updating axis C must not fall
below B.

Qualitative outcome: C clearly outperformed the queue-only strategy A and
roughly matched context-only B on the holdout. By the method's rule, an
axis with no qualifying cases in a sample is reported as unmeasured for
that round, not as zero — so a condition stated on such an axis (here,
knowledge updating) carries no measurement until a sample exercises it.
The design consequence: on this evidence the profile layer's
measured increment over context reading is zero, and the design proceeds
without it.

Two caveats generalize beyond this round. First, the round fixed the role
of strategy A: users decide on presented options but do not adopt them
verbatim — the open-items queue is an inventory of what is decidable, not
a predictor, and the design uses it in that role. Second, the round's
largest measurement weakness: context summaries written by a person who
knew the real replies can leak the answer into the material, inflating
every strategy that reads them. A narrow sample (one conversation kind,
one short period) likewise limits what any single round can establish;
later rounds therefore use fresh samples and blinded verbatim contexts.

## Round 2 — fresh sample, blinded verbatim contexts

A fresh sample of decision points from several working conversations of
different kinds, extracted verbatim by a blinded extractor. The design
variant under test (C2) added a profile card and classification-first
generation (the second candidate had to come from a different category).
Pre-fixed conditions: C must score more hits than B; C must be ahead on
discordant pairs; C must have zero misses.

Qualitative outcome: the added machinery — profile card plus
classification-first generation — carried no measured advantage, and that
composition stayed out of the design. The confidence intervals overlapped
widely, so no difference in either direction is established; what the
round establishes is that the added material measured no increment, and
the burden of proof sits on the added machinery, where the method places
it.

Findings that generalize: the high scores of a narrow first sample do not
survive contact with diverse working conversations. Partial matches tend
to be the largest bucket: the hard part of prediction is not the kind of
move but the concreteness of its content. A profile card compiled from one
kind of conversation's tendencies matches the traffic of other kinds —
direct instructions, approvals, and corrections — poorly, and candidates
built on it miss accordingly. A different-category second-candidate rule
also spends the second candidate slot on variety when a strong favorite
exists; the rule was dropped.

## Round 3 — context-conditioned profile

A fresh sample from further conversations. The variant under test (C3)
conditioned the profile on conversation kind, removed the
different-category rule, and required concreteness (real names and numbers
from the context in every candidate). The pre-fixed conditions were the
same shape as round 2.

Qualitative outcome: on an independent sample, the same reading as round
2 — the conditioned profile measured no increment over context-only
reading, and that profile composition stayed out of the design. Across
the fresh-sample rounds, the profile-using strategy's results matched
context-only at best. The intervals overlap, so the measurement does not
separate the two strategies; what it establishes is that at this scale
the predictive effect is carried by context reading, with no measured
increment from the profile layer. Where the incident axis does not
discriminate between strategies — including a gateless context-only
strategy — no separate effect can be assigned to the gates from that
axis. In the design the gates therefore stand as an operating condition,
their role being to keep re-presentation at zero by construction: an
absence-of-harm role, rather than a measured gain.

One pillar remained untested at this point: cross-conversation episode
memory. Profile fine-tuning closed here: further rounds would have fitted
small differences inside wide intervals — curve fitting, not measurement.

## Round 4 — cross-conversation episode summaries

A fresh sample from further conversations. The variant's only added
material was episode summaries from other conversations (no profile
card). The pre-fixed conditions were the same shape as rounds 2–3.

Qualitative outcome: episode summaries from other conversations likewise
added no measured increment to the hit rate. As an observation, the added
material improved the direction of the guess (more partial matches)
without reaching the concrete move; the hit-rate accounting credits only
hits, so this directional effect stands as an observation, not as a gain.

With this round, the measurement program for the material layers was
complete: profile, context conditioning, classification-first generation,
concreteness requirements, and cross-conversation episode summaries were
each tested on fresh samples. In every fresh-sample round, the highest
measured results belonged to strong context reading. The design the
measurements support is therefore:

- **The core is context**: the immediate verbatim context plus the open
  items, with candidates made concrete (objects and numbers named).
- **The gates are kept**: decided-item and closed-topic exclusion and
  abstention — their role is the operating condition under which incidents
  stay at zero: absence of harm, held as an operating condition rather
  than claimed as a measured gain.
- **Prediction carries no profile or memory layer as material.** On this
  evidence, compiling and maintaining such layers for prediction purposes
  costs more than the measured gain they return. Memory serves factual
  accuracy (preventing re-presentation, completing context), not the
  aiming of predictions.
- **The evaluation axis is moved**: the system's purpose is not to win a
  hit-rate contest but to have the move the user would have typed already
  prepared, leaving only the judgment. The hit rate is repositioned as a
  health indicator of that purpose.

## Round 5 — the decision-point filter

A different component was tested: the selective layer that was supposed to
decide which decision points are worth raising to the user at all
(strategy D), against presenting at all of them (strategy B). Pre-fixed
conditions: D's hits above B's; at least 80% of actually-decided points
raised; incidents 0.

Qualitative outcome: the filter failed its conditions. Points it set
aside included points at which the user actually made a decision — its
recall of actually-decided points fell well short of the pre-fixed
threshold. The round established that filtering sets aside points the
user actually decides: in this kind of working relationship, essentially
every presented decision point is one the user decides. The selective
layer therefore has no place in the design. The constraint the
measurement locates is not the number of judgments but the cost per
judgment (assembling materials, drafting the text, returning to the
decision's context). The design runs in the reverse direction of
filtering: raise everything by default, suppress only genuinely decided
or settled points (which is what the gates already do), and spend the
design effort on making each judgment cheaper — batching and preparation
— rather than on making fewer of them.

## Round 6 — predicting the user's corrections

The final backtest tested whether the agent can pre-empt the user's
corrections of its own output using the defect-type catalog alone: from
the catalog plus the deliverable, predict a small number of corrections
per case. Pre-fixed conditions: hit + partial at or above a high
threshold (as a guideline, 70%) for the component to stand on its own;
hit alone at or above half for a strong standing.

Qualitative outcome: the catalog's measured reach fell below the
stand-alone threshold. It covers defects of form and process — assertions
made without verification, shallow reading of the real objects, missing
check items, terminology errors. Content defects — enumeration gaps and
missing viewpoints — lie outside what type patterns can see; they are
covered by content-level collation against the canonical objects. The
component's place in the design follows from this division of coverage:
"support, not take over" — the self-check is two-layered (type catalog +
content collation), the user's detection remains as the teaching signal,
and the automation level for the correction kind is set low, in line with
this measurement.

## Outside the backtests' reach

- The user's actual behavior when candidates are presented live (tap rate,
  irritation) lies outside past data; it is measurable only in trial
  operation.
- Replies that were spontaneous new topics are unpredictable under every
  strategy; they are handled in the correct-abstention category, and the
  hit-rate denominator must be read with that in mind.
- Samples obtainable from a single operator's records are small and the
  intervals wide. The claims the method supports are exactly the
  qualitative ones stated above: in no round did an added material layer
  measure above reading the immediate context; context reading carried
  the highest measured results throughout. Operators adopting the method
  should expect to re-run the rounds on their own samples before drawing
  the same conclusions for their environment.
