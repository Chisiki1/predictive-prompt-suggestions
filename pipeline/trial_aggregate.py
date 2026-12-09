#!/usr/bin/env python3
"""Aggregation of the trial log and the mechanical promotion/demotion
judgment for automation levels.

Usage: trial_aggregate.py [path to trial-log.md]

Each trial-log block is expected to contain:
  ## T<n> YYYY-MM-DD HH:MM / kind: <judgment|status|correction|question|material>
  outcome: adopted_as_is|adopted_with_edits|self_typed|no_response / incident: yes|no / correction: yes|no
Blocks whose fields cannot be extracted are not silently dropped: they are
reported in the output as "dropped", with their count and headings.
"""
import re, sys, json, collections
import pathlib
path = sys.argv[1] if len(sys.argv) > 1 else str(pathlib.Path(__file__).parent / "trial-log.md")
text = open(path).read()
blocks = re.findall(r"## T\d+.*?(?=^## T\d+|\Z)", text, re.M | re.S)
stats = collections.defaultdict(lambda: collections.Counter())
dropped = []
OUTCOMES = ("adopted_as_is", "adopted_with_edits", "self_typed", "no_response")
for b in blocks:
    kind = re.search(r"kind:\s*(\w+)", b)
    res = re.search(r"outcome:\s*(adopted_as_is|adopted_with_edits|self_typed|no_response)", b)
    if not (kind and res):
        # Do not drop silently: free-form blocks are detected and reported
        # as dropped, so the aggregate is known to undercount.
        header = b.splitlines()[0] if b.splitlines() else "(no heading)"
        missing = [name for name, m in (("kind", kind), ("outcome", res)) if not m]
        dropped.append({"heading": header, "missing_fields": missing})
        continue
    k = kind.group(1)
    stats[k][res.group(1)] += 1
    if re.search(r"incident:\s*yes", b): stats[k]["incident"] += 1
    if re.search(r"correction:\s*yes", b): stats[k]["correction"] += 1
out = {}
for k, c in stats.items():
    total = sum(v for key, v in c.items() if key in OUTCOMES)
    good = c["adopted_as_is"] + c["adopted_with_edits"]
    recent_ok = total >= 10 and good / max(total, 1) >= 0.8 and c["incident"] == 0 and c["correction"] == 0
    out[k] = {"n": total, "breakdown": dict(c), "promotion_condition": "met" if recent_ok else "not_met",
              "demotion_condition": "incident -> immediate demotion" if c["incident"] else ("2 corrections -> demotion" if c["correction"] >= 2 else "none")}
if dropped:
    out["dropped"] = {"count": len(dropped),
                  "breakdown": dropped,
                  "note": "blocks whose kind/outcome fields are not machine-readable are not included in the aggregate; the aggregate undercounts the record"}
    print(f"warning: {len(dropped)} blocks dropped from aggregation (free-form). See 'dropped' in the output JSON", file=sys.stderr)
print(json.dumps(out, ensure_ascii=False, indent=1) if out else "no records (no trial results yet)")
