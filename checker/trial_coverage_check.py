#!/usr/bin/env python3
"""Mechanical coverage check of the record surfaces (run daily): verifies
that the trial log and the calibration model agree with each other.

- The trial log is readable and its decision-point records can be counted.
- The number of live rows in the dataset matches the number of self-update
  entry lines in the model CHANGELOG (detects missed self-updates). Only
  lines in self_update.py's own output format ("- YYYY-MM-DD vX.Y.Z: ...")
  count; the CHANGELOG's explanatory prose bullets do not.
- MODEL_VERSION matches the latest version in the model CHANGELOG.
- When a checker state file exists, three checker checks are also performed:
  flag totals in the state file vs. checker records in the trial log;
  cursor monotonicity; freshness of last_scan_at.

Usage: trial_coverage_check.py [reference date YYYY-MM-DD]

Paths: runtime state files (trial-log.md, scan-state.json, params.yaml) are
resolved in the state directory — the PPS_STATE_DIR environment variable if
set, otherwise the repository root. The model lives in ../model relative to
this script.
"""
import json, os, pathlib, re, sys
HERE = pathlib.Path(__file__).parent
ROOT = HERE.parent
MODEL = ROOT / "model"
STATE_DIR = pathlib.Path(os.environ.get("PPS_STATE_DIR", ROOT))
issues = []

log_path = STATE_DIR / "trial-log.md"
log = log_path.read_text() if log_path.exists() else ""
if not log_path.exists():
    issues.append("trial-log.md not found in the state directory")
entries = re.findall(r"^## T\d+ ", log, re.M)
missed = len(re.findall(r"^## Missed-presentation record", log, re.M))

ds_path = MODEL / "dataset.jsonl"
ds = [json.loads(l) for l in open(ds_path) if l.strip()] if ds_path.exists() else []
live = [r for r in ds if r.get("round") == "live"]
chg_path = MODEL / "CHANGELOG.md"
chg = chg_path.read_text() if chg_path.exists() else ""
chg_n = len(re.findall(r"^- \d{4}-\d{2}-\d{2} v\d+\.\d+\.\d+:", chg, re.M))
ver_path = MODEL / "MODEL_VERSION"
ver = ver_path.read_text().strip() if ver_path.exists() else ""
if live and chg_n < len(live):
    issues.append(f"possible missed self-update: {len(live)} live rows vs. {chg_n} self-update entry lines in CHANGELOG")
if chg:
    latest = re.findall(r"v(\d+\.\d+\.\d+)", chg)
    if latest and latest[-1] != ver:
        issues.append(f"version mismatch: MODEL_VERSION={ver} / latest in CHANGELOG={latest[-1]}")
# --- Liveness and consistency of the reply conformance checker ---
checker_info = None
state_path = STATE_DIR / "scan-state.json"
if state_path.exists():
    import datetime
    st = json.loads(state_path.read_text())
    totals = st.get("totals") or {}
    state_flags = int(totals.get("flags_confirmed", 0)) + int(totals.get("flags_candidate", 0))
    log_flags = len(re.findall(r"detector: checker", log))
    # Check 1: flag totals vs. checker records in the trial log
    if state_flags != log_flags:
        issues.append(f"checker record mismatch: state totals {state_flags} flags vs. {log_flags} checker records in trial log")
    # Check 2: cursor monotonicity
    for aid, a in (st.get("agents") or {}).items():
        if int(a.get("mechanical_cursor", 0)) < int(a.get("prev_mechanical_cursor", 0)):
            issues.append(f"cursor regression: agent {aid} mechanical_cursor {a.get('mechanical_cursor')} < prev {a.get('prev_mechanical_cursor')}")
    # Check 3: freshness of last_scan_at (stale if older than 2x the scan
    # interval + 30 minutes; mode=off is out of scope)
    mode = "observe"
    interval = 30
    for cand in (STATE_DIR / "config" / "params.yaml", STATE_DIR / "params.yaml"):
        if cand.exists():
            try:
                import yaml
                chk = (yaml.safe_load(cand.read_text()) or {}).get("checker") or {}
                mode = chk.get("checker_mode", mode)
                interval = int(chk.get("checker_interval_min", interval))
            except Exception:
                pass
            break
    last = st.get("last_scan_at")
    age_min = None
    if last:
        dt = datetime.datetime.fromisoformat(last)
        age_min = (datetime.datetime.now(dt.tzinfo) - dt).total_seconds() / 60
        if mode != "off" and age_min > interval * 2 + 30:
            issues.append(f"checker scan may have stopped: {age_min:.0f} minutes since last_scan_at (limit {interval * 2 + 30})")
    elif mode != "off":
        issues.append("checker never scanned: scan-state.json exists but last_scan_at is missing")
    checker_info = {"mode": mode, "last_scan_at": last,
                    "age_minutes": None if age_min is None else round(age_min, 1),
                    "flag_total": state_flags, "checker_records_in_log": log_flags,
                    "scans": totals.get("scans")}
print(json.dumps({"decision_point_records": len(entries), "missed_presentation_records": missed,
                  "live_rows": len(live), "model_version": ver,
                  "checker": checker_info,
                  "inconsistencies": issues}, ensure_ascii=False, indent=1))
sys.exit(1 if issues else 0)
