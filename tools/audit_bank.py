#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""题库体检：题量、答案、选项、重复题干、分档覆盖。"""
import json, os, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = json.load(open(os.path.join(ROOT, "data", "questions.json"), encoding="utf-8"))
QS = D["questions"]

print("count", len(QS))
print("unique ids", len({q["id"] for q in QS}))
bad_ans = [q["id"] for q in QS if not q.get("a")]
bad_letter = []
for q in QS:
    opts = q.get("o") or []
    letters = "ABCDEF"[: len(opts)]
    for l in q.get("a", []):
        if l not in letters:
            bad_letter.append(q["id"])
            break
print("empty answer", len(bad_ans), "bad letters", len(bad_letter))
print("types", dict(collections.Counter(q.get("t") for q in QS)))
print("tiers", dict(collections.Counter(q.get("tier") for q in QS)))
print("banks", dict(collections.Counter(q.get("bn") for q in QS)))
print("empty stem", sum(1 for q in QS if not (q.get("q") or "").strip()))
print("opt counts", dict(collections.Counter(len(q.get("o") or []) for q in QS)))
stems = collections.Counter(q["q"].strip() for q in QS)
dups = [(s, c) for s, c in stems.items() if c > 1]
print("dup stems", len(dups), "dup rows", sum(c - 1 for _, c in dups))
print("top dups", [(s[:34], c) for s, c in dups[:3]])
print("empty explain", sum(1 for q in QS if not q.get("explain")))
print("empty topic", sum(1 for q in QS if not q.get("topic")))
print("single with 1 option", sum(1 for q in QS if q.get("t") == "s" and len(q.get("o") or []) < 2))
print("multi with 1 answer", sum(1 for q in QS if q.get("t") == "m" and len(q.get("a") or []) < 2))
