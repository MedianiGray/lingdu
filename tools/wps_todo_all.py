#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把云库里所有“能出文字”的文件补进 todo.json，作为下载/抽取的清单。

只扩清单，不动已下的文件。todo.json 原条目保留，按 id 去重，
新条目的 n/p/e/topic 取自 library.json（站内索引），e 用真实扩展名。
"""
import json, os, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data", "wps")
lib = json.load(open(os.path.join(D, "library.json"), encoding="utf-8"))
todo_p = os.path.join(D, "todo.json")
todo = json.load(open(todo_p, encoding="utf-8"))

TEXT = {"docx", "doc", "xlsx", "xls", "pptx", "ppt", "potx", "ppsx", "pdf", "txt", "md",
        "html", "htm", "sql", "py", "js", "log", "bat", "rtf", "csv", "json", "xml"}


def ext(n):
    return n.rsplit(".", 1)[-1].lower() if "." in n else ""


known = {it["id"] for it in todo["items"]}
add, by_topic = [], collections.Counter()
for it in lib["items"]:
    if it.get("t") == "dir":
        continue
    e = ext(it["n"])
    if e not in TEXT or it["id"] in known:
        continue
    add.append({"id": it["id"], "n": it["n"], "p": it.get("p", ""), "e": e,
                "topic": it.get("topic", ""), "sz": it.get("sz", 0)})
    by_topic[it.get("topic") or "未标"] += 1

todo["items"].extend(add)
json.dump(todo, open(todo_p, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print("原清单 %d 条，新增 %d 条，现共 %d 条" % (len(known), len(add), len(todo["items"])))
for k, v in by_topic.most_common():
    print("  %-24s %d" % (k, v))
print("新增合计 %.1f MB" % (sum(a["sz"] for a in add) / 1e6))