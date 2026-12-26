#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""页面基线检查：把「AI 味」拆成可量的项，给每个页面打分。

依据（2026-12-27）：R170 的判据——底座三件（HTML 结构 / CSS 层次 / JS 交互）塌了，
后四个库（React / Three.js / GSAP / ECharts）用得再花也救不回来。所以这套检查只量底座，
不量特效。特效是加分项，底座是及格线。

七项，各 1 分：
  1 struct   有 lang、viewport、title，且只有一个 h1
  2 token    页面内联样式已收敛：裸 px 字号 ≤3 处、裸 px 间距 ≤10 处，且已用 var(--fs/--sp)
  3 rhythm   行高层级 ≥2 档（页面 + 它引用的 app.css 合起来算）
  4 weight   字重层级 1~3 档（多了就是没层级）
  5 link     零外部依赖（不引外部 CDN / 字体 / 统计）
  6 a11y     有 prefers-reduced-motion 兜底
  7 size     单页 HTML ≤ 300 KB

用法：
  python tools/check_page_baseline.py                  # 检查关键页
  python tools/check_page_baseline.py --all            # 扫全部 docs 页面（慢）
  python tools/check_page_baseline.py --json out.json  # 另存明细
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
BASE_CSS = {
    k: (DOCS / k).read_text(encoding="utf-8", errors="replace")
    for k in ("assets/app.css", "q/ld.css", "assets/exam.css", "assets/course.css")
    if (DOCS / k).exists()
}

KEY_PAGES = [
    "index.html",
    "ports/index.html",
    "ref/links/index.html",
    "ref/review/index.html",
    "net.html",
    "exam/index.html",
    "inbox/index.html",
    "ledger.html",
]

FS_NUM = re.compile(r"font-size:\s*([0-9]+(?:\.[0-9]+)?)px")
FS_TOK = re.compile(r"font-size:\s*var\(--fs-")
SP_NUM = re.compile(r"(?:gap|padding|margin)[a-z-]*:\s*([0-9]+(?:\.[0-9]+)?)px")
SP_TOK = re.compile(r"var\(--sp-")
LH = re.compile(r"line-height:\s*(?:var\(--lh-[0-9]\)|[0-9]+(?:\.[0-9]+)?)")
FW = re.compile(r"font-weight:\s*(?:var\(--fw-[0-9]\)|[0-9]{3}|bold|normal)")
# 只算"依赖"：外部样式表 / 脚本 / 字体 / @import。正文里的来源链接不算。
EXT = re.compile(
    r'(?:<link[^>]*href|<script[^>]*src|<img[^>]*src|<iframe[^>]*src)[^>]{0,200}?https?://'
    r'|@import\s+url\(\s*["\']?https?://',
    re.I,
)
REDUCED = re.compile(r"prefers-reduced-motion")
H1 = re.compile(r"<h1[\s>]", re.I)


def check(path: Path):
    raw = path.read_text(encoding="utf-8", errors="replace")
    low = raw.lower()
    size_kb = len(raw.encode("utf-8")) / 1024.0
    full = raw + "\n" + "".join(v for k, v in BASE_CSS.items() if k in raw)

    # 只数"该收敛却没收敛"的裸值：>20px 的展示型字号与版心留白是刻意的，不记账
    fs_num = len([v for v in FS_NUM.findall(raw) if float(v) <= 20])
    fs_tok = len(FS_TOK.findall(raw))
    sp_num = len([v for v in SP_NUM.findall(raw) if float(v) <= 20])
    sp_tok = len(SP_TOK.findall(raw))
    lh = set(LH.findall(full))
    fw = set(FW.findall(full))
    # data: URI 内嵌图标不算外链；canonical 也不是依赖
    bare = re.sub(r"<link[^>]*rel=[\"']?icon[^>]*>", "", raw, flags=re.I)
    bare = re.sub(r"<img[^>]*src=[\"']?data:[^>]*>", "", bare, flags=re.I)
    ext = len([m for m in EXT.findall(bare) if "rel=\"canonical\"" not in m and "rel='canonical'" not in m])
    h1 = len(H1.findall(raw))

    items = {}
    items["struct"] = 1 if ("lang=" in low and "viewport" in low and "<title" in low and h1 == 1) else 0
    items["token"] = 1 if (fs_num <= 3 and sp_num <= 10 and (fs_tok + sp_tok) > 0) else 0
    items["rhythm"] = 1 if len(lh) >= 2 else 0
    items["weight"] = 1 if 1 <= len(fw) <= 3 else 0
    items["link"] = 1 if ext == 0 else 0
    items["a11y"] = 1 if REDUCED.search(full) else 0
    items["size"] = 1 if size_kb <= 300 else 0

    return {
        "page": str(path.relative_to(DOCS)).replace("\\", "/"),
        "score": sum(items.values()),
        "of": 7,
        "kb": round(size_kb, 1),
        "fs_raw": fs_num,
        "fs_tok": fs_tok,
        "sp_raw": sp_num,
        "sp_tok": sp_tok,
        "lh_levels": len(lh),
        "fw_levels": len(fw),
        "ext_links": ext,
        "h1": h1,
        **{f"_{k}": v for k, v in items.items()},
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--json", default="")
    args = ap.parse_args()

    if args.all:
        pages = sorted(p for p in DOCS.rglob("*.html") if "_src" not in p.parts)
    else:
        pages = [DOCS / p for p in KEY_PAGES if (DOCS / p).exists()]

    rows = []
    for p in pages:
        try:
            rows.append(check(p))
        except Exception as e:
            rows.append({"page": str(p), "score": -1, "err": str(e)})

    hdr = (f"{'页面':<28}{'分':>3}{'/7':>3}{'KB':>9}{'内联裸字号':>11}{'令牌字号':>9}"
           f"{'内联裸间距':>11}{'令牌间距':>9}{'行高':>5}{'字重':>5}{'外链':>5}{'h1':>4}")
    print(hdr)
    print("-" * 100)
    for r in sorted(rows, key=lambda x: x.get("score", 0)):
        if r.get("score", -1) < 0:
            print(f"{r['page']:<28} 读失败 {r.get('err', '')[:40]}")
            continue
        print(f"{r['page']:<28}{r['score']:>3}{'':>3}{r['kb']:>9}{r['fs_raw']:>11}{r['fs_tok']:>9}"
              f"{r['sp_raw']:>11}{r['sp_tok']:>9}{r['lh_levels']:>5}{r['fw_levels']:>5}"
              f"{r['ext_links']:>5}{r['h1']:>4}")

    ok = [r for r in rows if r.get("score", -1) >= 0]
    if ok:
        avg = sum(r["score"] for r in ok) / len(ok)
        print(f"\n共 {len(ok)} 页，均分 {avg:.1f}/7；满分 {sum(1 for r in ok if r['score'] == 7)} 页")
        weak = [r for r in ok if r["score"] < 7]
        if weak:
            gaps = {k: 0 for k in ["struct", "token", "rhythm", "weight", "link", "a11y", "size"]}
            for r in weak:
                for k in gaps:
                    if not r["_" + k]:
                        gaps[k] += 1
            print("缺口分布（未达标的页数）：" + "，".join(f"{k} {v}" for k, v in gaps.items() if v))

    if args.json:
        Path(args.json).write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"明细 -> {args.json}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
