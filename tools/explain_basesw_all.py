# -*- coding: utf-8 -*-
"""把三批解析写进 explain.json，并镜像到上传套（同题）"""
import json, os, re, difflib, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from explain_basesw_b1 import B1
from explain_basesw_b2 import B2
from explain_basesw_b3 import B3

D = os.path.join(ROOT, "data")
ALL = {}
ALL.update(B1)
ALL.update(B2)
ALL.update(B3)
print("本批解析条数:", len(ALL), "（键范围", min(ALL), "-", max(ALL), "）")


def norm(s):
    return re.sub(r'[\s，,。.？?：:；;（）()、“”\'’\-—_/]', '', s or "")


bs = json.load(open(os.path.join(D, "base-sw.json"), encoding="utf-8"))
sw = json.load(open(os.path.join(D, "sets", "swtask3.json"), encoding="utf-8"))
ex = json.load(open(os.path.join(D, "explain.json"), encoding="utf-8"))

bq = {int(q["seq"]): q for q in bs["questions"]}
pool = [(q, norm(q["q"])) for q in sw["questions"]]

n_bs = n_sw = 0
for seq, (why, text) in ALL.items():
    if seq not in bq:
        print("!! 无此题", seq)
        continue
    ex["basesw:%d" % seq] = {"w": text, "s": "openEuler / PostgreSQL 基础软件考点", "d": "第三例逐题解析"}
    n_bs += 1
    # 镜像到上传套同题
    n = norm(bq[seq]["q"])
    best, br = None, 0
    for s, ns in pool:
        r = difflib.SequenceMatcher(None, n, ns).ratio()
        if r > br:
            br, best = r, s
    if best is not None and br >= 0.86:
        ex["swtask3:%d" % best["no"]] = {"w": text, "s": "openEuler / PostgreSQL 基础软件考点（与第三例同题）",
                                        "d": "第三例逐题解析"}
        n_sw += 1

mb = ex.setdefault("meta", {}).setdefault("banks", {})
mb["basesw"] = len([k for k in ex if k.startswith("basesw:")])
mb["swtask3"] = len([k for k in ex if k.startswith("swtask3:")])
ex["meta"]["total"] = len([k for k in ex if ":" in k])
json.dump(ex, open(os.path.join(D, "explain.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

for key, total in (("basesw", len(bs["questions"])), ("swtask3", len(sw["questions"]))):
    have = len([k for k in ex if k.startswith(key + ":")])
    print("  %s 覆盖 %d / %d (%.1f%%)" % (key, have, total, have / total * 100))
print("写入 basesw", n_bs, "条，镜像 swtask3", n_sw, "条")