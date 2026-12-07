# -*- coding: utf-8 -*-
"""合并云赛道解析 + 清理转录混入的假选项 + 修正 #146 答案"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from explain_cp_1 import C1
from explain_cp_2 import C2
from explain_cp_3 import C3

D = os.path.join(ROOT, "data")
ALL = {}
for part in (C1, C2, C3):
    ALL.update(part)
print("解析条数", len(ALL), "范围", min(ALL), "-", max(ALL))

cp = json.load(open(os.path.join(D, "cloud-prov.json"), encoding="utf-8"))
ex = json.load(open(os.path.join(D, "explain.json"), encoding="utf-8"))

JUNK = ("填空题", "多选题", "判断题", "单选题")
fixed_opt = 0
for q in cp["questions"]:
    if q.get("o") and q["o"] and q["o"][-1].strip() in JUNK:
        q["o"] = q["o"][:-1]
        fixed_opt += 1
    if q["seq"] == 146 and q["a"] == ["B"]:
        q["a"] = ["A"]
        q["answerNote"] = "安装模式与 FusionCompute 相互独立（与第 184、277 题口径一致），原记 B 已修正为 A。"
        print("修正 #146 答案为 A")

n = 0
for seq, (why, text) in ALL.items():
    ex["cloudprov:%d" % seq] = {"w": text, "s": "华为云赛道（FusionCompute / FusionAccess）省复赛练习卷", "d": "云赛道逐题解析"}
    n += 1

mb = ex.setdefault("meta", {}).setdefault("banks", {})
for k in ("cloudprov", "cloudpub", "basesw", "netbank", "hcia", "cloudexam", "cloudfinal", "swtask3"):
    mb[k] = len([x for x in ex if x.startswith(k + ":")])
ex["meta"]["total"] = len([x for x in ex if ":" in x])

json.dump(cp, open(os.path.join(D, "cloud-prov.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump(ex, open(os.path.join(D, "explain.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("写入 cloudprov", n, "条；清理假选项", fixed_opt, "处；cloudprov 覆盖", mb["cloudprov"], "/", len(cp["questions"]))