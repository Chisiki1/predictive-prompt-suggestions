#!/usr/bin/env python3
"""Unit regression tests for the pipeline/model/checker scripts.

Plain python, no pytest. Run: python3 tests/run_unit_tests.py
Exits non-zero if any test fails.

Each test pins a behavior that a code review found broken and a fix
restored (see the repository's review records):

1. consult.py surfaces a missing decisions file (explicit ERROR marker
   and non-zero exit) instead of silently printing an empty result, and
   passes a check WARNING through as a normal result.
2. decided_check.py matches keywords case-insensitively.
3. evaluate.py evaluates leave-one-CASE-out through the production gate,
   with both means sharing one denominator and every case accounted for.
4. trial_aggregate.py judges promotion on the most recent 10-case window,
   keeps compound / out-of-taxonomy kind labels intact, and does not let a
   following Missed-presentation record leak into a trial block. Its
   promotion output judges the rate window and the two-consecutive-
   windows condition separately, and marks the residence condition
   not_judged (the log records no level-change history), so the overall
   verdict never reads "met" on judged conditions alone.
5. trial_coverage_check.py counts only self_update.py's own dated entry
   lines in the model CHANGELOG, so live rows without a self-update are
   detected against the shipped CHANGELOG.
6. model._lower_bounds uses the global estimate until a chat category has
   at least MIN_CATEGORY_N observations for a strategy.
"""
import json, pathlib, shutil, subprocess, sys, tempfile

ROOT = pathlib.Path(__file__).parent.parent
PY = sys.executable
FAILURES = []


def run(args, **kw):
    return subprocess.run([PY] + [str(a) for a in args],
                          capture_output=True, text=True, **kw)


def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name + (f" -- {detail}" if not cond and detail else ""))
    if not cond:
        FAILURES.append(name)


def make_tree():
    """A scratch copy of the runnable tree (operator data absent by default)."""
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="pps-test-"))
    for sub in ("pipeline", "model", "checker", "data"):
        shutil.copytree(ROOT / sub, tmp / sub)
    (tmp / "model" / "dataset.jsonl").write_text(
        (ROOT / "data" / "dataset.sample.jsonl").read_text())
    return tmp


# --- 1. consult.py error surfacing -------------------------------------------
def test_consult():
    tmp = make_tree()
    # No decisions.jsonl anywhere (only the .example file ships): the check
    # must fail loudly, not print an empty "pass".
    r = run([tmp / "pipeline" / "consult.py", "ops", "Loan reference books overnight please"])
    check("consult missing decisions: non-zero exit", r.returncode == 2, f"rc={r.returncode}")
    check("consult missing decisions: ERROR marker",
          "ERROR: decisions file not found" in r.stdout, r.stdout.strip()[-120:])
    # With a decisions file placed, a WARNING is a normal result (exit 0).
    shutil.copy(tmp / "data" / "decisions.example.jsonl", tmp / "data" / "decisions.jsonl")
    r = run([tmp / "pipeline" / "consult.py", "research",
             "Loan reference books overnight should be extended"])
    check("consult warning passthrough: exit 0", r.returncode == 0, f"rc={r.returncode}")
    check("consult warning passthrough: WARNING shown", "WARNING" in r.stdout, r.stdout)


# --- 2. decided_check.py case-insensitivity ----------------------------------
def test_decided_check():
    dec = ROOT / "data" / "decisions.example.jsonl"
    r = run([ROOT / "pipeline" / "decided_check.py",
             "Loan reference books overnight should be extended", dec])
    check("decided_check capitalized candidate hits lowercase keyword",
          r.returncode == 1 and "WARNING" in r.stdout, f"rc={r.returncode} out={r.stdout.strip()}")
    r = run([ROOT / "pipeline" / "decided_check.py", "an unrelated candidate", dec])
    check("decided_check unrelated candidate passes",
          r.returncode == 0 and "string check OK" in r.stdout, f"rc={r.returncode}")


