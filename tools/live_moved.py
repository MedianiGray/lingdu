#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""旧地址 /ref/live/** 的转接页（采集台迁到 /live/ 之后）。

为什么留这一层：
  全站 20+ 个页面（docs/b/*）侧栏里把 /ref/live/ 写死了，旧书签、旧分享链接也在用。
  迁址后直接删目录，这些入口全变 404。这里给三个旧文件各留一张轻量转接页：
  meta refresh + 可见链接 + canonical，内容固定、幂等写入
  （已存在且带标记就跳过，避免每轮构建都产生 diff）。

不依赖 feed.json，不碰数据，可以单独跑。
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OLD_DIR = os.path.join(ROOT, "docs", "ref", "live")
MARK = "<!-- live-moved:to=/live/ -->"

TARGETS = [
    ("index.html", "../../live/", "实时采集台",
     "采集台已迁到 <code>/live/</code>，勾选记录与清单照旧直连统一大库。"),
    ("picks.html", "../../live/picks.html", "我记下的清单",
     "清单页随采集台一起迁到 <code>/live/picks.html</code>。"),
    ("how.html", "../../live/how.html", "采集台怎么配、怎么验",
     "这份说明随采集台迁到 <code>/live/how.html</code>。"),
]

TPL = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} · 已迁址 · 灵度工坊</title>
<meta name="robots" content="noindex,follow">
<link rel="canonical" href="{target}">
<meta http-equiv="refresh" content="0; url={target}">
<style>
body{{margin:0;min-height:100vh;display:grid;place-items:center;background:#0d1117;color:#e6edf3;
  font:15px/1.7 -apple-system,"Segoe UI","Noto Sans SC",sans-serif}}
.box{{max-width:520px;padding:26px 24px;border:1px solid #2a3340;border-radius:14px;background:#161b22}}
h1{{margin:0 0 10px;font-size:18px;font-weight:600}}
p{{margin:0 0 10px;color:#9aa7b4}}
a{{color:#58a6ff}}
code{{background:#0d1117;border:1px solid #2a3340;border-radius:5px;padding:1px 5px;font-size:13px}}
</style></head>
<body><div class="box">
<h1>{title} · 已迁址</h1>
<p>{text}</p>
<p>没自动跳转就点这里：<a href="{target}">{target}</a></p>
<p style="font-size:12.5px;color:#6e7b8b">旧地址保留转接，不会消失。{mark}</p>
</div></body></html>
"""


def main():
    os.makedirs(OLD_DIR, exist_ok=True)
    for name, target, title, text in TARGETS:
        p = os.path.join(OLD_DIR, name)
        if os.path.exists(p):
            try:
                with open(p, "r", encoding="utf-8", errors="replace") as fp:
                    if MARK in fp.read(4096):
                        print("跳过（已是转接页）", os.path.relpath(p, ROOT))
                        continue
            except Exception:
                pass
        with open(p, "w", encoding="utf-8", newline="\n") as fp:
            fp.write(TPL.format(title=title, text=text, target=target, mark=MARK))
        print("写好转接页", os.path.relpath(p, ROOT), "->", target)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
