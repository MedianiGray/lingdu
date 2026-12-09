#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把云库「练习WPS」整棵树并进资料库索引，并生成 WPS 二级上机 16 套的目录。

输入：data/_inbox/pw-tree.json（浏览器里遍历 545141162822 得到的节点表）
输出：data/wps/library.json（并入，按 id 去重后重算统计）、data/wps2/catalog.json

收录口径的修正：旧脚本 build_wps_index.py 里 BLOCK_SEGS 把「练习WPS」整块排除了，
WPS 二级的资料全在里面，于是"资料层没有 WPS 二级"——不是没有，是被筛掉了。
这个脚本只补这一棵子树，别的不动。
"""
import json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INBOX = os.path.join(ROOT, "data", "_inbox", "pw-tree.json")
LIB = os.path.join(ROOT, "data", "wps", "library.json")
CAT = os.path.join(ROOT, "data", "wps2", "catalog.json")

EXT_KIND = {
    "docx": "文档", "doc": "文档", "rtf": "文档", "odt": "文档",
    "xlsx": "表格", "xls": "表格", "csv": "表格",
    "pptx": "演示", "ppt": "演示", "ppsx": "演示",
    "pdf": "PDF",
    "zip": "压缩包", "rar": "压缩包", "7z": "压缩包",
    "txt": "文本", "md": "文本", "sql": "文本", "py": "文本", "js": "文本",
    "html": "文本", "htm": "文本", "log": "文本", "bat": "文本", "json": "文本",
}
ICON = {"文档": "DOC", "表格": "XLS", "演示": "PPT", "PDF": "PDF", "压缩包": "ZIP", "文本": "TXT"}

# 16 套：套号 -> (参考答案夹, 原始素材夹, 作答夹)
SETS = [
    (1, "555898841296", "555901523996", "555898841382"),
    (2, "555903683904", "555901215874", "555890721333"),
    (3, "555890720711", "555900429918", "555890721001"),
    (4, "555901962307", "555901410262", "555900946248"),
    (5, "555901743756", "555903680859", "555903681098"),
    (6, "555903680041", "555900945593", "555890719769"),
    (7, "555903860405", "555901409407", "555900034331"),
    (8, "555900033260", "555902960634", "555898837146"),
    (9, "555900426519", "555901741445", "555900944118"),
    (10, "555900630645", "555901217986", "555899363016"),
    (11, "555901413912", "555900948499", "555900630078"),
    (12, "555900948038", "555900628907", "555900629182"),
    (13, "555899361066", "555901216838", "555900628694"),
    (14, "555899128147", "555900036466", "555899128272"),
    (15, "555898839229", "555901412330", "555900627422"),
    (16, "555900430648", "555903685082", "555903685451"),
]
# 每套参考答案里的主文档（文字/表格/演示/附加），名字与 id 按云库实际
ANS_FILES = {
    1: [("WPS文字.docx", "555901416090"), ("WPS表格.xlsx", "555898841302"), ("WPS演示.pptx", "555899729065")],
    2: [("WPS文字.docx", "555903683913"), ("WPS表格.xlsx", "555900626279"), ("WPP演示.pptx", "555899359636"), ("WPS文字.pdf", "555900626295")],
    3: [("WPS文字.docx", "555890720713"), ("WPS表格.xlsx", "555898838404"), ("WPS演示.pptx", "555902963088"), ("WPS文字.pdf", "555899127100")],
    4: [("WPS文字.docx", "555903862566"), ("WPS表格.xlsx", "555900035198"), ("WPP演示.pptx", "555901962313"), ("毕业论文.pdf", "555898838083")],
    5: [("WPS文字.docx", "555901743759"), ("WPS表格.xlsx", "555899358051"), ("WPS演示素材.pptx", "555899126436"), ("WPS文字.pdf", "555900034900")],
    6: [("WPS文字.docx", "555899357804"), ("WPS表格.xlsx", "555900034529"), ("WPS演示.pptx", "555903680045")],
    7: [("WPS文字.docx", "555900945385"), ("WPS表格.xlsx", "555901409356"), ("WPS演示.pptx", "555903860412"), ("保密.pdf", "555900624085")],
    8: [("WPS文字.docx", "555900033263"), ("WPS表格.xlsx", "555899357090"), ("WPS演示.pptx", "555902961003"), ("WPS文字.pdf", "555900944432")],
    9: [("WPS文字.docx", "555900426521"), ("WPS表格.xlsx", "555902202585"), ("WPS演示.pptx", "555899356336"), ("缩略版幻灯片.pdf", "555900032472")],
    10: [("WPS文字.docx", "555900630652"), ("WPS表格.xlsx", "555901415722"), ("WPS演示.pptx", "555901416017"), ("WPS文字.pdf", "555901217795")],
    11: [("WPS文字.docx", "555900037204"), ("WPS表格.xlsx", "555901413916"), ("WPS演示.pptx", "555903688737"), ("WPS文字.pdf", "555900629416")],
    12: [("WPS文字.docx", "555898840137"), ("WPS表格.xlsx", "555902964308"), ("北京主要旅游景点介绍.pptx", "555900629079"), ("北京主要景点介绍-文字.docx", "555898840410")],
    13: [("种子植物科普.docx", "555900036638"), ("2022上半年文具领取情况.xlsx", "555899361225"), ("小学生防溺水宣传.pptx", "555898840003"), ("种子植物科普.pdf", "555899361068")],
    14: [("书稿编辑.docx", "555901216596"), ("年终考核.xlsx", "555900947633"), ("颐和园介绍.pptx", "555901412799"), ("书稿编辑.pdf", "555901412678")],
    15: [("医疗信息化行业分析报告.docx", "555899360644"), ("入职人员信息登记表.xlsx", "555898839230"), ("苏轼简介.pptx", "555901745625"), ("医疗信息化行业分析报告.pdf", "555899360551")],
    16: [("极光.docx", "555900036003"), ("订单数据计算和分析.xlsx", "555901412003"), ("介绍北京.pptx", "555900430653"), ("简短放映.ppsx", "555901412335")],
}
# 顶层单篇资料
EXTRA = [
    ("计算机二级 WPS 全程通关系统复习资料.docx", "500374685937"),
    ("wps专项训练.docx", "545141162979"),
    ("WPS专项训练图文.docx", "545148750371"),
    ("WPS权限相关教学.docx", "563402168857"),
    ("WPS表格·考前应急版.docx", "565183332389"),
    ("WPS表格真题对标练习·完整作答步骤与讲解.docx", "565182723568"),
    ("WPS表格·真题对标升级练习.xlsx", "564711239928"),
    ("WPS表格全考点模拟练习.xlsx", "564462075483"),
]
CLOUD = "https://www.kdocs.cn/space/688243159/2639184363/"


def kind_of(name, is_dir):
    if is_dir:
        return "目录"
    ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    return EXT_KIND.get(ext, "其他")


def main():
    nodes = json.load(open(INBOX, encoding="utf-8"))
    lib = json.load(open(LIB, encoding="utf-8"))
    have = {it["id"]: it for it in lib["items"]}

    added_dirs = added_files = 0
    for nd in nodes:
        is_dir = nd["t"] in ("folder", "sharefolder")
        path = nd["p"]
        depth = path.count("/") + 1
        topic = "WPS二级·上机16套" if path.startswith("练习WPS/WPScopy") else "WPS二级·系统资料"
        item = {
            "id": nd["id"], "n": nd["n"], "p": path, "t": "dir" if is_dir else "file",
            "e": kind_of(nd["n"], is_dir), "d": depth, "u": CLOUD + nd["id"], "topic": topic,
        }
        if not is_dir and nd.get("sz"):
            item["sz"] = nd["sz"]
        if nd["id"] in have:
            # 已有的保留原有主题标注，只补上大小/深度这类新字段
            old = have[nd["id"]]
            for k, v in item.items():
                old.setdefault(k, v)
            continue
        lib["items"].append(item)
        have[nd["id"]] = item
        if is_dir:
            added_dirs += 1
        else:
            added_files += 1

    st = lib["stats"]
    items = lib["items"]
    st["dirs"] = sum(1 for i in items if i["t"] == "dir")
    st["files"] = sum(1 for i in items if i["t"] != "dir")
    st["total"] = len(items)
    byext, bysub, topics = {}, {}, {}
    for i in items:
        byext[i.get("e") or "其他"] = byext.get(i.get("e") or "其他", 0) + 1
        top = (i.get("p") or "").split("/")[1] if "/" in (i.get("p") or "") else "根层"
        bysub[top] = bysub.get(top, 0) + 1
        tp = i.get("topic") or "其他资料"
        topics[tp] = topics.get(tp, 0) + 1
    st["byExt"] = byext
    st["bySub"] = bysub
    st["topics"] = topics
    st["depth"] = max(i.get("d") or 0 for i in items)
    lib["updated"] = "2026-12-10"
    lib["note"] = ("云库目录与文件的逐层索引：先把云库搬进站内（正文可读可搜），"
                   "云库本身仍是原件所在。练习WPS 这一支专门补了 WPS 二级。")
    lib["items"].sort(key=lambda r: (r.get("p") or "", r["t"] != "dir", -int(r.get("d") or 0)))
    json.dump(lib, open(LIB, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("并入 %d 目录 / %d 文件；库内合计 %d 目录 / %d 文件 / %d 条"
          % (added_dirs, added_files, st["dirs"], st["files"], st["total"]))
    print("主题:", json.dumps(topics, ensure_ascii=False))

    os.makedirs(os.path.dirname(CAT), exist_ok=True)
    sets = []
    for no, ans, raw, wrk in SETS:
        sets.append({
            "no": no,
            "name": "第 %02d 套" % no,
            "ans": ans, "raw": raw, "work": wrk,
            "files": [{"n": n, "id": i} for n, i in ANS_FILES.get(no, [])],
        })
    cat = {
        "schema": "ld.wps2/1",
        "note": ("云库 专业学习资料/练习WPS 里的计算机二级 WPS 上机练习：16 套真题（每套含参考答案、"
                 "原始素材、作答文件）＋ 系统复习资料与表格专项。参考答案的文字与表格已抽成站内正文，"
                 "演示与素材里的图片、音频属于二进制原件，仍在云库，不搬。"),
        "root": CLOUD + "545141162822",
        "sets": sets,
        "extra": [{"n": n, "id": i} for n, i in EXTRA],
        "stats": {"sets": len(sets),
                  "files": sum(len(s["files"]) for s in sets),
                  "docs": len(EXTRA)},
    }
    json.dump(cat, open(CAT, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("catalog:", len(sets), "套 /", cat["stats"]["files"], "份参考答案 /", len(EXTRA), "份单篇")


if __name__ == "__main__":
    main()