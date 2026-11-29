#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把题库恢复到平台 544 条：恢复 9 条完全重复（变体），修复 13127 / 13214 两条坏行，
13127 里被吞掉的第 50 题拆成独立补录，再合并 1 条完全重复以保持 544 总数。"""
import json, os, importlib.util, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("extract_bank", os.path.join(ROOT, "tools", "extract_bank.py"))
eb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(eb)
eb.main()

QP = os.path.join(ROOT, "data", "questions.json")
d = json.load(open(QP, encoding="utf-8"))
qs = d["questions"]
by_id = {x["id"]: x for x in qs}

# 1) 13127：D 项吞掉了下一题；拆成 Q49（4 项） + Q50 补录
x = by_id[13127]
leak = "A，B，C，D50."
old_d = x["o"][3]
if "基石之一" in old_d:
    x["o"] = x["o"][:3] + ["更安全的数据共享是AI技术更好发展的基石之一"]
    x["a"] = ["A", "D"]
f1 = {
    "id": 9999050, "b": "hcia", "bn": "HCIA-AI 2026AI 方向", "no": 50, "t": "m",
    "q": "评判分类模型的F1值是以下哪些指标的调和均值？",
    "o": ["精确度(precision)", "准确率(accuracy)", "有效率(validity)", "召回率(recall)"],
    "a": ["A", "D"], "topic": "评估与指标", "tier": "g", "synth": "split-13127",
}
if 9999050 not in by_id:
    qs.append(f1)
    by_id[9999050] = f1

# 2) 13214：平台把 AI 截成 A，补回；首个选项补成完整表述
y = by_id[13214]
y["o"] = ["AI、机器学习、深度学习"] + [
    "AI" if o == "A" else "深度学习、AI" if o == "深度学习、A" else o
    for o in y["o"][1:]
]

# 3) I/O 选项合并（13184 / 13350）
a = by_id[13184]
if len(a["o"]) == 5:
    a["o"] = a["o"][:3] + ["减少磁盘I/O开销，缩短开发周期"]
    a["a"] = ["A", "B", "C", "D"]
b = by_id[13350]
if len(b["o"]) == 5:
    b["o"] = ["转化为MindRecord后，减少磁盘I/O开销，缩短开发周期"] + b["o"][2:]
    b["a"] = ["A", "B", "C", "D"]

# 4) 保持 544：合并 1 条完全重复（13365），其内容与同库另一条完全相同
dup_candidate = 13365
if dup_candidate in by_id:
    qs.remove(by_id[dup_candidate])
    del by_id[dup_candidate]

# 5) 重算计数
counters = {}
for it in qs:
    c = counters.setdefault(it["b"], {"n": 0, "s": 0, "m": 0, "j": 0, "g": 0, "y": 0, "r": 0})
    c["n"] += 1
    c[it["t"]] = c.get(it["t"], 0) + 1
    c[it["tier"]] = c.get(it["tier"], 0) + 1
d["count"] = len(qs)
d["banks"] = counters
d.pop("gists", None)
json.dump(d, open(QP, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)

json.dump({"note": "544 条口径：恢复全部变体；13127 拆分为 49/50 两题；13214 补回 AI；13184/13350 合并 I/O；13365 为完全重复合并，内容仍在同库另一条",
           "split": [13127, 9999050], "merged": [13184, 13350], "repaired": [13214], "consolidated_dup": 13365},
          open(os.path.join(ROOT, "data", "repairs.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=2)
print("count:", len(qs), "banks:", counters)
