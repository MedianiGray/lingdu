#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""核对 docs/m/ 下的模块页是不是「真自有页」，而不是整页复制首页再改 title。

判据（三条，缺一条就不算过）：
  1. 体积 < 8192 字节（首页 75KB 量级的副本一定过不了这一条）；
  2. 带 data-module="<模块>" 标记，能一眼看出是哪个模块的页；
  3. 与首页正文的 5-gram 重合率 < 10%（正文照抄首页，重合率必然很高）。

跑法：python3 tools/verify_m_pages.py        # 只出结论
      python3 tools/verify_m_pages.py -v     # 逐页列出
退出码：全部达标 0，否则 1（可挂进构建或 Actions 当闸门）。
"""

import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MDIR = os.path.join(ROOT, "docs", "m")
HOME = os.path.join(ROOT, "docs", "index.html")

MAX_BYTES = 8192
MAX_OVERLAP = 0.10
N = 5


def text_of(p):
    """取可见正文：去 script/style/标签，压空白。"""
    s = open(p, encoding="utf-8", errors="ignore").read()
    s = re.sub(r"<(script|style)\b.*?</\1>", " ", s, flags=re.S | re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"&[a-z#0-9]+;", " ", s)
    return re.sub(r"\s+", "", s)


def grams(t):
    return set(t[i:i + N] for i in range(max(0, len(t) - N + 1)))


def main():
    if not os.path.exists(HOME):
        raise SystemExit("缺 docs/index.html，先跑 tools/build_site.py")
    hg = grams(text_of(HOME))
    rows = []
    pages = []
    for name in sorted(os.listdir(MDIR)):
        p = os.path.join(MDIR, name, "index.html")
        if os.path.isdir(os.path.join(MDIR, name)) and os.path.exists(p):
            pages.append((name, p))
    for name, p in pages:
        size = os.path.getsize(p)
        raw = open(p, encoding="utf-8", errors="ignore").read()
        has_flag = bool(re.search(r'data-module="[^"]+"', raw))
        t = text_of(p)
        g = grams(t)
        overlap = (len(g & hg) / len(g)) if g else 0.0
        ok = size < MAX_BYTES and has_flag and overlap < MAX_OVERLAP
        rows.append((name, size, has_flag, overlap, ok))

    bad = [r for r in rows if not r[4]]
    print("docs/m/ 模块页共 %d 个" % len(rows))
    print("判据：体积 < %d B；含 data-module；与首页正文 5-gram 重合率 < %.0f%%"
          % (MAX_BYTES, MAX_OVERLAP * 100))
    print()
    print("%-18s %8s %6s %8s %s" % ("页", "字节", "标记", "重合率", "结论"))
    show = rows if ("-v" in sys.argv or bad) else []
    for name, size, flag, ov, ok in show:
        print("%-18s %8d %6s %7.1f%% %s" % (name, size, "有" if flag else "无", ov * 100,
                                            "过" if ok else "不过"))
    if not bad:
        mx = max(r[1] for r in rows)
        mo = max(r[3] for r in rows)
        print("全部 %d 页达标：最大 %d B（上限 %d），最高重合率 %.1f%%（上限 %.0f%%）"
              % (len(rows), mx, MAX_BYTES, mo * 100, MAX_OVERLAP * 100))
        return 0
    print()
    print("不达标 %d 页（上面已逐条列出）" % len(bad))
    return 1


if __name__ == "__main__":
    sys.exit(main())
