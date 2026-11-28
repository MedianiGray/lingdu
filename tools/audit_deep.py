#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""深查：选项数量异常、字母越界、完全重复题。"""
import json, os, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QS = json.load(open(os.path.join(ROOT, "data", "questions.json"), encoding="utf-8"))["questions"]

over6 = [q for q in QS if len(q.get("o") or []) > 6]
print("options>6:", len(over6))
for q in over6:
    print("  id", q["id"], "|", q["bn"], "|", q["q"][:46], "| n=", len(q["o"]), "| a=", q["a"])
    print("    opts:", " / ".join(o[:18] for o in q["o"]))

bad = [q for q in QS if any(str(l).upper() > "F" for l in q.get("a", []) if str(l).isalpha())]
print("answer beyond F:", len(bad))
for q in bad[:5]:
    print("  id", q["id"], q["a"], len(q["o"]), q["q"][:40])

def key(q):
    return (q["q"].strip(), tuple(o.strip() for o in (q.get("o") or [])), tuple(sorted(q.get("a", []))))

exact = collections.Counter(key(q) for q in QS)
dups = [(k, c) for k, c in exact.items() if c > 1]
print("exact dup groups", len(dups), "extra rows", sum(c - 1 for _, c in dups))
for k, c in dups[:5]:
    print("  x%d" % c, k[0][:46], "| a=", k[2])

# 同题干但选项不同的“变体”
stem = collections.Counter(q["q"].strip() for q in QS)
variant = [s for s, c in stem.items() if c > 1]
print("same-stem groups", len(variant))
for s in variant[:3]:
    rows = [q for q in QS if q["q"].strip() == s]
    print("  stem:", s[:40], "->", [(len(r["o"]), "".join(r["a"])) for r in rows])
