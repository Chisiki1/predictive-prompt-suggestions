#!/usr/bin/env python3
"""Aggregation of the trial log and the mechanical promotion/demotion
judgment for automation levels.

Usage: trial_aggregate.py [path to trial-log.md]

Each trial-log block is expected to contain:
  ## T<n> YYYY-MM-DD HH:MM / kind: <judgment|status|correction|question|material>
  outcome: adopted_as_is|adopted_with_edits|self_typed|no_response / incident: yes|no / correction: yes|no
Blocks whose fields cannot be extracted are not silently dropped: they are
reported in the output as "dropped", with their count and headings.

A block ends at the next level-2 heading of any kind, so a following
section (e.g. a checker's "## Missed-presentation record") is never
absorbed into a trial block. Kind labels are read in full, including
compound v2 labels ("instruction+material") and the out-of-taxonomy
bucket. Promotion and demotion are judged over the most recent window
(default 10 cases per kind), not over cumulative totals, per
data/trial-log-format.md and docs/design.md.

Promotion has three stated conditions in docs/design.md; this script
judges two of them mechanically and says so per condition in the
"promotion" object of each kind's output:
  rate_window          the most recent window meets the rate condition
                       (>= 80% matches + adopted-with-edits, zero
                       incidents, zero corrections);
  consecutive_windows  the window of the same size immediately before
                       it also meets the rate condition;
  residence            NOT judged: the trial log does not record
                       level-change history, so the 7-day minimum
                       residence cannot be derived from it. Reported
                       as "not_judged", never silently assumed.
The "overall" field is "met" only if every stated condition is judged
and met; while residence is unjudged it reads "indeterminate" when the
judged conditions hold and "not_met" when one of them fails.
"""
import re, sys, json, collections
import pathlib
path = sys.argv[1] if len(sys.argv) > 1 else str(pathlib.Path(__file__).parent / "trial-log.md")
text = open(path).read()
blocks = re.findall(r"## T\d+.*?(?=^## |\Z)", text, re.M | re.S)
WINDOW = 10
entries = collections.defaultdict(list)
dropped = []
OUTCOMES = ("adopted_as_is", "adopted_with_edits", "self_typed", "no_response")
for b in blocks:
    kind = re.search(r"kind:\s*([\w+.-]+)", b)
    res = re.search(r"outcome:\s*(adopted_as_is|adopted_with_edits|self_typed|no_response)", b)
    if not (kind and res):
        # Do not drop silently: free-form blocks are detected and reported
        # as dropped, so the aggregate is known to undercount.
        header = b.splitlines()[0] if b.splitlines() else "(no heading)"
        missing = [name for name, m in (("kind", kind), ("outcome", res)) if not m]
        dropped.append({"heading": header, "missing_fields": missing})
        continue
    entries[kind.group(1)].append({
        "outcome": res.group(1),
        "incident": bool(re.search(r"incident:\s*yes", b)),
        "correction": bool(re.search(r"correction:\s*yes", b)),
    })
def window_breakdown(win):
    wc = collections.Counter(e["outcome"] for e in win)
    wc["incident"] = sum(e["incident"] for e in win)
    wc["correction"] = sum(e["correction"] for e in win)
    return wc


def window_meets_rate(win, wc):
    good = wc["adopted_as_is"] + wc["adopted_with_edits"]
    return (len(win) >= WINDOW and good / len(win) >= 0.8
            and wc["incident"] == 0 and wc["correction"] == 0)


out = {}
for k, ents in entries.items():
    total = window_breakdown(ents)
    win = ents[-WINDOW:]
    wc = window_breakdown(win)
    prev = ents[-2 * WINDOW:-WINDOW]
    pc = window_breakdown(prev)
    rate_ok = window_meets_rate(win, wc)
    consecutive_ok = window_meets_rate(prev, pc)
    promotion = {
        "rate_window": "met" if rate_ok else "not_met",
        "consecutive_windows": "met" if consecutive_ok else "not_met",
        # The trial log records outcomes, not level changes, so the
        # 7-day residence condition has no input here. Mark it, do not
        # fake it; "overall" therefore never reads "met" from this
        # script alone.
        "residence": "not_judged — level-change history is not recorded in the log",
        "overall": "indeterminate" if (rate_ok and consecutive_ok) else "not_met",
    }
    out[k] = {"n": len(ents), "breakdown": dict(total),
              "window_n": len(win), "window_breakdown": dict(wc),
              "previous_window_n": len(prev), "previous_window_breakdown": dict(pc),
              "promotion": promotion,
              "demotion_condition": "incident -> immediate demotion" if wc["incident"] else ("2 corrections -> demotion" if wc["correction"] >= 2 else "none")}
if dropped:
    out["dropped"] = {"count": len(dropped),
                  "breakdown": dropped,
                  "note": "blocks whose kind/outcome fields are not machine-readable are not included in the aggregate; the aggregate undercounts the record"}
    print(f"warning: {len(dropped)} blocks dropped from aggregation (free-form). See 'dropped' in the output JSON", file=sys.stderr)
print(json.dumps(out, ensure_ascii=False, indent=1) if out else "no records (no trial results yet)")
