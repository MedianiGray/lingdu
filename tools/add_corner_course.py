#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""题库角落加「课程」小入口（右下角胶囊），并把课程从正面列表里摘掉。

- 注入：在目标页 </body> 前放一行 <script defer src="…/assets/corner.js"></script>，可重复跑（幂等）
- 摘除：删掉页面里 <div class="coursenav">…</div> 这块「课程单页」正面排列
用法: python3 -X utf8 tools/add_corner_course.py [--check]
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")

TAG_RE = re.compile(r"[ \t]*<script[^>]*assets/corner\.js[^>]*>\s*</script>\r?\n?", re.I)
COURSENAV_RE = re.compile(r"[ \t]*<div class=\"coursenav\">[\s\S]*?</div>\r?\n?", re.I)


def targets():
    out = [os.path.join(DOCS, "index.html"), os.path.join(DOCS, "app", "index.html")]
    out += sorted(glob.glob(os.path.join(DOCS, "b", "**", "index.html"), recursive=True))
    out += sorted(glob.glob(os.path.join(DOCS, "q", "index.html")))
    out += sorted(glob.glob(os.path.join(DOCS, "q", "*", "index.html")))
    out += sorted(glob.glob(os.path.join(DOCS, "m", "**", "index.html"), recursive=True))
    seen, uniq = set(), []
    for p in out:
        if p in seen or not os.path.isfile(p):
            continue
        # 课程页自身不挂入口
        if os.path.basename(p) in ("net.html", "linux.html", "python.html", "ai31.html"):
            continue
        seen.add(p)
        uniq.append(p)
    return uniq


def rel_src(path):
    rel = os.path.relpath(DOCS, os.path.dirname(path))  # '.' / '..' / '../..'
    prefix = "" if rel == "." else rel.replace(os.sep, "/") + "/"
    return prefix + "assets/corner.js"


def main():
    check = "--check" in sys.argv
    injected = removed = skipped = no_body = 0
    for p in targets():
        with open(p, "r", encoding="utf-8", errors="surrogateescape") as f:
            html = f.read()
        orig = html

        if COURSENAV_RE.search(html):
            html = COURSENAV_RE.sub("", html)
            removed += 1

        if "assets/corner.js" not in html:
            tag = '<script defer src="%s"></script>\n' % rel_src(p)
            if "</body>" in html:
                html = html.replace("</body>", tag + "</body>", 1)
                injected += 1
            else:
                no_body += 1
        else:
            skipped += 1

        if html != orig and not check:
            with open(p, "w", encoding="utf-8", errors="surrogateescape") as f:
                f.write(html)

    print("目标页 %d · 注入 %d · 已有跳过 %d · 摘掉课程正面块 %d · 无 body %d%s"
          % (len(targets()), injected, skipped, removed, no_body,
             "（--check 未落盘）" if check else ""))


if __name__ == "__main__":
    main()
