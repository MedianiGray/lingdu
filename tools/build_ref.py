# -*- coding: utf-8 -*-
"""构建「参考库」子站 /ref/（2026-12-26）。

作用：把 site/ref/ 下的源页面复制成 docs/ref/，并把页面里的 {{COUNT}} / {{BANKS}} / {{WL3}}
换成构建产物里的真实题量（读 docs/data/bank.js），避免页面上的数字跟站内对不上。

目录约定：
  site/ref/index.html            参考库首页（10 种特效清单 + 四条可玩 demo 入口）
  site/ref/motion/index.html     10 条特效逐条评估
  site/ref/demo/*.html           零依赖 demo：boom / accordion / parallax / compare

跑法：python3 -X utf8 tools/build_ref.py（build_site.py 末尾会自动调）
产物：docs/ref/**
"""
import json
import os
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "site", "ref")
DOCS = os.path.join(ROOT, "docs")
OUT = os.path.join(DOCS, "ref")


def _motion_count():
    """动效全景的条数：数 motion 页里带编号的行，不写死，免得改表忘了改数。"""
    p = os.path.join(SRC, "motion", "index.html")
    try:
        s = open(p, encoding="utf-8").read()
        return str(s.count('class="n"'))
    except Exception:
        return "—"


def _esc(s):
    import html
    return html.escape(str(s or ""), quote=True)


def _links_block():
    """把 data/ref/links.json 渲染成 /ref/links/ 的列表主体与筛选条。

    列表按日期倒序（最近的在上），编号跟着显示顺序走；标题抓不到的照实标未解析，
    不给它配别的标题。构建期就写成真 HTML，关掉 JS 也能整页读完，JS 只负责筛选。
    """
    p = os.path.join(ROOT, "data", "ref", "links.json")
    try:
        rows = json.load(open(p, encoding="utf-8"))
    except Exception as e:
        print("links.json 读取失败：", e)
        return {"LINKS_BODY": '<li class="lk"><p class="lk-w">数据源缺失，见 data/ref/links.json</p></li>',
                "CAT_BAR": "", "LINKS_N": "—", "LINKS_SPAN": "—", "LINKS_UNPARSED": "—"}

    rows = sorted(rows, key=lambda r: (r.get("d", ""), r.get("u", "")), reverse=True)
    from collections import Counter
    cat_n = Counter(r.get("c", "待分类") for r in rows)

    body = []
    for i, r in enumerate(rows, 1):
        title = (r.get("t") or "").strip()
        url = r.get("u", "")
        acct = (r.get("a") or "").strip()
        why = (r.get("w") or "").strip()
        used = (r.get("k") or "").strip()
        parsed = bool(title) and "仅链接" not in title
        if not parsed:
            title = "未解析标题 · " + url.replace("https://", "").replace("http://", "")
        cls = "on" if used.startswith("已用") else "wait"
        hay = " ".join([title, acct, why, used, r.get("c", "")]).lower()
        body.append(
            '<li class="lk" data-c="%s" data-s="%s">'
            '<div class="lk-h"><span class="no">%03d</span>'
            '<a href="%s" target="_blank" rel="noopener">%s</a></div>'
            '<div class="lk-m"><span class="dt">%s</span>%s'
            '<span class="tag">%s</span><span class="tag %s">%s</span></div>'
            '%s</li>'
            % (_esc(r.get("c", "")), _esc(hay), i, _esc(url), _esc(title), _esc(r.get("d", "")),
               ('<span class="who">%s</span>' % _esc(acct)) if acct else "",
               _esc(r.get("c", "")), cls, _esc(used or "未标"),
               ('<p class="lk-w"><i>当时为什么存：</i>%s</p>' % _esc(why)) if why else "")
        )

    chips = ['<button class="chip" data-c="" aria-pressed="true">全部<b>%d</b></button>' % len(rows)]
    for k, v in cat_n.most_common():
        chips.append('<button class="chip" data-c="%s" aria-pressed="false">%s<b>%d</b></button>'
                     % (_esc(k), _esc(k), v))

    ds = [r.get("d", "") for r in rows if r.get("d")]
    span = "—"
    if ds:
        span = "%s → %s" % (min(ds)[5:], max(ds)[5:])
    unparsed = sum(1 for r in rows if "仅链接" in (r.get("t") or "") or not (r.get("t") or "").strip())

    return {"LINKS_BODY": "\n".join(body), "CAT_BAR": "\n    ".join(chips),
            "LINKS_N": str(len(rows)), "LINKS_SPAN": span, "LINKS_UNPARSED": str(unparsed)}


def _stats():
    """站内真实题量：总数、库数、三级小计；外加链接归档的渲染块。"""
    extra = _links_block()
    p = os.path.join(DOCS, "data", "bank.js")
    try:
        d = json.loads(open(p, encoding="utf-8").read().split("=", 1)[1].rstrip().rstrip(";"))
    except Exception:
        out = {"COUNT": "—", "BANKS": "—", "WL3": "—", "MOTION_ALL": _motion_count()}
        out.update(extra)
        return out
    banks = d.get("banks", {})
    # 三级网络技术 = 原有 wl3-* 库 + 另一会话推来的 ncre3net* 真题派生库
    wl3 = sum(int(v.get("n", 0)) for k, v in banks.items()
              if k.startswith("wl3") or k.startswith("ncre3net"))
    out = {"COUNT": str(d.get("count", "—")), "BANKS": str(len(banks)), "WL3": str(wl3),
           "MOTION_ALL": _motion_count()}
    out.update(extra)
    return out


def main():
    if not os.path.isdir(SRC):
        print("build_ref 跳过：没有 site/ref/")
        return
    st = _stats()
    n = 0
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    for dirpath, _dirs, files in os.walk(SRC):
        rel = os.path.relpath(dirpath, SRC)
        dst_dir = OUT if rel == "." else os.path.join(OUT, rel)
        os.makedirs(dst_dir, exist_ok=True)
        for fn in files:
            sp = os.path.join(dirpath, fn)
            dp = os.path.join(dst_dir, fn)
            if fn.endswith(".html"):
                s = open(sp, encoding="utf-8").read()
                for k, v in st.items():
                    s = s.replace("{{%s}}" % k, v)
                open(dp, "w", encoding="utf-8", newline="\n").write(s)
            else:
                shutil.copy2(sp, dp)
            n += 1
    pages = sum(1 for dp, _d, fs in os.walk(OUT) for f in fs if f.endswith(".html"))
    print("ref: %d 个文件 / %d 页（站内 %s 题 · %s 库 · 三级 %s 题）"
          % (n, pages, st["COUNT"], st["BANKS"], st["WL3"]))


if __name__ == "__main__":
    main()
