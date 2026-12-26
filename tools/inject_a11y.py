#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""给缺「动效可关」兜底的页面补一段最小无障碍样式（幂等）。

判据：系统开启「减少动态效果」时，动效与平滑滚动必须停。这是底座的一部分——
不是"多做一步无障碍"，而是页面在别人机器上不晃眼、不晕。
引用了 app.css / q/ld.css / exam.css / course.css 且这些表已带兜底的页面跳过。
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
COVERED = ["assets/app.css", "q/ld.css", "assets/exam.css", "assets/course.css"]

SNIPPET = (
    '<style id="lingdu-a11y">'
    "@media (prefers-reduced-motion:reduce){*,*::before,*::after{"
    "animation-duration:.01ms!important;animation-iteration-count:1!important;"
    "transition-duration:.01ms!important;scroll-behavior:auto!important}}"
    "</style>\n"
)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()

    changed = skipped = 0
    for p in DOCS.rglob("*.html"):
        raw = p.read_text(encoding="utf-8", errors="replace")
        if "prefers-reduced-motion" in raw:
            continue
        if any(c in raw for c in COVERED):     # 样式表已带兜底
            skipped += 1
            continue
        if "</head>" not in raw:
            continue
        changed += 1
        if not args.apply:
            continue
        new = raw.replace("</head>", SNIPPET + "</head>", 1)
        p.write_text(new, encoding="utf-8")
    print(f"需补兜底页面 {changed} 页；因样式表已覆盖跳过 {skipped} 页"
          + ("（已写入）" if args.apply else "（干跑）"))

    # 第二件事：整页没有任何 line-height 的，正文行距退回浏览器默认 1.2——这是"没节奏"最典型的症状。
    # 给它一条可继承的正文行距（用档位令牌），段落自带行距的照旧覆盖。
    lh_fixed = 0
    for p in DOCS.rglob("*.html"):
        raw = p.read_text(encoding="utf-8", errors="replace")
        if "line-height" in raw or 'id="lingdu-tokens"' not in raw:
            continue
        if "assets/app.css" in raw or "q/ld.css" in raw:   # 样式表里有行高，够了
            continue
        lh_fixed += 1
        if not args.apply:
            continue
        p.write_text(raw.replace('<style id="lingdu-tokens">',
                                 '<style id="lingdu-tokens">\nbody{line-height:var(--lh-4)}', 1),
                     encoding="utf-8")
    print(f"无行距页面补齐 {lh_fixed} 页" + ("（已写入）" if args.apply else "（干跑）"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
