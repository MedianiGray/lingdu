# -*- coding: utf-8 -*-
"""把云库《华为ICT大赛考试大纲》docx 的 32 张表拆成结构化知识点（能力模型 + 能力细则）。"""
import json, os, docx

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "data", "wps", "files", "575433683636.docx")
OUT = os.path.join(ROOT, "data", "syllabus-ict.json")

# 表的顺序与大纲目录一一对应（已核对：数通 13 表 44 条、DCN 5 表 11 条、安全 7 表 17 条、WLAN 6 表 21 条）
PLAN = [
    ("hcie", "数通", [
        ("数通基础知识", 1), ("交换技术", 2), ("路由技术", 3), ("IPv6技术", 4),
        ("IPv6+技术", 5), ("广域网技术", 6), ("MPLS技术", 7), ("VPN技术", 8),
        ("组播技术", 9), ("网络安全技术", 10), ("网络可靠性与网络优化技术", 11),
        ("网络管理与网络编程自动化技术", 12), ("华为各场景相关方案", 13),
    ]),
    ("dcn", "DCN（数据中心网络）", [
        ("数据中心网络基础知识", 14), ("数据中心网络高阶技术与应用", 15),
        ("华为 CloudFabric 解决方案", 16), ("数据中心网络规划与设计", 17), ("数据中心网络运维", 18),
    ]),
    ("sec", "安全", [
        ("信息安全", 19), ("基础网络安全", 20), ("VPN技术", 21), ("攻击与防御", 22),
        ("云安全", 23), ("安全运维", 24), ("安全场景化解决方案", 25),
    ]),
    ("wlan", "WLAN", [
        ("WLAN基础业务", 26), ("WLAN安全", 27), ("WLAN高级特性", 28),
        ("WLAN网络规划", 29), ("大型WLAN组网实践", 30), ("WLAN网络运维", 31),
    ]),
]

WEIGHT = {"hcie": "40%", "dcn": "20%", "sec": "20%", "wlan": "20%"}

d = docx.Document(SRC)
tabs = d.tables

modules = []
for key, name, cats in PLAN:
    rows_all, cl = [], []
    for cname, ti in cats:
        t = tabs[ti]
        items = []
        for r in t.rows[1:]:
            cells = [c.text.strip() for c in r.cells]
            if len(cells) >= 3 and cells[1]:
                items.append({"n": cells[1], "d": cells[2]})
        cl.append({"name": cname, "items": items})
        rows_all.extend(items)
    modules.append({"key": key, "name": name, "weight": WEIGHT[key], "cats": cl, "count": len(rows_all)})

meta = {
    "name": "第十一届华为ICT大赛 · 网络实践赛考试大纲",
    "source": "云库 / 专业学习资料 / Explosive-level project / 华为ICT大赛考试大纲.docx（id 575433683636）",
    "alt": "同内容另存 华为ICT比赛大纲.xlsx（id 575283200210）",
    "read": "2026-12-10 按 docx 表格逐行拆出，能力模型与能力细则原文照录",
    "total": sum(m["count"] for m in modules),
}
json.dump({"meta": meta, "modules": modules}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("modules:", [(m["key"], m["count"]) for m in modules], "total:", meta["total"])