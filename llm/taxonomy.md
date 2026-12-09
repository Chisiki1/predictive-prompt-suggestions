# Demand taxonomy and boundary definitions

Every user utterance that the system prepares for is classified on two axes.
Forward demand is what the user is about to need; backward reaction is how
the user responded to what was presented. Compound labels are allowed. A
demand that fits no category is recorded in the out-of-taxonomy bucket —
a formal record destination, not an error: its share is the taxonomy's
continuing coverage indicator, and its accumulation is the trigger for
adding a category.

Boundary definitions use a six-field form (name / brief definition / full
definition / inclusion conditions / exclusion conditions with the
alternative / examples). Decision rules are written only for category pairs
that actually overlap. Boundary examples are grown from real disagreements
in weekly double classification and are versioned.

## Forward demand

- **judgment** — a demand for a decision on prepared options. Includes:
  approvals, adopt/reject choices, fixing a policy. Excludes: short
  acknowledgments (→ feedback). Example: the user taps "keep watching the
  operation as it is".
- **status_monitoring** — a demand to know the latest state. Includes:
  progress and current-value inquiries. Excludes: requests to verify
  correctness (→ status_verifying).
- **status_verifying** — a demand to confirm that presented content is
  correct. Includes: "is that right?", "really?". Excludes: merely fetching
  the latest state (→ status_monitoring).
- **question** — a demand for an explanation of a mechanism, a reason, or a
  method. Includes: "how does X work?". Excludes: checks of one's own state
  (→ the status kinds).
- **material** — an utterance in which the user supplies material or
  information. Includes: links, numbers, facts. Excludes: instructions that
  carry material (label as the compound instruction+material).
- **instruction** — a demand to execute a concrete task. Includes: "do X".
  Excludes: changes of direction or policy (→ direction).
- **direction** — a demand to change how work proceeds: approach, policy,
  priorities. Concerns the work's policy, not the structure of the
  conversation itself (→ steering).

## Backward reaction

- **correction_content** — a reaction pointing at an error in the content of
  a deliverable or an answer. Includes: factual errors, calculation errors.
- **correction_form** — a reaction pointing at a defect of form, process, or
  procedure. Includes: remarks about presentation and form, such as "that
  reply should have ended with a question".
- **approval** — an explicit accept/reject of a presentation. Includes:
  selection by tap, an explicit "fine".
- **feedback** — a short reaction that only confirms understanding or
  receipt. Includes: acknowledgments. Excludes: anything carrying a decision
  (→ approval).
- **steering** — a reaction that changes how the conversation itself
  proceeds. Includes: closing a topic, declaring something decided.
  Excludes: changes to work policy (→ direction).

## Decision rules (overlapping pairs only)

- **correction_content vs correction_form**: if the remark touches what is
  written or what happened, it is content; if it touches how things are
  presented or how work proceeds, it is form. If both, use a compound label.
- **status kinds vs question**: if the question's object is one's own work
  or state, it is a status kind; if it is a general mechanism or reason, it
  is a question.
- **approval vs feedback**: if a decision on a presented option or policy
  can be read from the reaction, it is approval; otherwise feedback.
- **direction vs steering**: if what changes is the content or policy of the
  work, it is direction; if it is how the conversation proceeds or the topic
  itself, it is steering.

## Record-format consequences

- Each record carries both the event time and the record time; the weekly
  double classification re-labels a sample of records in a separate context
  and records the agreement rate (provisional standard: Cohen's κ > 0.67).
- Presentations that were withheld are recorded with a reason code;
  coverage (presented decision points / all decision points) is reported
  with the adoption rate, and adoption rates are never compared across
  periods with different coverage.
- No-response is split into "considered and deferred" and "possibly not
  considered"; it is never aggregated as an absolute rejection.
