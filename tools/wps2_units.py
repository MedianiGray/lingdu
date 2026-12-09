#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把《计算机二级 WPS 全程通关系统复习资料》按「第 N 单元」切开，生成考点目录。

输出 data/wps2/units.json。站点上点一个单元，直接在阅读器里跳到那一段并高亮。
"""
import json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "data", "wps", "text", "500374685937.json")
OUT = os.path.join(ROOT, "data", "wps2", "units.json")
DOC = "500374685937"


def main():
    t = json.load(open(SRC, encoding="utf-8"))["text"]
    marks = [(m.start(), m.group(0).strip()) for m in re.finditer(r"第\s*\d+\s*单元[^\n]{0,40}", t)]
    units = []
    for i, (pos, title) in enumerate(marks):
        end = marks[i + 1][0] if i + 1 < len(marks) else len(t)
        body = t[pos:end]
        heads = [ln.strip() for ln in body.split("\n") if re.match(r"^[一二三四五六七八九十]+、", ln.strip())]
        units.append({
            "no": i + 1,
            "title": title,
            "chars": len(body),
            "heads": heads[:8],
        })
    out = {
        "schema": "ld.wps2.units/1",
        "doc": DOC,
        "name": "计算机二级 WPS 全程通关系统复习资料",
        "total": len(t),
        "units": units,
    }
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("单元", len(units), "个 / 正文", len(t), "字")
    for u in units:
        print("  %2d. %s (%d 字, %d 个知识点)" % (u["no"], u["title"], u["chars"], len(u["heads"])))


if __name__ == "__main__":
    main()