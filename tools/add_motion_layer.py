#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""给页面挂动效层（docs/assets/motion.js）：顶部阅读进度 + 进入视口渐显 + 平滑锚点。

幂等：已经有 motion.js 的页面跳过。目标页与「课程角落入口」一致，另加课程页与资料页。
用法: python3 -X utf8 tools/add_motion_layer.py [--check]
"""
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import add_corner_course as CC  # 复用同一份目标页清单

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")
TAG_RE = re.compile(r"[ \t]*<script[^>]*assets/motion\.js[^>]*>\s*</script>\r?\n?", re.I)


def all_targets():
    """全站：docs 下所有 html（含 7067 个单题页、12064 个页面）。"""
    return glob.glob(os.path.join(DOCS, "**", "*.html"), recursive=True)


def extra_targets():
    out = []
    for pat in ("x/**/index.html", "v/**/index.html"):
        out += glob.glob(os.path.join(DOCS, pat), recursive=True)
    for name in ("net.html", "linux.html", "python.html", "ai31.html", "ledger.html"):
        p = os.path.join(DOCS, name)
        if os.path.isfile(p):
            out.append(p)
    return out


def rel_src(path):
    rel = os.path.relpath(DOCS, os.path.dirname(path))
    prefix = "" if rel == "." else rel.replace(os.sep, "/") + "/"
    return prefix + "assets/motion.js"


def main():
    check = "--check" in sys.argv
    files = list(dict.fromkeys(all_targets() + CC.targets() + extra_targets()))
    files = [f for f in files if os.path.isfile(f)]
    injected = skipped = no_body = 0
    for p in files:
        with open(p, "r", encoding="utf-8", errors="surrogateescape") as f:
            html = f.read()
        if "assets/motion.js" in html:
            skipped += 1
            continue
        tag = '<script defer src="%s"></script>\n' % rel_src(p)
        if "</body>" not in html:
            no_body += 1
            continue
        html = html.replace("</body>", tag + "</body>", 1)
        injected += 1
        if not check:
            with open(p, "w", encoding="utf-8", errors="surrogateescape") as f:
                f.write(html)
    print("目标页 %d · 挂上 %d · 已有 %d · 无 body %d%s"
          % (len(files), injected, skipped, no_body, "（--check 未落盘）" if check else ""))


if __name__ == "__main__":
    main()
