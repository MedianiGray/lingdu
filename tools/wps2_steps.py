#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""从《计算机二级 WPS 全程通关系统复习资料》里抽出“操作步骤：点击 X→Y→Z”这类条目，
整理成可判分的「菜单定位」练习。

判分口径写死在这里，不猜：
- 题干：该小节的操作要求（取原文「操作步骤」所在条目的上一行小标题）
- 正确答案：原文路径的第一段（点开哪个选项卡）
- 干扰项：其余选项卡，固定六个，按原文出现的先后取
- 原文路径整条留在 items[].path，答完展示，可点“看原文”回到那一单元

只收原文里真有「点击」路径的条目；抽不出来就如实少收，不补造。
"""
import json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "data", "wps", "text", "500374685937.json")
UNITS = os.path.join(ROOT, "data", "wps2", "units.json")
OUT = os.path.join(ROOT, "data", "wps2", "steps.json")

TABS = ["文件", "开始", "插入", "页面布局", "引用", "邮件", "审阅", "视图", "会员专享", "图片工具", "表格工具"]
PATH_RE = re.compile(r"点击\s*[“\"]([^”\"]+)[”\"]((?:\s*→\s*[“\"][^”\"]+[”\"]){0,6})")


def clean(s):
    return re.sub(r"\s+", " ", s or "").strip()


def main():
    text = json.load(open(SRC, encoding="utf-8"))["text"]
    units = json.load(open(UNITS, encoding="utf-8"))
    lines = [ln.strip() for ln in text.split("\n")]

    # 单元边界：按 units.json 里每个单元标题在正文中的位置切
    bounds = []
    for u in units["units"]:
        p = text.find(u["title"])
        if p >= 0:
            bounds.append((p, u["no"], u["title"]))
    bounds.sort()

    def unit_of(pos):
        cur = (0, "第 0 单元", "")
        for b in bounds:
            if b[0] <= pos:
                cur = b
            else:
                break
        return cur[1], cur[2]

    items, seen = [], set()
    VAGUE = {"操作步骤", "方法", "步骤", "高级设置", "设置", "插入", "格式"}
    offset = 0
    for ln in lines:
        pos = text.find(ln, offset)
        if pos < 0:
            pos = offset
        offset = max(offset, pos + len(ln))
        if "点击" not in ln:
            continue
        m = PATH_RE.search(ln)
        if not m:
            continue
        tab = m.group(1).strip()
        if tab not in TABS:
            continue
        rest = [x.strip(" “”\"") for x in m.group(2).split("→") if x.strip(" “”\"")]
        path = [tab] + rest
        # 题干：这一行里“点击”之前的部分，先去掉“操作步骤：”这类虚头
        head = clean(ln[: m.start()]).strip("：:，,、 ")
        head = re.sub(r"^操作步骤\s*[:：]?\s*", "", head).strip()
        if len(head) < 4 or head in ("操作步骤", "方法", "步骤"):
            idx = lines.index(ln) if ln in lines else -1
            head = ""
            for j in range(max(0, idx - 8), idx):
                cand = clean(lines[j]).strip("：:，,、 ")
                if (3 <= len(cand) <= 42 and "点击" not in cand
                        and not cand.startswith("操作步骤") and not cand.endswith("。")):
                    head = cand
        if len(head) < 4 or head in VAGUE:
            continue
        key = head  # 同一句要求只留一条，避免“高级设置”这种一题两答案
        if key in seen:
            continue
        seen.add(key)
        no, title = unit_of(pos)
        items.append({"req": head[:90], "tab": tab, "path": path, "unit": no, "unitName": title})

    # 选项池：所有路径；干扰项按题干哈希稳定抽取，每次构建顺序一致
    all_paths = [" → ".join(i["path"]) for i in items]
    import hashlib
    for it in items:
        right = " → ".join(it["path"])
        pool = [p for p in sorted(set(all_paths)) if p != right]
        pool.sort(key=lambda p: hashlib.md5((it["req"] + p).encode("utf-8")).hexdigest())
        opts = [right] + pool[:3]
        opts.sort(key=lambda p: hashlib.md5(("opt" + it["req"] + p).encode("utf-8")).hexdigest())
        it["opts"] = opts
        it["ans"] = opts.index(right)

    out = {
        "schema": "ld.wps2.steps/1",
        "doc": "500374685937",
        "note": ("题面与路径全部取自复习资料原文的「点击 … → …」句子，未改写；正确答案是原文路径的第一段。"
                 "这套只练“哪个选项卡、哪条路径”，不代替真机操作。"),
        "tabs": [t for t in TABS if any(i["tab"] == t for i in items)],
        "items": items,
        "stats": {"n": len(items), "units": len({i["unit"] for i in items})},
    }
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("条目 %d 条 / 涉及 %d 个单元 / 选项池 %d" % (len(items), out["stats"]["units"], len(out["tabs"])))
    from collections import Counter
    print(Counter(i["tab"] for i in items))
    for it in items[:6]:
        print("  [%s] %s → %s" % (it["unit"], it["req"][:42], " → ".join(it["path"])))


if __name__ == "__main__":
    main()