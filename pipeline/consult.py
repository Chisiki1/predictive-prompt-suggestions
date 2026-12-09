#!/usr/bin/env python3
"""Batch check at a decision point (the entry point the LLM layer calls).

Usage: consult.py <chat-category> <candidate 1> [candidate 2]

Returns: (1) the calibration model's activation-gate recommendation, and
(2) the decided-items check result for each candidate.

A failed check is never silent: if the decisions file is missing or the
check subprocess fails, each affected candidate is reported with an
explicit ERROR marker and this script exits non-zero (2), so a failure
cannot be mistaken for a pass. A WARNING from the check (the candidate
touches a decided item) is a normal result, not an error.
"""
import sys, subprocess, pathlib
HERE = pathlib.Path(__file__).parent
MODEL_DIR = HERE.parent / "model"
if not MODEL_DIR.exists():
    MODEL_DIR = HERE / "prompt_model"
sys.path.insert(0, str(MODEL_DIR))
from model import load, gate
chat = sys.argv[1]
cands = sys.argv[2:]
rows = load()
print("activation gate:", gate(rows, chat))
decisions = HERE / "decisions.jsonl"
if not decisions.exists():
    decisions = HERE.parent / "data" / "decisions.jsonl"
failed = False
for c in cands:
    if not decisions.exists():
        print(f"candidate '{c[:40]}': ERROR: decisions file not found: {decisions}")
        failed = True
        continue
    r = subprocess.run(["python3", str(HERE / "decided_check.py"), c, str(decisions)],
                       capture_output=True, text=True)
    if r.returncode != 0 and not r.stdout.startswith("WARNING"):
        err_lines = r.stderr.strip().splitlines()
        err = err_lines[-1] if err_lines else f"exit code {r.returncode} with no output"
        print(f"candidate '{c[:40]}': ERROR: decided-items check failed: {err}")
        failed = True
    else:
        print(f"candidate '{c[:40]}':", r.stdout.strip())
sys.exit(2 if failed else 0)
