#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""从 data/wps/library.json 挑出「有正文可抽」的文件，生成下载清单 data/wps/todo.json。

只挑文本型：docx/doc/pdf/xlsx/pptx/ppt/txt/md/csv/json/html/py/js/sql/rtf 等。
安装包、ISO、镜像、压缩包、图片、视频一律不下载——它们没有可读正文，只留索引。
"""
import json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(ROOT, "data", "wps", "library.json")
OUT = os.path.join(ROOT, "data", "wps", "todo.json")

TEXT_EXT = {
    "docx", "doc", "pdf", "xlsx", "xls", "pptx", "ppt", "txt", "md", "csv",
    "json", "html", "htm", "py", "js", "sql", "rtf", "xml", "yml", "yaml",
    "ini", "conf", "log", "bat", "sh", "c", "cpp", "java", "log",
}
SKIP_NAME = re.compile(r"\.(exe|msi|iso|esd|rar|zip|7z|gz|tgz|vmdk|vmem|nvram|"
                       r"jpg|jpeg|png|gif|webp|mp4|mkv|avi|torrent|part|scoreboard|"
                       r"dll|bin|img|vdi|ova|ovf)$", re.I)


def ext_of(name):
    m = re.search(r"\.([A-Za-z0-9]{1,6})$", name or "")
    return m.group(1).lower() if m else ""


def main():
    d = json.load(open(LIB, encoding="utf-8"))
    todo, skipped = [], 0
    for it in d["items"]:
        if it["t"] != "file":
            continue
        e = ext_of(it["n"])
        if e not in TEXT_EXT or SKIP_NAME.search(it["n"]):
            skipped += 1
            continue
        todo.append({"id": it["id"], "n": it["n"], "p": it["p"], "e": e, "topic": it.get("topic", "")})
    todo.sort(key=lambda x: (x["p"], x["n"]))
    json.dump({"total": len(todo), "items": todo}, open(OUT, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("待下载文本文件:", len(todo), "跳过非文本:", skipped)
    from collections import Counter
    print(Counter(x["e"] for x in todo).most_common())


if __name__ == "__main__":
    main()