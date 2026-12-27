# -*- coding: utf-8 -*-
"""
/m/ 全量验收（2026-12-28）。

给「模块独立页」定三条硬判据，缺一条就不算修好：
  1. 单页 < 8192 B（自有内容，不背整份首页）
  2. 与首页正文 12-gram 重合率 ≤ 2%（≈0）
  3. 页面带 data-module="<mod>"，能和首页一眼分开
另外顺带查模板占位符（__SIX__ / __TOTAL__）有没有漏进产物。

跑法：python3 -X utf8 tools/check_m_pages.py
退出码 0 = 全部达标；1 = 有页面不达标（表格里标 ⚠）。
"""
import glob
import io
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")
LIMIT = 8192
OVERLAP_MAX = 2  # 百分比


def text_of(path):
    s = io.open(path, encoding="utf-8", errors="ignore").read()
    s = re.sub(r"<script.*?</script>|<style.*?</style>", "", s, flags=re.S)
    t = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"\s+", "", t)


def grams(t, n=12, step=6):
    return {t[i:i + n] for i in range(0, max(0, len(t) - n), step)}


def main():
    home = grams(text_of(os.path.join(DOCS, "index.html")))
    rows, bad = [], 0
    for p in sorted(glob.glob(os.path.join(DOCS, "m", "*", "index.html"))):
        mod = os.path.basename(os.path.dirname(p))
        raw = io.open(p, encoding="utf-8", errors="ignore").read()
        size = os.path.getsize(p)
        g = grams(text_of(p))
        ov = round(100.0 * len(g & home) / max(1, len(g)))
        has_mark = ('data-module="%s"' % mod) in raw
        ph = len(re.findall(r"__SIX__|__TOTAL__", raw))
        ok = size < LIMIT and ov <= OVERLAP_MAX and has_mark and ph == 0
        if not ok:
            bad += 1
        rows.append((mod, size, ov, has_mark, ph, ok))

    print("%-14s %7s %6s %6s %5s %s" % ("模块", "字节", "重合", "标记", "占位", "判定"))
    print("-" * 52)
    for mod, size, ov, hm, ph, ok in sorted(rows, key=lambda x: -x[1]):
        print("%-14s %7d %5d%% %6s %5d %s"
              % (mod, size, ov, "有" if hm else "无", ph, "达标" if ok else "⚠ 不达标"))
    print("-" * 52)
    print("共 %d 页 · 超 %dB 的 %d 个 · 重合率超 %d%% 的 %d 个 · 缺标记 %d 个 · 残留占位符 %d 处"
          % (len(rows),
             LIMIT, sum(1 for r in rows if r[1] >= LIMIT),
             OVERLAP_MAX, sum(1 for r in rows if r[2] > OVERLAP_MAX),
             sum(1 for r in rows if not r[3]),
             sum(r[4] for r in rows)))
    print("结论：%s" % ("全部达标" if bad == 0 else "%d 页不达标" % bad))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
