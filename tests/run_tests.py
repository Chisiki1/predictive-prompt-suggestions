#!/usr/bin/env python3
"""Acceptance tests for the reply conformance checker (mechanical layer).

Each case feeds a synthetic input batch (tests/fixtures/<case>.json) to
checker/reply_options_check.py in --dry-run mode and compares the run
summary's counters and flag sequences against tests/expected/<case>.expected.json.

The fixture shapes reproduce the failure shapes the checker was built for:
substantive turn-final replies that closed with no options token, no options
call, and no prose suggestion (confirmed flag); replies with a prose marker
only (candidate); and the suppression and hold rules that keep the checker
from flagging receipts, its own correction replies, excluded chats, new
chats, and turns that have not closed yet.

All fixture text is synthetic. Requires PyYAML (the checker's only
dependency).

Usage: python3 tests/run_tests.py
Exit code 0 = all cases pass.
"""
import json, pathlib, subprocess, sys

HERE = pathlib.Path(__file__).parent
ROOT = HERE.parent
CHECKER = ROOT / "checker" / "reply_options_check.py"
PARAMS = HERE / "fixtures" / "params.yaml"

CASES = {
    "confirmed_flag": None,
    "candidate_marker": None,
    "ok_token": None,
    "ok_same_turn_options": None,
    "below_threshold": None,
    "pending_newest": None,
    "candidate_no_evidence": None,
    "suppressed_excluded": None,
    "suppressed_receipt": HERE / "fixtures" / "state_receipt.json",
    "suppressed_correction": HERE / "fixtures" / "state_correction.json",
}

FIELDS = ("scanned", "ok", "below_threshold", "suppressed_receipt",
          "suppressed_correction", "suppressed_excluded", "held_new_chat",
          "pending_newest")


def summarize(out: dict) -> dict:
    s = {f: out[f] for f in FIELDS}
    s["confirmed_seqs"] = [e["seq"] for e in out["confirmed"]]
    s["candidate_seqs"] = [e["seq"] for e in out["candidate"]]
    return s


def main() -> int:
    failures = 0
    for case, state in CASES.items():
        cmd = [sys.executable, str(CHECKER),
               "--input", str(HERE / "fixtures" / f"{case}.json"),
               "--params", str(PARAMS),
               "--state", str(state or (HERE / "fixtures" / "no-such-state.json")),
               "--log", str(HERE / "fixtures" / "no-such-log.md"),
               "--dry-run"]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0:
            print(f"FAIL {case}: checker exited {proc.returncode}\n{proc.stderr}")
            failures += 1
            continue
        got = summarize(json.loads(proc.stdout))
        want = json.loads((HERE / "expected" / f"{case}.expected.json").read_text())
        if got == want:
            print(f"PASS {case}")
        else:
            failures += 1
            print(f"FAIL {case}:")
            for k in want:
                if got.get(k) != want[k]:
                    print(f"  {k}: expected {want[k]}, got {got.get(k)}")
    print(f"\n{len(CASES) - failures}/{len(CASES)} cases passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
