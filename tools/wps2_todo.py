#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把 WPS 二级那批文件的文件名/路径/主题补进 data/wps/todo.json，抽字时才知道叫什么。"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODO = os.path.join(ROOT, "data", "wps", "todo.json")
CAT = os.path.join(ROOT, "data", "wps2", "catalog.json")
FILES = os.path.join(ROOT, "data", "wps", "files")


def main():
    todo = json.load(open(TODO, encoding="utf-8"))
    items = {it["id"]: it for it in todo["items"]}
    cat = json.load(open(CAT, encoding="utf-8"))
    added = 0
    for s in cat["sets"]:
        for f in s["files"]:
            ext = f["n"].rsplit(".", 1)[-1].lower()
            if ext not in ("docx", "xlsx", "pdf", "pptx"):
                continue
            fid = f["id"]
            items[fid] = {
                "id": fid, "n": "第%02d套·%s" % (s["no"], f["n"]),
                "p": "练习WPS/WPScopy/wps00000000%02d/参考答案" % s["no"],
                "e": ext, "topic": "WPS二级",
            }
            added += 1
    for f in cat["extra"]:
        ext = f["n"].rsplit(".", 1)[-1].lower()
        fid = f["id"]
        items[fid] = {"id": fid, "n": f["n"], "p": "练习WPS/其他资料", "e": ext, "topic": "WPS二级"}
        added += 1
    todo["items"] = list(items.values())
    json.dump(todo, open(TODO, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    on_disk = sum(1 for it in items.values() if os.path.exists(os.path.join(FILES, it["id"] + "." + it["e"])))
    print("todo 条目 %d（本次登记 %d），本地已有原件 %d 份" % (len(items), added, on_disk))


if __name__ == "__main__":
    main()