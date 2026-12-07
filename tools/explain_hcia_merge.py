# -*- coding: utf-8 -*-
"""把 explain_hcia_1..5 的 DATA 合并进 data/explain.json；同时修 hcia #50 重号"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import explain_hcia_1, explain_hcia_2, explain_hcia_3, explain_hcia_4, explain_hcia_5

D = os.path.join(ROOT, "data")
ALL = {}
for m in (explain_hcia_1, explain_hcia_2, explain_hcia_3, explain_hcia_4, explain_hcia_5):
    for k, v in m.DATA.items():
        ALL[k] = v
print("解析条数", len(ALL), "范围", min(ALL), "-", max(ALL))

# 1) 修 #50 重号：id=9999050（F1 调和均值题）改为 no=335
qp = os.path.join(D, "questions.json")
qj = json.load(open(qp, encoding="utf-8"))
fixed = 0
for it in qj["questions"]:
    if it["b"] == "hcia" and str(it.get("id")) == "9999050" and it["no"] == 50:
        it["no"] = 335
        fixed += 1
print("重号修正", fixed, "处")

# 2) 合并解析
xp = os.path.join(D, "explain.json")
ex = json.load(open(xp, encoding="utf-8"))
n = 0
for no, (w, s, d) in ALL.items():
    key = "hcia:%d" % no
    ex[key] = {"w": w, "s": s, "d": d}
    n += 1

mb = ex.setdefault("meta", {}).setdefault("banks", {})
for k in ("cloudprov", "cloudpub", "basesw", "netbank", "hcia", "cloudexam", "cloudfinal", "swtask3"):
    mb[k] = len([x for x in ex if x.startswith(k + ":")])
ex["meta"]["total"] = len([x for x in ex if ":" in x])

json.dump(qj, open(qp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump(ex, open(xp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("写入 hcia", n, "条；hcia 覆盖", mb["hcia"], "/ 334；总解析", ex["meta"]["total"])