#!/usr/bin/env python3
"""decisionlog - a troubleshooting decision journal.

Logs the chain: symptom -> hypothesis -> action -> outcome, plus confidence.
Built from real IT-support practice: people remember the fix, not the reasoning.
"""

import argparse
import json
import os
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_FILE = Path.home() / ".decisionlog.json"


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load(path):
    if not path.exists():
        return {"cases": []}
    with path.open("r", encoding="utf-8") as f:
        try:
            data = json.load(f)
        except json.JSONDecodeError:
            die(f"corrupt data file: {path}")
    data.setdefault("cases", [])
    return data


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")


def die(msg):
    print(f"error: {msg}", file=sys.stderr)
    raise SystemExit(1)


def prompt(label, default=None):
    suffix = f" [{default}]" if default else ""
    value = input(f"? {label}{suffix}: ").strip()
    return value or default or ""


def ask_confidence():
    while True:
        raw = prompt("confidence (1-5)", "3")
        if raw.isdigit() and 1 <= int(raw) <= 5:
            return int(raw)
        print("  enter a number from 1 to 5")


SUCCESS_PREFIXES = (
    "ok", "solved", "fixed", "yes", "stabil", "stable", "resolved",
    "berjaya", "selesai",
)


def is_success(action):
    """One shared classifier. Structured field wins; old data falls back
    to a prefix match on outcome (never 'contains': 'volts ok' is failure)."""
    if "success" in action:
        return bool(action["success"])
    outcome = (action.get("outcome") or "").strip().lower()
    return any(outcome.startswith(p) for p in SUCCESS_PREFIXES)


# ---------------------------------------------------------------- commands

def cmd_new(args, data):
    case = {
        "id": len(data["cases"]) + 1,
        "created": now(),
        "symptom": prompt("gejala / symptom"),
        "environment": prompt("environment (PC/server/network)", "pc"),
        "hypotheses": [],
        "actions": [],
        "status": "open",
    }
    data["cases"].append(case)
    save(args.file, data)
    print(f"case #{case['id']} created")


def cmd_act(args, data):
    if not data["cases"]:
        die("no cases yet - run 'new' first")
    case = data["cases"][-1]
    if case["status"] == "solved":
        die("last case is already solved - run 'new' to start another")

    hypothesis = prompt("hipotesis / hypothesis")
    action = prompt("tindakan / action")
    outcome = prompt("hasil / outcome")
    success = prompt("hipotesis ni betul? / hypothesis correct? (y/n)", "n").lower() in ("y", "yes")
    confidence = ask_confidence()
    solved = prompt("selesai? (y/n)", "n").lower() in ("y", "yes")

    case["hypotheses"].append(hypothesis)
    case["actions"].append({
        "hypothesis": hypothesis,
        "action": action,
        "outcome": outcome,
        "success": success,
        "confidence": confidence,
        "time": now(),
    })
    if solved:
        case["status"] = "solved"
        case["solved"] = now()
    save(args.file, data)
    print(f"action #{len(case['actions'])} logged on case #{case['id']}"
          + (" — SOLVED" if solved else ""))


def cmd_list(args, data):
    if not data["cases"]:
        print("no cases logged yet")
        return
    for i, c in enumerate(data["cases"], 1):
        mark = "✓" if c["status"] == "solved" else "…"
        print(f"[{mark}] #{i:>3}  {c['created'][:10]}  {c['symptom'][:60]}")
        for i, a in enumerate(c["actions"], 1):
            print(f"          {i}. {a['hypothesis']} → {a['action']}"
                  f" → {a['outcome']} (confidence {a['confidence']}/5)")


def cmd_stats(args, data):
    cases = data["cases"]
    if not cases:
        print("no data yet")
        return
    solved = [c for c in cases if c["status"] == "solved"]
    all_actions = [a for c in cases for a in c["actions"]]
    attempts = [len(c["actions"]) for c in solved]
    print(f"Total cases      : {len(cases)}")
    print(f"Solved           : {len(solved)}")
    print(f"Unsolved         : {len(cases) - len(solved)}")
    if attempts:
        print(f"Avg attempts     : {sum(attempts)/len(attempts):.1f}")
    if all_actions:
        conf = [a["confidence"] for a in all_actions]
        print(f"Avg confidence   : {sum(conf)/len(conf):.1f}/5")

    # which hypotheses actually solved things
    good = Counter()
    bad = Counter()
    for c in cases:
        if c["status"] != "solved":
            continue
        for a in c["actions"]:
            if is_success(a):
                good[a["hypothesis"]] += 1
            else:
                bad[a["hypothesis"]] += 1
    print("\nHypothesis accuracy:")
    for h, n in (good + bad).most_common():
        total = good[h] + bad[h]
        print(f"  {h:<35} {good[h]}/{total} correct ({good[h]*100//total}%)")


def cmd_signature(args, data):
    """Find repeated wrong first-guesses: Kovak's own failure signature."""
    wrong_first = Counter()
    right_any = Counter()
    for c in data["cases"]:
        actions = c["actions"]
        if not actions:
            continue
        first = actions[0]
        if not is_success(first):
            wrong_first[first["hypothesis"]] += 1
        for a in actions:
            if is_success(a):
                right_any[a["hypothesis"]] += 1

    if not wrong_first and not right_any:
        print("not enough data yet - log a few cases first")
        return
    print("Your troubleshooting fingerprint\n")
    if wrong_first:
        print("Most common WRONG first guess:")
        for h, n in wrong_first.most_common(5):
            print(f"  ⚠ {n}×  {h}")
    if right_any:
        print("\nMost reliable hypothesis:")
        for h, n in right_any.most_common(5):
            print(f"  ✓ {n}×  {h}")


def cmd_export(args, data):
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")
    print(f"exported {len(data['cases'])} cases → {out}")
    print(f"open viewer.html next to it (or set data file in the viewer)")


def build_parser():
    p = argparse.ArgumentParser(
        prog="decisionlog",
        description="A troubleshooting decision journal: symptom → hypothesis → action → outcome.",
    )
    p.add_argument("--file", type=Path, default=DEFAULT_FILE,
                   help=f"data file (default: {DEFAULT_FILE})")
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("new", help="start a new case").set_defaults(func=cmd_new)
    sub.add_parser("act", help="log a hypothesis/action on the latest case").set_defaults(func=cmd_act)
    sub.add_parser("list", help="list all cases").set_defaults(func=cmd_list)
    sub.add_parser("stats", help="show aggregate stats").set_defaults(func=cmd_stats)
    sub.add_parser("signature", help="show your repeat-mistake fingerprint").set_defaults(func=cmd_signature)
    ex = sub.add_parser("export", help="export data for viewer.html")
    ex.add_argument("--output", default="data.json")
    ex.set_defaults(func=cmd_export)
    return p


def main():
    args = build_parser().parse_args()
    data = load(args.file)
    args.func(args, data)


if __name__ == "__main__":
    main()
