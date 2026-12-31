#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""首页数字收口：把 docs/index.html 里的例数 / 库数 / 题数改成从 bank.js 现算。

为什么单独一个脚本：
  首页原来把「六例」「3764 题」「14 个库」写死在模板里，题库长到 23 库 7043 题、
  例数涨到 7 之后，同一页上 hero 印「六例 · 6314 题」、统计条印「7043 题 · 14 个库」，
  自己跟自己打架。数字只有一个来源：docs/data/bank.js。模板里留 __NEXAM__ /
  __NBANKS__ / __TOTAL__ 三个占位，本脚本按真实数据填。
  跑 build_site.py 时它会自己调用本模块；改完题库只想同步首页时，直接单跑本脚本。

用法：python3 tools/finish_index.py [--dry]
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")
HOME = os.path.join(DOCS, "index.html")
BANKJS = os.path.join(DOCS, "data", "bank.js")

# 例（A 到 G）与库是两级：一「例」下可挂多个科目库。case 缺失时按库名兜底，
# 兜底表与 build_site.py 里原有口径一致，不另立新说。
FALLBACK_CASE = {"netbank": "D", "basesw": "C"}
CLOUD_PREFIX_CASE = "B"
DEFAULT_CASE = "E"


def _case(k, v):
    c = (v.get("case") or "").upper()[:1]
    if c:
        return c
    if k in FALLBACK_CASE:
        return FALLBACK_CASE[k]
    if k.startswith("cloud"):
        return CLOUD_PREFIX_CASE
    return DEFAULT_CASE


def counts():
    """返回 (例数, 库数, 题数)。读不到 bank.js 时抛异常，由调用方决定怎么兜底。"""
    bj = json.loads(open(BANKJS, encoding="utf-8").read().split("=", 1)[1].rstrip().rstrip(";"))
    banks = bj.get("banks", {})
    if not banks:
        raise ValueError("bank.js 里没有 banks")
    tot = int(bj.get("count") or sum(int(v.get("n") or 0) for v in banks.values()))
    cases = set(_case(k, v) for k, v in banks.items())
    return len(cases), len(banks), tot


def fill(home_path=HOME, dry=False):
    s = open(home_path, encoding="utf-8").read()
    nexam, nbanks, tot = counts()
    s = s.replace("__NEXAM__", str(nexam)).replace("__NBANKS__", str(nbanks))
    s = s.replace("__TOTAL__", str(tot)).replace("__SIX__", str(tot))

    # 已经生成过的首页里是写死的旧数字（不是占位），按句式整段改写成现有数据。
    # 只动「例数 · 题数」「题 · N 个库」「N 例共 M 题」这三种句式，不碰别的文案。
    cn = {1: "一", 2: "两", 3: "三", 4: "四", 5: "五", 6: "六", 7: "七", 8: "八", 9: "九", 10: "十"}
    exam_cn = cn.get(nexam, str(nexam))
    s = re.sub(r"[一二三四五六七八九十两]例 · \d+ 题", "%s例 · %d 题" % (exam_cn, tot), s)
    s = re.sub(r"题 · \d+ 个库", "题 · %d 个库" % nbanks, s)
    s = re.sub(r"[一二三四五六七八九十两]例共 \d+ 题", "%s例共 %d 题" % (exam_cn, tot), s)
    s = re.sub(r"[一二三四五六七八九十两]例 \d+ 题", "%s例 %d 题" % (exam_cn, tot), s)

    if not dry:
        open(home_path, "w", encoding="utf-8", newline="\n").write(s)
    # 收口自检：页面上不许再出现写死的旧数字
    stale = [x for x in ("3764", "6314", "六例", "14 个库", "__NEXAM__", "__NBANKS__") if x in s]
    return {"nexam": nexam, "nbanks": nbanks, "total": tot, "stale": stale}


if __name__ == "__main__":
    dry = "--dry" in sys.argv
    if not os.path.exists(HOME):
        print("没有 docs/index.html，什么都没做")
        sys.exit(2)
    r = fill(dry=dry)
    print("例 %d · 库 %d · 题 %d%s" % (r["nexam"], r["nbanks"], r["total"], "（dry，未写盘）" if dry else ""))
    if r["stale"]:
        print("仍有旧口径残留：", "、".join(r["stale"]))
        sys.exit(3)
