#!/usr/bin/env python3
"""Calibration model for next-prompt prediction (the calibration layer).

From labeled past cases (backtest and live trial results), this module
estimates each candidate-generation strategy's expected outcome with a Beta
prior, and returns the activation gate's inputs: which strategy to prepare
with, or whether to abstain. It does not generate candidates; generation is
the LLM layer's job. This module owns calibration and activation only.
"""
import json, math, collections, pathlib
HERE = pathlib.Path(__file__).parent

def load():
    rows = [json.loads(l) for l in open(HERE / "dataset.jsonl") if l.strip()]
    return rows

def _betacf(a, b, x):
    MAXIT, EPS, FPMIN = 200, 3e-12, 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    if abs(d) < FPMIN: d = FPMIN
    d = 1.0 / d; h = d
    for m in range(1, MAXIT + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < FPMIN: d = FPMIN
        c = 1.0 + aa / c
        if abs(c) < FPMIN: c = FPMIN
        d = 1.0 / d; h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < FPMIN: d = FPMIN
        c = 1.0 + aa / c
        if abs(c) < FPMIN: c = FPMIN
        d = 1.0 / d; de = d * c; h *= de
        if abs(de - 1.0) < EPS: break
    return h

def _betainc(a, b, x):
    if x <= 0: return 0.0
    if x >= 1: return 1.0
    bt = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
                  + a * math.log(x) + b * math.log(1.0 - x))
    if x < (a + 1.0) / (a + b + 2.0):
        return bt * _betacf(a, b, x) / a
    return 1.0 - bt * _betacf(b, a, 1.0 - x) / b

def beta_quantile(a, b, q):
    lo, hi = 0.0, 1.0
    for _ in range(80):
        mid = (lo + hi) / 2
        if _betainc(a, b, mid) < q: lo = mid
        else: hi = mid
    return (lo + hi) / 2

def beta_stats(outcomes):
    # Beta(1,1) uniform prior. Outcomes in 0..1 are accumulated as fractional successes.
    a = 1 + sum(outcomes); b = 1 + sum(1 - o for o in outcomes)
    mean = a / (a + b)
    var = a * b / ((a + b) ** 2 * (a + b + 1))
    return mean, math.sqrt(var), len(outcomes)

def summarize(rows):
    by = collections.defaultdict(list)
    for r in rows:
        by[r["strategy"]].append(r["outcome"])
        by[f'{r["strategy"]}@{r["chat"]}'].append(r["outcome"])
    out = {}
    for k, v in sorted(by.items()):
        m, sd, n = beta_stats(v)
        a = 1 + sum(v); bpar = 1 + sum(1 - o for o in v)
        out[k] = {"expected_outcome": round(m, 3), "sd": round(sd, 3), "n": n,
                  "lower_bound(mean-1sd)": round(m - sd, 3),
                  "lower_credible_5pct": round(beta_quantile(a, bpar, 0.05), 3)}
    return out

# Minimum number of observations in a chat category before the
# category-specific estimate replaces the global one in the gate. Below
# this count a single category observation would discard the strategy's
# whole global record, and a strategy observed once in the category could
# rank below a strategy never tried there; the switch is deterministic.
MIN_CATEGORY_N = 5

def _lower_bounds(rows, chat, pa, pb):
    by = {}
    for r in rows:
        by.setdefault(r["strategy"], []).append(r["outcome"])
        by.setdefault(f'{r["strategy"]}@{r["chat"]}', []).append(r["outcome"])
    out = {}
    for strat in ("B", "C", "D"):
        cat = by.get(f"{strat}@{chat}", [])
        v = cat if len(cat) >= MIN_CATEGORY_N else by.get(strat, [])
        if not v: out[strat] = 0.0; continue
        a = pa + sum(v); b = pb + sum(1 - o for o in v)
        out[strat] = beta_quantile(a, b, 0.05)
    return out

def gate(rows, chat):
    """Activation gate: return the strategy with the highest lower credible bound.

    Sensitivity gate: the recommendation is computed twice, under a Beta(1,1)
    and a Beta(2,2) prior. If the two disagree, the gate abstains and reports
    insufficient data instead of recommending a strategy.
    """
    lb1 = _lower_bounds(rows, chat, 1, 1)
    lb2 = _lower_bounds(rows, chat, 2, 2)
    best1 = max(lb1, key=lb1.get); best2 = max(lb2, key=lb2.get)
    if best1 != best2:
        return {"recommended_strategy": "insufficient_data (sensitivity gate)", "lower_bounds": lb1, "sensitivity_gate": {"Beta(1,1)": best1, "Beta(2,2)": best2}}
    return {"recommended_strategy": best1, "lower_bounds": lb1, "sensitivity_gate": {"Beta(1,1)": best1, "Beta(2,2)": best2}}

if __name__ == "__main__":
    rows = load()
    print(json.dumps(summarize(rows), ensure_ascii=False, indent=1))
