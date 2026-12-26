#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把散落的字号、间距、字重、行高收敛成固定档位，并输出映射账目。

病灶（实测 2026-12-27）：app.css 里 font-size 有 28 个取值（含 11.5/12.5/13.5/11.8/14.5 这类
0.5px 微差），间距 33 个取值（8/10/9/6/12/14/5/7/11/16…），字重 9 档（400/500/550/600/650/680/700/750/800），
行高 24 档。层次不是设计出来的，是随手累出来的——这就是"AI 味"的底座病灶：不是缺特效，是没节奏。

四把尺子（依据 R170：底座三件塌了，后四个库用得再花也救不回来）：
  字号  6 档   11 12 13 15 17 19        （>20px 的展示型大字不参与）
  间距  8 档   2 4 6 8 10 12 16 20      （>20px 的版心留白不参与）
  字重  3 档   400 600 700              （多层字重 = 没有层级）
  行高  6 档   1.15 1.3 1.45 1.6 1.75 1.9（px 行高与 1 倍紧排不参与）

用法：
  python tools/normalize_type_spacing.py --dry-run              # 只看 app.css 账目
  python tools/normalize_type_spacing.py --apply                # 写入 app.css（留 .bak）
  python tools/normalize_type_spacing.py --html --dry-run       # 只算 docs 下内联样式
  python tools/normalize_type_spacing.py --html --apply         # 写入内联样式（每个文件留 .bak-*）
