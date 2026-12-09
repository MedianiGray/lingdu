# -*- coding: utf-8 -*-
"""盘点云库正文层里与考试/赛项相关的资料，标清每份的整理状态。"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IDX = os.path.join(ROOT, "data", "wps", "text-index.json")
OUT = os.path.join(ROOT, "data", "wps", "exam-audit.json")

KW = ["期末", "考试", "试卷", "真题", "复习", "大纲", "知识点", "题库", "考题", "模拟卷", "考核", "样题", "赛项", "备赛"]

# 已做结构化整理的：id -> 去向
DONE = {
    "575433683636": "已拆成 93 个知识点，站内「大纲」区块（#syllabus）",
    "545637098924": "扫描件逐页读过，16 章课程表→期末「华为路由与交换」8 章 49 考点",
    "545644125695": "扫描件逐页读过，25 章课程表存为 data/syllabus-hcip.json（进阶参考）",
    "575282019216": "可站内读全文、可全文检索（558k 字总表，尚未拆成题目）",
    "575432155550": "可站内读全文、可全文检索（182k 字，尚未拆成题目）",
}

idx = json.load(open(IDX, encoding="utf-8"))["items"]
rows = []
for r in idx:
    if not r["ok"]:
        continue
    t = json.load(open(os.path.join(ROOT, "data", "wps", "text", r["id"] + ".json"), encoding="utf-8")).get("text", "")
    hit = {k: t.count(k) for k in KW}
    tot = sum(hit.values())
    if not tot:
        continue
    rows.append({
        "id": r["id"],
        "n": r["n"],
        "p": r.get("p", ""),
        "chars": r["chars"],
        "hits": tot,
        "status": DONE.get(r["id"]) or "已抽成纯文本，可站内读全文/全文检索；未结构化",
    })

rows.sort(key=lambda x: -x["hits"])
json.dump({"meta": {"note": "考试/赛项相关资料的整理台账：结构化 ≠ 可搜索，分开写",
                    "count": len(rows)}, "items": rows},
          open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("audit:", len(rows), "份")
for x in rows[:8]:
    print(" ", x["n"][:40], x["chars"], x["hits"], "|", x["status"][:24])