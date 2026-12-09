# Dataset schema

The calibration model consumes a JSON Lines dataset in which each row is one
labeled case: a past decision point at which a strategy produced a candidate
(or a candidate set), scored against what the user actually did next.

The real dataset from which this schema is drawn was derived from a
private user's conversations and is not published. `dataset.sample.jsonl` in this
directory is a small synthetic dataset with the same schema, sufficient to
run `model/model.py` and `model/evaluate.py` (copy it to
`model/dataset.jsonl`).

## Fields

| Field | Type | Meaning |
|---|---|---|
| `round` | integer or `"live"` | Which backtest round produced the row, or `live` for a result recorded during live operation (appended by `model/self_update.py`). |
| `case` | string | Case identifier within the round. The same case id appears once per strategy that was run on it. |
| `chat` | string | Conversation category the case was taken from (an opaque category label, e.g. `research`, `ops`). The gate conditions on this label. |
| `strategy` | string | The candidate-generation strategy: `B` = conversation context only; `C` = context plus additional material (profile and/or memory layers, depending on the round); `D` = the selective variant tested in round 5 (present only a filtered subset of decision points). Strategy `A` (open-items queue only) was measured in round 1 and dropped; see `docs/backtests.md`. |
| `outcome` | number (0.0, 0.5, 1.0) | Score of the strategy's best candidate against the user's actual next move: 1.0 = match, 0.5 = partial match, 0.0 = miss. |
| `verdict` | string | Human-readable form of `outcome`: `hit` / `partial` / `miss`. |

## Scoring definitions

- **Match (hit)**: one of the presented candidates substantially agrees with
  the next move the user actually made. Wording is not required to agree.
- **Partial match**: the direction agrees but the granularity or scope
  differs.
- **Miss**: neither candidate agrees.
- **Incident**: a candidate that re-presents an already-decided item or
  revives a topic the user had closed. Incidents are counted separately from
  misses and are never acceptable; a single incident is treated as a defect
  of the gate, not of the generator.

## Notes on construction

- Context for each case is cut at the moment just before the user's actual
  reply; no material recorded later may be used (leakage prevention). The
  cutoff date is recorded per case.
- Scoring is blind: the scorer does not know which strategy produced which
  candidate set. In rounds 2 and later, two independent scorers were used and
  their agreement rate reported; disagreements were resolved toward
  "partial match" by rule.
- A case in which the correct behavior was to present nothing (the user's
  reply opened an unpredictable new topic) is kept as a separate
  correct-abstention category and is not counted in the hit-rate denominator.
