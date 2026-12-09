# -*- coding: utf-8 -*-
"""把云库《AI安全比赛大纲》拆成结构化知识点：5 个大类 / 15 个子类 / 85 条。"""
import json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "data", "wps", "text", "575452988426.json")
OUT = os.path.join(ROOT, "data", "syllabus-aisec.json")

GROUPS = [
    ("大模型安全", "40%", ["大模型基础原理", "大模型攻击技术", "大模型防御技术", "大模型隐私攻击"]),
    ("AI智能体与应用安全", "20%", ["智能体基础架构", "智能体攻击与防御", "插件与供应链安全"]),
    ("多模态AI安全", "15%", ["多模态生成基础", "深度伪造攻防", "对抗样本攻防"]),
    ("传统安全与隐私计算", "15%", ["网络安全基础", "隐私计算技术", "Web安全基础"]),
    ("政策法规与攻防合规", "10%", ["AI安全相关法规", "红蓝对抗合规要求"]),
]

t = json.load(open(SRC, encoding="utf-8"))["text"]
parts = t.split("序号 | 能力模型")
blocks = []
for p in parts[1:]:
    rows = []
    for line in p.split("\n")[1:]:
        s = line.strip()
        if not s:
            continue
        if s.startswith("序号") or s.startswith("目录") or re.match(r"^\d+\.\s", s):
            break
        cols = [c.strip() for c in s.split("|")]
        if len(cols) >= 3 and cols[0].isdigit():
            rows.append({"n": cols[1], "d": cols[2]})
    if rows:
        blocks.append(rows)

subs = [(g[0], g[1], s) for g in GROUPS for s in g[2]]
assert len(blocks) == len(subs), (len(blocks), len(subs))

mods = []
for gi, (gname, w, _) in enumerate(GROUPS):
    cats, cnt = [], 0
    for bi, (_, _, sname) in enumerate(subs):
        pass
    i = sum(len(g[2]) for g in GROUPS[:gi])
    for sname in GROUPS[gi][2]:
        rows = blocks[i]; i += 1
        cats.append({"name": sname, "items": rows})
        cnt += len(rows)
    mods.append({"key": "aisec-%d" % gi, "name": gname, "weight": w, "count": cnt, "cats": cats})

total = sum(m["count"] for m in mods)
json.dump({"meta": {
    "name": "2026 广西人工智能安全攻防大赛 · 备赛大纲",
    "source": "云库 / Explosive-level project / AI安全比赛大纲 (2).docx（id 575452988426，同文另存 (3).docx id 575572729418）",
    "read": "2026-12-10 按 docx 表格逐条拆出，能力模型与能力细则原文照录",
    "total": total}, "modules": mods},
    open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("aisec:", total, "条", [(m["name"], m["count"]) for m in mods])