"""
import argparse
import os
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NO_BAK = bool(os.environ.get("NO_STYLE_BAK"))   # 构建流水线里不留备份（备份不该进产物目录）
CSS = ROOT / "docs" / "assets" / "app.css"
DOCS = ROOT / "docs"

FS_STEPS = [("fs-1", 11.0), ("fs-2", 12.0), ("fs-3", 13.0),
            ("fs-4", 15.0), ("fs-5", 17.0), ("fs-6", 19.0)]
FS_LIMIT = 20.0          # 上限：展示型大标题不参与
FS_FLOOR = 10.0          # 下限：角标级 8/8.5/9px 是刻意压小的，放大反而挤爆徽标
SP_STEPS = [("sp-1", 2.0), ("sp-2", 4.0), ("sp-3", 6.0), ("sp-4", 8.0),
            ("sp-5", 10.0), ("sp-6", 12.0), ("sp-7", 16.0), ("sp-8", 20.0)]
SP_LIMIT = 20.0
FW_STEPS = [("fw-1", 400.0), ("fw-2", 600.0), ("fw-3", 700.0)]
LH_STEPS = [("lh-1", 1.15), ("lh-2", 1.30), ("lh-3", 1.45),
            ("lh-4", 1.60), ("lh-5", 1.75), ("lh-6", 1.90)]
LH_MIN = 1.05          # ≤1.05 是刻意的紧排显示字，不动

TOKEN_BLOCK = """/* ===== 字号/间距/字重/行高档位（由 tools/normalize_type_spacing.py 生成，勿手改） ===== */
:root{
  --fs-1:11px; --fs-2:12px; --fs-3:13px; --fs-4:15px; --fs-5:17px; --fs-6:19px;
  --sp-1:2px; --sp-2:4px; --sp-3:6px; --sp-4:8px;
  --sp-5:10px; --sp-6:12px; --sp-7:16px; --sp-8:20px;
  --fw-1:400; --fw-2:600; --fw-3:700;
  --lh-1:1.15; --lh-2:1.3; --lh-3:1.45; --lh-4:1.6; --lh-5:1.75; --lh-6:1.9;
}
"""

TOKEN_BLOCK_RE = re.compile(r"(?:/\* ===== 字号/间距/字重/行高档位.*?\n\}\n?\s*)+", re.S)
TOKEN_BLOCK_OLD_RE = re.compile(r"\n?/\* ===== 字号与间距档位.*?\n\}\n", re.S)

FS_RE = re.compile(r"font-size:\s*([0-9]+(?:\.[0-9]+)?)px")
SP_RE = re.compile(r"\b(gap|padding|margin|padding-top|padding-bottom|padding-left|padding-right"
                   r"|margin-top|margin-bottom|margin-left|margin-right|row-gap|column-gap):\s*"
                   r"([0-9]+(?:\.[0-9]+)?)px")
SP_SHORTHAND_RE = re.compile(r"\b(padding|margin):\s*([0-9]+(?:\.[0-9]+)?)px(?:\s+([0-9]+(?:\.[0-9]+)?)px)?"
                             r"(?:\s+([0-9]+(?:\.[0-9]+)?)px)?(?:\s+([0-9]+(?:\.[0-9]+)?)px)?")
FW_RE = re.compile(r"font-weight:\s*([0-9]{3})")
LH_RE = re.compile(r"line-height:\s*([0-9]+(?:\.[0-9]+)?)(?![0-9]*px)(?![0-9]*%)")

STYLE_BLOCK_RE = re.compile(r"(<style[^>]*>)(.*?)(</style>)", re.S | re.I)
STYLE_ATTR_RE = re.compile(r'(style=")([^"]*)(")')
TOKENS_STYLE_RE = re.compile(r'<style id="lingdu-tokens">.*?</style>\s*', re.S | re.I)


def nearest(value, steps):
    return min(steps, key=lambda s: (abs(s[1] - value), s[1]))


class Ledger:
    def __init__(self):
        self.maps = {k: Counter() for k in ("fs", "sp", "fw", "lh")}

    def shift(self):
        return {k: max((abs(s - v) for (v, s) in m), default=0.0) for k, m in self.maps.items()}

    def merge(self, other):
        for k in self.maps:
            self.maps[k].update(other.maps[k])


def normalize_css(text, ledger):
    def fs_sub(m):
        val = float(m.group(1))
        if val > FS_LIMIT or val < FS_FLOOR:
            return m.group(0)
        tok, step = nearest(val, FS_STEPS)
        ledger.maps["fs"][(val, step)] += 1
        return f"font-size:var(--{tok})"

    def sp_sub(m):
        prop, val = m.group(1), float(m.group(2))
        if val > SP_LIMIT:
            return m.group(0)
        tok, step = nearest(val, SP_STEPS)
        ledger.maps["sp"][(val, step)] += 1
        return f"{prop}:var(--{tok})"

    def sp_short_sub(m):
        prop = m.group(1)
        parts = [g for g in m.groups()[1:] if g]
        if any(float(p) > SP_LIMIT for p in parts):
            return m.group(0)
        out = []
        for p in parts:
            val = float(p)
            tok, step = nearest(val, SP_STEPS)
            ledger.maps["sp"][(val, step)] += 1
            out.append(f"var(--{tok})")
        return f"{prop}:{' '.join(out)}"

    def fw_sub(m):
        val = float(m.group(1))
        tok, step = nearest(val, FW_STEPS)
        ledger.maps["fw"][(val, step)] += 1
        return f"font-weight:var(--{tok})"

    def lh_sub(m):
        raw = m.group(1)
        if "%" in m.group(0):
            return m.group(0)
        val = float(raw)
        if val <= LH_MIN or val > 3.0:
            return m.group(0)
        tok, step = nearest(val, LH_STEPS)
        ledger.maps["lh"][(val, step)] += 1
        return f"line-height:var(--{tok})"

    out = FS_RE.sub(fs_sub, text)
    out = SP_SHORTHAND_RE.sub(sp_short_sub, out)
    out = SP_RE.sub(sp_sub, out)
    out = FW_RE.sub(fw_sub, out)
    out = LH_RE.sub(lh_sub, out)
    return out


def report(ledger, title):
    print(f"\n=== {title} ===")
    names = {"fs": "字号", "sp": "间距", "fw": "字重", "lh": "行高"}
    unit = {"fs": "px", "sp": "px", "fw": "", "lh": ""}
    for key in ("fs", "sp", "fw", "lh"):
        m = ledger.maps[key]
        if not m:
            continue
        before = len({v for v, _ in m})
        after = len({s for _, s in m})
        total = sum(m.values())
        mx = max((abs(s - v) for (v, s) in m), default=0.0)
        print(f"  {names[key]}：{before} 个取值 -> {after} 档，共改 {total} 处，最大位移 {mx:.2f}{unit[key]}")
        if mx > 2.01:
            worst = sorted(((abs(s - v), v, s) for (v, s) in m), reverse=True)[:3]
            print("    位移偏大的：" + "；".join(f"{v}{unit[key]}->{s}{unit[key]}" for _, v, s in worst))


def do_css(apply, ledger, css_path=CSS):
    text = css_path.read_text(encoding="utf-8")
    text = TOKEN_BLOCK_RE.sub("\n", TOKEN_BLOCK_OLD_RE.sub("\n", text))
    new = normalize_css(text, ledger)
    new = TOKEN_BLOCK.lstrip("\n") + new.lstrip("\n")   # 幂等：不留叠加的空行
    if not apply:
        return
    if not NO_BAK:
        bak = css_path.with_name(css_path.name + ".bak-before-normalize")
        if not bak.exists():
            bak.write_text(css_path.read_text(encoding="utf-8"), encoding="utf-8")
            print(f"备份 -> {bak}")
    css_path.write_text(new, encoding="utf-8")
    print(f"已写入 {css_path}（{len(new)/1024:.1f} KB）")


def do_html(apply, ledger, only=None, base=DOCS):
    pages = sorted(base.rglob("*.html"))
    touched = 0
    for p in pages:
        raw = p.read_text(encoding="utf-8", errors="replace")
        if "<style" not in raw.lower() and "style=" not in raw.lower():
            continue
        if only and p.name not in only:
            continue
        sub = Ledger()
        body = TOKENS_STYLE_RE.sub("", raw) if 'id="lingdu-tokens"' in raw else raw

        def style_attr(m):
            return m.group(1) + normalize_css(m.group(2), sub) + m.group(3)

        def style_block(m):
            return m.group(1) + normalize_css(m.group(2), sub) + m.group(3)

        new = STYLE_ATTR_RE.sub(style_attr, body)
        new = STYLE_BLOCK_RE.sub(style_block, new)
        if sum(len(v) for v in sub.maps.values()) == 0:
            continue
        ledger.merge(sub)
        touched += 1
        if not apply:
            continue
        # 页面自带样式若引用了令牌，必须让令牌在本页可见
        if "var(--fs-" in new or "var(--sp-" in new or "var(--fw-" in new or "var(--lh-" in new:
            tok = f'<style id="lingdu-tokens">\n{TOKEN_BLOCK}</style>\n'
            if "</head>" in new:
                new = new.replace("</head>", tok + "</head>", 1)
            else:
                new = tok + new
        if not NO_BAK:
            bak = p.with_name(p.name + ".bak-before-normalize")
            if not bak.exists():
                bak.write_text(raw, encoding="utf-8")
        p.write_text(new, encoding="utf-8")
    print(f"\n内联样式受影响页面：{touched} 页" + ("（已写入）" if apply else "（干跑未写）"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--html", action="store_true", help="只处理 docs 下 html 的内联样式")
    ap.add_argument("--page", default="", help="限定单个页面文件名，如 ports/index.html 时用 index.html")
    ap.add_argument("--css", default="", help="只处理指定样式表（逗号分隔，相对仓库根），如 q/ld.css,assets/exam.css")
    ap.add_argument("--site", action="store_true", help="改处理 site/ 下的源页面（docs 是构建产物，源头在这里）")
    args = ap.parse_args()
    if not (args.apply or args.dry_run):
        args.dry_run = True

    ledger = Ledger()
    if not args.html:
        targets = [DOCS / x.strip() for x in args.css.split(",") if x.strip()] or [CSS]
        for t in targets:
            one = Ledger()
            do_css(args.apply, one, t)
            report(one, f"{t.relative_to(DOCS)} 账目")
            ledger.merge(one)
    if args.html:
        do_html(args.apply, ledger, only={args.page} if args.page else None,
                base=(ROOT / "site") if args.site else DOCS)
        report(ledger, ("site/" if args.site else "docs") + " 内联样式账目")

    sh = ledger.shift()
    print("\n总最大位移：" + "，".join(f"{k} {v:.2f}" for k, v in sh.items()))
    if args.dry_run:
        print("\n干跑结束，未写文件。加 --apply 写入。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
