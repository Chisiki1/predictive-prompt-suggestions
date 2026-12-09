#!/usr/bin/env python3
"""Model evaluation: leave-one-out test of whether gate-based strategy
selection improves the expected outcome over a fixed strategy (always B)."""
import json, pathlib
from model import load, beta_stats
rows = load()
def predict(train, chat):
    best, best_lb = None, -1
    for strat in ("B", "C", "D"):
        outs = [r["outcome"] for r in train if r["strategy"] == strat and r["chat"] == chat]
        if not outs:
            outs = [r["outcome"] for r in train if r["strategy"] == strat]
        if not outs: continue
        m, sd, n = beta_stats(outs)
        if m - sd > best_lb: best, best_lb = strat, m - sd
    return best
gate_scores, base_scores = [], []
for i, r in enumerate(rows):
    train = rows[:i] + rows[i + 1:]
    strat = predict(train, r["chat"])
    got = [x["outcome"] for x in rows if x["case"] == r["case"] and x["strategy"] == strat]
    if got: gate_scores.append(got[0])
    b = [x["outcome"] for x in rows if x["case"] == r["case"] and x["strategy"] == "B"]
    if b: base_scores.append(b[0])
def avg(x): return round(sum(x) / len(x), 3) if x else None
print(json.dumps({"evaluated_cases": len(gate_scores), "gate_selection_mean_outcome": avg(gate_scores),
                  "fixed_B_mean_outcome": avg(base_scores)}, ensure_ascii=False, indent=1))
