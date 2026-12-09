#!/usr/bin/env python3
"""Reply conformance checker (rule_id: reply-options-presentation), mechanical layer.

This script performs mechanical judgment only: it applies the flag rules,
appends records to the trial log, and updates the scan cursor and counters in
the state file. It never calls an LLM. Final semantic judgment of candidates
is performed by a separate semantic layer (scheduled LLM runs); this script is
an upper-bound detector plus a candidate filter.

Input JSON (file or standard input):
{
  "items": [
    {"chat_id": "...", "agent_id": "...", "seq": 123, "chars": 1103,
     "has_token": false, "has_create_options": false, "tail": "last 400 chars"}
  ],
  "aux": {   // optional; evidence for items whose has_create_options is null
    "create_options": {"<agent_id>": [seq, ...]},
    "boundaries": {"<agent_id>": [seq, ...]}   // seqs of user/developer messages
  }
}
- When has_create_options is null, aux is used to determine mechanically
  whether an options call occurred within the same turn. If aux is also
  absent, the item is classified as a candidate, never as a confirmed flag.
- aux boundaries are also used to decide whether an item's turn has closed
  (whether a later boundary exists).

Flag rules:
- Scope: turn-final assistant replies whose body length is at least
  params.checker.checker_min_chars.
- Confirmed flag: no embed token, no create_options call, and no
  prose-suggestion marker.
- Candidate: a marker is present but no token (semantic adequacy is judged by
  the semantic layer).
- Suppression: items already receipted (prevents re-flagging the same reply);
  replies caused by the checker's own return (enforce mode); chats declared
  out of scope in params; new chats with fewer than checker_min_sample items
  of evidence (held, not flagged).
- The newest item of an agent may belong to a turn that has not closed yet;
  it is not judged, and the cursor is not advanced past it (unless aux
  boundaries confirm a later boundary).
- Counters are keyed by reply seq and are not reset by model behavior.

Usage:
  reply_options_check.py --input items.json [--dry-run]
  With --dry-run, nothing is written to the trial log or the state file;
  results are printed to standard output.
Output: a JSON run summary (suitable to keep as the run log).

Path defaults: the parameter file, state file, and trial log are resolved
relative to the repository root (the parent directory of this script's
directory); every path can be overridden on the command line.
"""
import argparse
import datetime
import json
import os
import pathlib
import sys

import yaml

HERE = pathlib.Path(__file__).parent
ROOT = HERE.parent


def now_local() -> datetime.datetime:
    return datetime.datetime.now().astimezone()


def default_path(name: str, *fallbacks: str) -> str:
    for cand in (ROOT / name, *[HERE / f for f in fallbacks]):
        if cand.exists():
            return str(cand)
    return str(ROOT / name)


def load_params(path: pathlib.Path) -> dict:
    doc = yaml.safe_load(path.read_text())
    chk = doc.get("checker") or {}
    return {
        "mode": chk.get("checker_mode", "observe"),
        "min_chars": int(chk.get("checker_min_chars", 200)),
        "min_sample": int(chk.get("checker_min_sample", 3)),
        "aux_lookback": int(chk.get("checker_aux_lookback", 5000)),
        "markers": list(chk.get("suggest_markers") or []),
        "excluded": {e["chat_id"]: e.get("reason", "") for e in (chk.get("checker_excluded_chats") or [])},
        "rule_id": chk.get("rule_id", "reply-options-presentation"),
    }


def empty_state(rule_id: str) -> dict:
    return {
        "version": 1,
        "rule_id": rule_id,
        "created_at": now_local().isoformat(timespec="seconds"),
        "last_scan_at": None,
        "agents": {},
        "totals": {
            "scans": 0,
            "flags_confirmed": 0,
            "flags_candidate": 0,
            "suppressed_receipt": 0,
            "suppressed_correction": 0,
            "suppressed_excluded": 0,
            "held_new_chat": 0,
        },
        "receipts": {},
        "awaiting_correction": {},
    }


def resolve_create_options(item: dict, aux: dict, lookback: int):
    """When has_create_options is null, decide from aux whether an options
    call happened within the same turn. Returns True/False, or None when the
    evidence is unavailable."""
    if item.get("has_create_options") is not None:
        return bool(item["has_create_options"])
    agent = item["agent_id"]
    calls = (aux.get("create_options") or {}).get(agent)
    if calls is None:
        return None
    seq = item["seq"]
    bounds = (aux.get("boundaries") or {}).get(agent) or []
    prev_bound = max([b for b in bounds if b < seq], default=None)
    lower = prev_bound if prev_bound is not None else seq - lookback
    return any(lower < c <= seq for c in calls)


