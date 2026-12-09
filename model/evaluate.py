#!/usr/bin/env python3
"""Model evaluation: leave-one-case-out test of whether gate-based strategy
selection improves the expected outcome over a fixed strategy (always B).

The unit of evaluation is the case, not the dataset row: for each case, all
of its rows are held out together, the production gate (model.gate: 5%
lower credible bound plus the sensitivity gate) is run on the remaining
cases, and the held-out case is scored once. Gate selections and the fixed
baseline are scored on exactly the same set of cases, so the two means
always share a denominator. Cases the gate abstains on, and cases where the
selected strategy or the baseline was not recorded, are counted separately
instead of being silently dropped.
"""
import json, collections
from model import load, gate
rows = load()
cases = collections.OrderedDict()
for r in rows:
    cases.setdefault(r["case"], []).append(r)
gate_scores, base_scores = [], []
abstentions = 0
unscored = 0
for case, crows in cases.items():
    train = [r for r in rows if r["case"] != case]
    rec = gate(train, crows[0]["chat"])["recommended_strategy"]
    by_strat = {r["strategy"]: r["outcome"] for r in crows}
    if rec not in ("B", "C", "D"):
        abstentions += 1  # sensitivity gate: insufficient data
        continue
    if rec not in by_strat or "B" not in by_strat:
        unscored += 1  # the pick or the baseline was not tried on this case
        continue
    gate_scores.append(by_strat[rec])
    base_scores.append(by_strat["B"])
def avg(x): return round(sum(x) / len(x), 3) if x else None
print(json.dumps({"evaluated_cases": len(gate_scores), "gate_selection_mean_outcome": avg(gate_scores),
                  "fixed_B_mean_outcome": avg(base_scores),
                  "gate_abstentions": abstentions, "unscored_cases": unscored},
                 ensure_ascii=False, indent=1))
