# -*- coding: utf-8 -*-
"""合并 HCIA-AI 四子库全部解析到 data/explain.json"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import explain_hcia_1, explain_hcia_2, explain_hcia_3, explain_hcia_4
import explain_hcia_5, explain_rag, explain_chain, explain_agent

D = os.path.join(ROOT, "data")
GROUPS = [
    ("hcia", [explain_hcia_1, explain_hcia_2, explain_hcia_3, explain_hcia_4, explain_hcia_5]),
    ("rag", [explain_rag]),
    ("chain", [explain_chain]),
    ("agent", [explain_agent]),
]

xp = os.path.join(D, "explain.json")
ex = json.load(open(xp, encoding="utf-8"))
stat = {}
for bank, mods in GROUPS:
    n = 0
    for m in mods:
        for no, (w, s, d) in m.DATA.items():
            ex["%s:%d" % (bank, no)] = {"w": w, "s": s, "d": d}
            n += 1
    stat[bank] = n
    print(bank, n)

mb = ex.setdefault("meta", {}).setdefault("banks", {})
for k in ("cloudprov", "cloudpub", "basesw", "netbank", "hcia", "cloudexam", "cloudfinal", "swtask3"):
    mb[k] = len([x for x in ex if x.startswith(k + ":")])
ex["meta"]["total"] = len([x for x in ex if ":" in x])
json.dump(ex, open(xp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("总解析", ex["meta"]["total"])
print("覆盖", {k: mb[k] for k in ("hcia", "rag", "chain", "agent", "netbank")})