def is_closed(item: dict, batch_max_seq: int, aux: dict) -> bool:
    """Whether the turn has closed (a later boundary exists, or a later
    turn-final item exists in the batch)."""
    if item["seq"] < batch_max_seq:
        return True
    bounds = (aux.get("boundaries") or {}).get(item["agent_id"]) or []
    return any(b > item["seq"] for b in bounds)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="-", help="input JSON path ('-' for standard input)")
    ap.add_argument("--params", default=os.environ.get("PPS_PARAMS") or default_path("config/params.yaml", "params.yaml"))
    ap.add_argument("--state", default=os.environ.get("PPS_STATE") or default_path("scan-state.json"))
    ap.add_argument("--log", default=os.environ.get("PPS_LOG") or default_path("trial-log.md"))
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    params = load_params(pathlib.Path(args.params))
    raw = sys.stdin.read() if args.input == "-" else pathlib.Path(args.input).read_text()
    payload = json.loads(raw)
    items = payload.get("items") or []
    aux = payload.get("aux") or {}

    state_path = pathlib.Path(args.state)
    state = json.loads(state_path.read_text()) if state_path.exists() else empty_state(params["rule_id"])
    totals = state["totals"]
    receipts = state["receipts"]
    awaiting = state["awaiting_correction"]

    stamp = now_local()
    stamp_log = stamp.strftime("%Y-%m-%d %H:%M")
    summary = {
        "scanned": 0, "ok": 0, "below_threshold": 0,
        "confirmed": [], "candidate": [],
        "suppressed_receipt": 0, "suppressed_correction": 0, "suppressed_excluded": 0,
        "held_new_chat": 0, "pending_newest": 0,
        "mode": params["mode"], "dry_run": args.dry_run,
    }
    records = []

    by_agent: dict[str, list[dict]] = {}
    for it in items:
        by_agent.setdefault(it["agent_id"], []).append(it)

    for agent_id, batch in sorted(by_agent.items()):
        batch.sort(key=lambda x: x["seq"])
        agent_state = state["agents"].setdefault(agent_id, {
            "chat_id": batch[0]["chat_id"], "mechanical_cursor": 0,
            "prev_mechanical_cursor": 0, "semantic_cursor": 0, "seen_turns": 0,
        })
        batch_max = batch[-1]["seq"]
        cursor_target = agent_state["mechanical_cursor"]
        for it in batch:
            summary["scanned"] += 1
            chat_id, seq = it["chat_id"], it["seq"]
            key = f"{chat_id}:{seq}"
            # Hold: the newest item may be in a turn that has not closed;
            # do not judge it and do not advance the cursor.
            if not is_closed(it, batch_max, aux):
                summary["pending_newest"] += 1
                continue
            cursor_target = max(cursor_target, seq)
            agent_state["seen_turns"] += 1
            # Suppression: out-of-scope chat
            if chat_id in params["excluded"]:
                summary["suppressed_excluded"] += 1
                totals["suppressed_excluded"] += 1
                continue
            # Suppression: already receipted (prevents re-flagging)
            if key in receipts:
                summary["suppressed_receipt"] += 1
                totals["suppressed_receipt"] += 1
                continue
            # Suppression: a reply caused by the checker's own return
            # (occurs only in enforce mode)
            ac = awaiting.get(chat_id)
            if ac and seq > ac.get("after_seq", 0) and ac.get("remaining", 0) > 0:
                ac["remaining"] -= 1
                if ac["remaining"] <= 0:
                    awaiting.pop(chat_id, None)
                summary["suppressed_correction"] += 1
                totals["suppressed_correction"] += 1
                receipts[key] = {"disposition": "suppressed_correction_reply",
                                 "recorded_at": stamp.isoformat(timespec="seconds")}
                continue
            # Hold: new chat with insufficient evidence
            if agent_state["seen_turns"] <= params["min_sample"]:
                summary["held_new_chat"] += 1
                totals["held_new_chat"] += 1
                continue
            # Substantiveness threshold
            if int(it.get("chars") or 0) < params["min_chars"]:
                summary["below_threshold"] += 1
                continue
            # Conforming: an embed token, or a create_options call in the same turn
            has_co = resolve_create_options(it, aux, params["aux_lookback"])
            if it.get("has_token") or has_co:
                summary["ok"] += 1
                continue
            # Prose-suggestion markers (in the tail text)
            tail = it.get("tail") or ""
            marker_hit = next((m for m in params["markers"] if m in tail), None)
            if has_co is None:
                disposition = "candidate"
                reason = "no evidence for create_options; not forced to a confirmed flag"
            elif marker_hit:
                disposition = "candidate"
                reason = f"prose-suggestion marker '{marker_hit}' present (semantic adequacy is judged by the semantic layer)"
            else:
                disposition = "confirmed"
                reason = "no token, no create_options call, and no prose-suggestion marker"
            entry = {"chat_id": chat_id, "agent_id": agent_id, "seq": seq,
                     "chars": it.get("chars"), "disposition": disposition, "reason": reason}
            if disposition == "confirmed":
                summary["confirmed"].append(entry)
                totals["flags_confirmed"] += 1
            else:
                summary["candidate"].append(entry)
                totals["flags_candidate"] += 1
            receipts[key] = {"disposition": "flagged_confirmed" if disposition == "confirmed" else "flagged_candidate",
                             "recorded_at": stamp.isoformat(timespec="seconds")}
            mode_note = ("checker_mode=observe: record only; no return is issued"
                         if params["mode"] == "observe" else f"checker_mode={params['mode']}")
            records.append(
                f"\n## Missed-presentation record {stamp_log} / kind: unclassified (mechanical detection) / detector: checker\n"
                f"target: chat_id {chat_id} (agent {agent_id}) seq {seq}, turn-final reply ({it.get('chars')} chars). {reason}\n"
                f"disposition: {disposition} ({mode_note})\n"
                f"rule_id: {params['rule_id']} / ref: chat_id={chat_id} seq={seq}\n"
            )
        # The cursor only moves monotonically.
        if cursor_target > agent_state["mechanical_cursor"]:
            agent_state["prev_mechanical_cursor"] = agent_state["mechanical_cursor"]
            agent_state["mechanical_cursor"] = cursor_target

    if not args.dry_run:
        if records:
            with open(args.log, "a") as f:
                f.writelines(records)
        state["last_scan_at"] = stamp.isoformat(timespec="seconds")
        totals["scans"] += 1
        state_path.write_text(json.dumps(state, ensure_ascii=False, indent=1))
    summary["records_written"] = 0 if args.dry_run else len(records)
    summary["would_write"] = records if args.dry_run else []
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
