# -*- coding: utf-8 -*-
"""WPS 那份「网盘学习资料.DOCX」里的分享包，整理成站内可读的清单（2026-12-21）

链路：
  源文档 data/wps/text/545644667604.json
    → 浏览器逐个打开分享页、填提取码、进目录，把当时看到的文件清单存成纯文本
      data/resources/xpan-raw/*.txt（这一步是浏览器里做的，脚本只读结果）
    → 本脚本把文本解析成 data/resources/xpan.json

为什么这么绕：百度/夸克分享页的文件列表是登录态 + 风控后的动态渲染，脚本直连接口
拿不到（实测 verify 通过但 file_list 为空），浏览器里能看到什么就存什么，settled。
"""
import json
import os
import re

ROOT = r"I:\UserData\35342\Doubao\chats\2026-11-27\new-chat-3\tiku-hub"
RAW = os.path.join(ROOT, "data", "resources", "xpan-raw")
OUT = os.path.join(ROOT, "data", "resources", "xpan.json")

TIME = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$")

PACKS = [
    {"id": "01", "raw": "01-pentest.txt", "name": "渗透测试工具包", "platform": "baidu",
     "url": "https://pan.baidu.com/s/15ZWmLqLEeJmfXthk0CaRpA?pwd=id4w", "pwd": "id4w",
     "share_by": "青晶**ox", "note": ""},
    {"id": "02", "raw": "02-190ji-in.txt", "name": "网安零基础190集全套课程", "platform": "baidu",
     "url": "https://pan.baidu.com/s/1VhDm4DF3oE_PuZ2zgtCdvA?pwd=zkt9", "pwd": "zkt9",
     "share_by": "青晶**ox", "note": "6 个主题分册：安全意识、安全运营、ATT&CK、等保 1.0 / 2.0"},
    {"id": "03", "raw": "03-hfish-in.txt", "name": "HFish 蜜罐 · 反制溯源 · 欺骗防御", "platform": "baidu",
     "url": "https://pan.baidu.com/s/1XziAOw49TIAvRRAyxPDo0A?pwd=9wje", "pwd": "9wje",
     "share_by": "青晶**ox", "note": "含 5.6M 讲义 PDF 与课程资料目录"},
    {"id": "04", "raw": "04-datacom-in.txt", "name": "【新盟教育-博雅】华为 Datacom 学习大礼包", "platform": "baidu",
     "url": "https://pan.baidu.com/s/1kK2IGiOFBTVg2Ca_nwring?pwd=zueq", "pwd": "zueq",
     "share_by": "飓风3yy中", "note": "实验环境 / 录屏 / 模拟器 / 文档书籍 / 案例 / 常用软件，六个子包"},
    {"id": "05", "raw": "05-quark.txt", "name": "夸克分享「来自：分享」", "platform": "quark",
     "url": "https://pan.quark.cn/s/adb3ecfdbd6d", "pwd": "JSi3", "share_by": "夜浆*",
     "note": "私人杂盘：60 个目录，含个人文件、软件与影视资源，一条都没有搬进站内。"
             "只在本页留一条索引，不作为学习资料对外发布。", "skip": True},
    {"id": "06", "raw": "", "name": "共享文件夹_网工材料（金山文档）", "platform": "kdocs",
     "url": "https://www.kdocs.cn/join/gdu1bgo", "pwd": "", "share_by": "",
     "note": "文档协作邀请链接，加入后需要登录金山账号才能看到文件；站内只登记入口。", "need_login": True},
]


def parse_listing(text):
    """从分享页文本里抠文件名 / 大小 / 时间三元组；'N个文件' 视为目录"""
    lines = [l.strip() for l in text.splitlines()]
    try:
        start = lines.index("文件名")
    except ValueError:
        return []
    out = []
    i = start
    while i < len(lines):
        if TIME.match(lines[i]) and i >= 2:
            name, size = lines[i - 2], lines[i - 1]
            if name and size and name not in ("文件名", "已选1个文件/文件夹") and not name.startswith("已选"):
                d = bool(re.match(r"^\d+\s*个文件", size))
                out.append({"n": name, "s": size, "t": lines[i], "dir": d})
            i += 1
        else:
            i += 1
    # 去掉和包名重复的表头行
    return out


def main():
    packs = []
    total = 0
    for p in PACKS:
        item = dict(p)
        files = []
        if p.get("raw"):
            path = os.path.join(RAW, p["raw"])
            if os.path.exists(path):
                files = parse_listing(open(path, encoding="utf-8").read())
        item["files"] = files
        item["count"] = len(files)
        total += len(files)
        if p.get("raw"):
            item["raw"] = "data/resources/xpan-raw/" + p["raw"]
        packs.append(item)
        print("  %s %-28s %2d 项%s" % (p["id"], p["name"][:26], len(files), "（不入站）" if p.get("skip") else ""))

    out = {
        "schema": "ld.xpan/1",
        "source": "WPS 云库 · 共享学习空间/专业学习资料/网盘学习资料.DOCX",
        "source_id": "545644667604",
        "fetched": "2026-12-21 21:40",
        "note": "分享链接与提取码照原文抄；清单是浏览器里打开分享页看到的文件列表，原样存了一份在 "
                "data/resources/xpan-raw。包里的东西没有下载、没有转存——那是各家账号里的内容，"
                "站内只做索引与清单，谁要用谁按提取码自己取。",
        "stats": {"packs": len(packs), "items": total,
                  "baidu": sum(1 for p in packs if p["platform"] == "baidu"),
                  "listed": sum(1 for p in packs if p["count"] > 0)},
        "packs": packs,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("xpan: %d 包 · 清单 %d 项 · %d 字节" % (len(packs), total, os.path.getsize(OUT)))


if __name__ == "__main__":
    main()
