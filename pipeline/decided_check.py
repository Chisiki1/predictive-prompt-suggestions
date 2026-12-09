#!/usr/bin/env python3
"""Decided-items check (mechanical layer): string-matches a candidate text
against the key phrases of currently active decision records.

Usage: decided_check.py <candidate text> [decisions.jsonl]

Note: this is string matching, not semantic matching. Paraphrases are
missed. A pass therefore means only "no string-level conflict with the
active decision records", and the check names itself accordingly.
Matching is case-insensitive (Unicode casefold on both sides), so a
capitalized sentence start cannot bypass a lowercase keyword.
"""
import sys, json, pathlib
cand = sys.argv[1]
path = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else pathlib.Path(__file__).parent / "decisions.jsonl"
records = [json.loads(l) for l in open(path) if l.strip()]
active = [r for r in records if r.get("status") == "accepted"]
cand_l = cand.casefold()
hits = [(r["id"], k) for r in active for k in r["keywords"] if k.casefold() in cand_l]
if hits:
    print("WARNING: candidate touches a decided/settled item:", " / ".join(f'{i}:{k}' for i, k in hits)); sys.exit(1)
print(f"string check OK: no conflict with {len(active)} active decision records (string matching only, not semantic)")