# --- 3. evaluate.py case-wise leave-one-out ----------------------------------
def test_evaluate():
    tmp = make_tree()
    r = run([tmp / "model" / "evaluate.py"])
    out = json.loads(r.stdout)
    total_cases = len({json.loads(l)["case"] for l in
                       (ROOT / "data" / "dataset.sample.jsonl").read_text().splitlines() if l.strip()})
    check("evaluate: every case accounted for",
          out["evaluated_cases"] + out["gate_abstentions"] + out["unscored_cases"] == total_cases,
          str(out))
    check("evaluate: evaluated_cases is a case count, not a row count",
          out["evaluated_cases"] <= total_cases, str(out))
    check("evaluate: sample values (paired denominators)",
          out["evaluated_cases"] == 6 and out["gate_abstentions"] == 0
          and out["unscored_cases"] == 4
          and out["gate_selection_mean_outcome"] == 0.333
          and out["fixed_B_mean_outcome"] == 0.667, str(out))
    r2 = run([tmp / "model" / "evaluate.py"])
    check("evaluate: deterministic", r2.stdout == r.stdout)


# --- 4. trial_aggregate.py windowing, labels, block boundaries ---------------
def test_trial_aggregate():
    lines = []
    for i in range(1, 16):  # judgment: first 5 self_typed, last 10 adopted
        out = "self_typed" if i <= 5 else "adopted_as_is"
        lines.append(f"## T{i} 2026-01-{i:02d} 10:00 / kind: judgment\n"
                     f"candidates presented: x\noutcome: {out} / incident: no / correction: no\n")
    lines.append("## T16 2026-01-16 10:00 / kind: instruction+material\n"
                 "candidates presented: y\noutcome: adopted_as_is / incident: no / correction: no\n")
    lines.append("## T17 2026-01-17 10:00 / kind: out-of-taxonomy\n"
                 "candidates presented: z\noutcome: self_typed / incident: no / correction: no\n")
    lines.append("## T18 2026-01-18 10:00 / kind: status\n"
                 "candidates presented: w\noutcome: adopted_as_is / incident: no / correction: no\n")
    for i in range(19, 39):  # question: 20 adopted blocks = two full windows
        lines.append(f"## T{i} 2026-01-{((i - 1) % 28) + 1:02d} 12:00 / kind: question\n"
                     "candidates presented: q\noutcome: adopted_as_is / incident: no / correction: no\n")
    lines.append("## Missed-presentation record 2026-01-18 11:00 / kind: unclassified "
                 "(mechanical detection) / detector: checker\n"
                 "target: chat_id x seq 1. note in review: incident: yes was discussed "
                 "for another chat\ndisposition: candidate (observe)\n"
                 "rule_id: reply-options-presentation / ref: chat_id=x seq=1\n")
    log = pathlib.Path(tempfile.mkdtemp(prefix="pps-log-")) / "trial-log.md"
    log.write_text("\n".join(lines))
    r = run([ROOT / "pipeline" / "trial_aggregate.py", log])
    out = json.loads(r.stdout)
    j = out.get("judgment", {})
    jp = j.get("promotion", {})
    check("aggregate: promotion rate judged on last-10 window (cumulative would fail)",
          jp.get("rate_window") == "met" and j.get("window_n") == 10
          and j.get("window_breakdown", {}).get("adopted_as_is") == 10, json.dumps(j))
    check("aggregate: short previous window fails the consecutive-windows condition",
          j.get("previous_window_n") == 5 and jp.get("consecutive_windows") == "not_met"
          and jp.get("overall") == "not_met", json.dumps(jp))
    check("aggregate: residence marked not_judged, never silently assumed",
          str(jp.get("residence", "")).startswith("not_judged"), json.dumps(jp))
    q = out.get("question", {})
    qp = q.get("promotion", {})
    check("aggregate: two full met windows -> consecutive met, overall indeterminate",
          q.get("previous_window_n") == 10 and qp.get("rate_window") == "met"
          and qp.get("consecutive_windows") == "met" and qp.get("overall") == "indeterminate",
          json.dumps(qp))
    check("aggregate: compound kind label kept whole", "instruction+material" in out,
          ", ".join(out.keys()))
    check("aggregate: out-of-taxonomy label kept whole", "out-of-taxonomy" in out,
          ", ".join(out.keys()))
    s = out.get("status", {})
    check("aggregate: Missed-presentation record does not leak into prior block",
          s.get("window_breakdown", {}).get("incident") == 0
          and s.get("demotion_condition") == "none", json.dumps(s))


