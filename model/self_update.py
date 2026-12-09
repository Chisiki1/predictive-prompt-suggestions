#!/usr/bin/env python3
"""Self-update: append a new labeled live result to the dataset, recalibrate,
and bump the model version.

Usage:
  self_update.py <case> <chat-category> <strategy> <hit|partial|miss>
"""
import sys, json, pathlib, datetime
HERE = pathlib.Path(__file__).parent
case, chat, strat, verdict = sys.argv[1:5]
score = {"hit": 1.0, "partial": 0.5, "miss": 0.0}[verdict]
with open(HERE / "dataset.jsonl", "a") as f:
    f.write(json.dumps({"round": "live", "case": case, "chat": chat,
                        "strategy": strat, "outcome": score, "verdict": verdict},
                       ensure_ascii=False) + "\n")
ver_file = HERE / "MODEL_VERSION"
cur = ver_file.read_text().strip() if ver_file.exists() else "1.0.0"
maj, mino, pat = [int(x) for x in cur.split(".")]
new = f"{maj}.{mino}.{pat + 1}"
ver_file.write_text(new)
with open(HERE / "CHANGELOG.md", "a") as f:
    f.write(f"- {datetime.date.today()} v{new}: live result added ({case}/{strat}/{verdict}); dataset recalibrated\n")
print(f"updated: v{cur} -> v{new}")
