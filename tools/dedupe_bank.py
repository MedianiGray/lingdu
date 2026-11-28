#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""去重与剔坏题（先 dry-run，加 --apply 才写回）。"""
import json, os, sys, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QP = os.path.join(ROOT, "data", "questions.json")
D = json.load(open(QP, encoding="utf-8"))
QS = D["questions"]
BROKEN = {13127, 13214}

def key(q):
    return (q["q"].strip(), tuple(o.strip() for o in (q.get("o") or [])), tuple(sorted(q.get("a", []))))

keep, drop = [], []
seen = {}
for q in QS:
    if q["id"] in BROKEN:
        drop.append((q, "broken"))
        continue
    k = (q.get("b"), key(q))
    if k in seen:
        drop.append((q, "dup:" + str(seen[k])))
        continue
    seen[k] = q["id"]
    keep.append(q)

print("before", len(QS), "after", len(keep), "dropped", len(drop))
print("by reason", collections.Counter(r.split(":")[0] for _, r in drop))
print("banks after", dict(collections.Counter(q["bn"] for q in keep)))
print("tiers after", dict(collections.Counter(q["tier"] for q in keep)))

if "--apply" in sys.argv:
    D["questions"] = keep
    D["count"] = len(keep)
    json.dump(D, open(QP, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    json.dump([{"id": q["id"], "bn": q["bn"], "no": q["no"], "why": r.split(":")[0], "stem": q["q"][:80]}
               for q, r in drop],
              open(os.path.join(ROOT, "data", "removed.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    print("written")