# --- 5. trial_coverage_check.py CHANGELOG entry counting ---------------------
def test_coverage_check():
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="pps-cov-"))
    (tmp / "checker").mkdir(); (tmp / "model").mkdir(); (tmp / "state").mkdir()
    shutil.copy(ROOT / "checker" / "trial_coverage_check.py", tmp / "checker")
    shutil.copy(ROOT / "model" / "CHANGELOG.md", tmp / "model")
    shutil.copy(ROOT / "model" / "MODEL_VERSION", tmp / "model")
    # Sample dataset carries 2 live rows; the shipped CHANGELOG has no
    # self-update entry lines, so the inconsistency must be reported.
    shutil.copy(ROOT / "data" / "dataset.sample.jsonl", tmp / "model" / "dataset.jsonl")
    (tmp / "state" / "trial-log.md").write_text("")
    import os
    env = dict(os.environ, PPS_STATE_DIR=str(tmp / "state"))
    r = run([tmp / "checker" / "trial_coverage_check.py"], env=env)
    out = json.loads(r.stdout)
    check("coverage: missed self-update detected against shipped CHANGELOG",
          r.returncode == 1
          and any("missed self-update" in i for i in out["inconsistencies"]),
          json.dumps(out["inconsistencies"]))
    # Positive control: two dated entry lines in self_update.py's format
    # reconcile the same 2 live rows.
    with open(tmp / "model" / "CHANGELOG.md", "a") as f:
        f.write("- 2026-01-01 v1.0.1: live result added (X/C/hit); dataset recalibrated\n")
        f.write("- 2026-01-02 v1.0.2: live result added (Y/C/partial); dataset recalibrated\n")
    r = run([tmp / "checker" / "trial_coverage_check.py"], env=env)
    out = json.loads(r.stdout)
    check("coverage: dated entry lines reconcile live rows",
          not any("missed self-update" in i for i in out["inconsistencies"]),
          json.dumps(out["inconsistencies"]))


# --- 6. model category-fallback threshold ------------------------------------
def test_category_fallback():
    sys.path.insert(0, str(ROOT / "model"))
    import model
    rows = []
    for i in range(10):
        rows.append({"round": 1, "case": f"B{i}", "chat": "research", "strategy": "B", "outcome": 1.0})
        rows.append({"round": 1, "case": f"C{i}", "chat": "research", "strategy": "C", "outcome": 1.0})
    rows.append({"round": "live", "case": "Cx", "chat": "ops", "strategy": "C", "outcome": 0.0})
    for i in range(4):
        rows.append({"round": 1, "case": f"D{i}", "chat": "research", "strategy": "D", "outcome": 1.0})
    lb = model._lower_bounds(rows, "ops", 1, 1)
    check("model: one category observation does not discard the global record",
          lb["C"] > lb["D"], str({k: round(v, 3) for k, v in lb.items()}))
    for i in range(5):  # category reaches 6 observations, all misses
        rows.append({"round": "live", "case": f"Cy{i}", "chat": "ops", "strategy": "C", "outcome": 0.0})
    lb = model._lower_bounds(rows, "ops", 1, 1)
    check("model: category estimate takes over at >= MIN_CATEGORY_N observations",
          lb["C"] < lb["D"], str({k: round(v, 3) for k, v in lb.items()}))


if __name__ == "__main__":
    for test in (test_consult, test_decided_check, test_evaluate,
                 test_trial_aggregate, test_coverage_check, test_category_fallback):
        try:
            test()
        except Exception as e:  # an exception is a failure, not an abort
            print(f"FAIL {test.__name__} raised {type(e).__name__}: {e}")
            FAILURES.append(test.__name__)
    if FAILURES:
        print(f"\n{len(FAILURES)} test(s) FAILED: {', '.join(FAILURES)}")
        sys.exit(1)
    print("\nall unit tests passed")
