# -*- coding: utf-8 -*-
"""把期末三科的 links 改成站内可读原文（WPS 正文层），一次性脚本，可重跑。"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, "data", "final.json")
IDX = os.path.join(ROOT, "data", "wps", "text-index.json")

d = json.load(open(P, encoding="utf-8"))
idx = {r["id"]: r for r in json.load(open(IDX, encoding="utf-8"))["items"]}


def doc(tid, label):
    r = idx.get(tid)
    chars = r["chars"] if r else 0
    k = round(chars / 1000.0, 1)
    return {"t": "%s（%sk 字）" % (label, k), "doc": tid}


LINKS = {
    "linux": [
        doc("564715519257", "云库原文 · Linux操作手册"),
        doc("564348475137", "云库原文 · linux命令"),
        doc("570595376349", "云库原文 · 26.10.8 笔记"),
        {"t": "题库 · 基础软件 openEuler/PostgreSQL 145 题", "href": "#bank"},
        {"t": "虚练台 · Linux 命令 8 关", "href": "#lab"},
    ],
    "python": [
        {"t": "（云库现无 Python 讲义正文，待补）", "note": True},
        doc("578343033378", "云库原文 · 编程软件下载地址"),
        {"t": "题库 · Python 相关题", "href": "#bank"},
    ],
    "hcie": [
        doc("575282019216", "云库原文 · 华为ICT备赛知识库（总表）"),
        doc("575432155550", "云库原文 · 华为ICT大赛备赛知识库"),
        doc("575433683636", "云库原文 · 华为ICT大赛考试大纲"),
        doc("559403834873", "云库原文 · 计算机网络协会培训会"),
        {"t": "虚练台 · VRP 命令（新）", "href": "#lab"},
    ],
}

n = 0
for s in d["subjects"]:
    if s["key"] in LINKS:
        s["links"] = LINKS[s["key"]]
        n += 1

d["note"] = d.get("note", "")
json.dump(d, open(P, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("updated subjects:", n)