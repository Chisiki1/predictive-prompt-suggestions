# Trial log format

The trial log is the forward-looking record of the running system: every
presentation at a decision point, and every detected failure to present, is
recorded in a fixed, machine-readable form so that `pipeline/trial_aggregate.py`
can aggregate it and `checker/trial_coverage_check.py` can verify its
consistency with the calibration model. Aggregation is mechanical; no LLM is
involved in counting.

## Decision-point records

```
## T<n> YYYY-MM-DD HH:MM / kind: <kind>
candidates presented: <candidate texts, separated by " / ">
outcome: adopted_as_is|adopted_with_edits|self_typed|no_response / incident: yes|no / correction: yes|no
```

- `kind` is one of the forward-demand kinds for the base format
  (`judgment|status|correction|question|material`). Under record format v2
  (see `config/params.example.yaml`), classification is two-axis — forward
  demand (`judgment`, `status_monitoring`, `status_verifying`, `question`,
  `material`, `instruction`, `direction`) and backward reaction
  (`correction_content`, `correction_form`, `approval`, `feedback`,
  `steering`) — compound labels are allowed, and a demand that fits no
  category is recorded in the formal out-of-taxonomy bucket, whose share is
  the taxonomy's coverage indicator.
- `outcome` records what the user did with the presentation:
  `adopted_as_is` (tapped/sent unchanged), `adopted_with_edits`,
  `self_typed` (ignored the candidates and typed their own move), or
  `no_response`. Under format v2, `no_response` is split into "considered
  and deferred" and "possibly not considered", and is never aggregated as an
  absolute rejection.
- `incident: yes` marks a presentation that re-presented a decided item or
  revived a closed topic. Incidents are registered as defect cases and drive
  immediate demotion of the automation level for that kind.
- Decision points at which nothing was presented are also recorded, in one
  line, with the kind and a reason code (abstention record). Coverage =
  presented decision points / all decision points, and is reported alongside
  adoption rates; adoption rates from periods with different coverage are
  not compared directly.
- Each record carries both the event time and the record time; records
  written later are counted as backfills.
- Format v2.1 adds: `propensity` (the probability with which a
  probabilistically triggered candidate was presented), `persistence`
  (whether an adopted candidate survived later turns), retrospective
  correctness of candidates, and a reverse-direction flag on candidates that
  run against the user's initial direction (monitored weekly as a
  sycophancy-drift signal).

## Missed-presentation records (written by the checker)

`checker/reply_options_check.py` appends records of this shape when it flags
a turn-final reply that closed without options or a suggestion:

```
## Missed-presentation record YYYY-MM-DD HH:MM / kind: unclassified (mechanical detection) / detector: checker
target: chat_id <id> (agent <id>) seq <n>, turn-final reply (<chars> chars). <reason>
disposition: confirmed|candidate (<mode note>)
rule_id: reply-options-presentation / ref: chat_id=<id> seq=<n>
```

The semantic layer later reclassifies the `kind` of these records. The
coverage check reconciles the number of `detector: checker` records against
the flag totals in the checker's state file; a mismatch is an inconsistency
and is reported, not silently absorbed.

## Aggregation rules (mechanical)

For each kind, over the most recent window (default 10 cases):

- **Promotion condition**: at least 10 cases, (adopted_as_is +
  adopted_with_edits) / total ≥ 0.8, zero incidents, zero corrections.
  Promotion additionally requires a minimum residence time (7 days) and the
  condition holding in two consecutive windows; see the asymmetric update
  rules in `docs/design.md`.
- **Demotion**: any incident demotes immediately; two corrections demote.
  An explicit user correction or complaint about frequency is an independent
  demotion trigger.
- Blocks whose fields cannot be parsed are reported as dropped (with count
  and headings), never silently omitted: the aggregate is then known to
  undercount.
