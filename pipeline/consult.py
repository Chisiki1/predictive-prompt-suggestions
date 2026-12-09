#!/usr/bin/env python3
"""Batch check at a decision point (the entry point the LLM layer calls).

Usage: consult.py <chat-category> <candidate 1> [candidate 2]

Returns: (1) the calibration model's activation-gate recommendation, and
(2) the decided-items check result for each candidate.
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
for c in cands:
    r = subprocess.run(["python3", str(HERE / "decided_check.py"), c, str(decisions)],
                       capture_output=True, text=True)
    print(f"candidate '{c[:40]}':", r.stdout.strip())
