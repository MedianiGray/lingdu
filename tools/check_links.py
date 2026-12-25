# -*- coding: utf-8 -*-
"""检查 docs 下预渲染页面的站内链接是否都落地（相对路径 → 文件存在）。

用法：python tools/check_links.py
只查 docs/q、docs/s、docs/x、docs/v、docs/l、docs/p、docs/m、docs/b 里 index.html 的
href/src，外部链接（http、mailto、#）跳过。
"""
import io
import os
import re
import sys
from collections import Counter
from urllib.parse import unquote, urldefrag

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")
TARGETS = ["q", "s", "x", "v", "l", "p", "m", "b", "exam"]

HREF = re.compile(r'(?:href|src)="([^"]+)"')


def resolve(base_dir, href):
    href = urldefrag(href)[0].split("?")[0]
    if not href or href.startswith(("http://", "https://", "mailto:", "javascript:", "data:", "#", "//")):
        return None
    if href.startswith("/"):
        return os.path.join(DOCS, href.lstrip("/"))
    p = os.path.normpath(os.path.join(base_dir, unquote(href)))
    if p.endswith(os.sep) or href.endswith("/"):
        p = os.path.join(p, "index.html")
    return p


def main():
    bad = Counter()
    samples = {}
    pages = 0
    links = 0
    for t in TARGETS:
        root = os.path.join(DOCS, t)
        if not os.path.isdir(root):
            continue
        for dirpath, _, files in os.walk(root):
            if "index.html" not in files:
                continue
            pages += 1
            fp = os.path.join(dirpath, "index.html")
            s = io.open(fp, encoding="utf-8", errors="replace").read()
            for href in HREF.findall(s):
                p = resolve(dirpath, href)
                if p is None:
                    continue
                links += 1
                if not os.path.exists(p):
                    key = os.path.relpath(fp, DOCS)
                    bad[key] += 1
                    samples.setdefault(key, href)
    print("pages", pages, "internal links", links, "broken targets", sum(bad.values()), "affected pages", len(bad))
    for k, n in bad.most_common(15):
        print("  %-40s %2d broken, e.g. %s" % (k, n, samples.get(k)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
