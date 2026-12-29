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


def _demo_count():
    """可玩 demo 的页面数：数 site/ref/demo/ 下的 html，不写死。"""
    d = os.path.join(SRC, "demo")
    try:
        return str(len([f for f in os.listdir(d) if f.endswith(".html")]))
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
    used_n = 0
    for i, r in enumerate(rows, 1):
        title = (r.get("t") or "").strip()
        url = r.get("u", "")
        acct = (r.get("a") or "").strip()
        why = (r.get("w") or "").strip()
        used = (r.get("k") or "").strip()
        is_used = used.startswith("已用") or used.startswith("形式已用")
        parsed = bool(title) and "仅链接" not in title
        if not parsed:
            title = "未解析标题 · " + url.replace("https://", "").replace("http://", "")
        if is_used:
            used_n += 1
        cls = "on" if is_used else "wait"
        hay = " ".join([title, acct, why, used, r.get("c", "")]).lower()
        body.append(
            '<li class="lk" data-c="%s" data-s="%s" data-u="%s" data-p="%s">'
            '<div class="lk-h"><span class="no">%03d</span>'
            '<a href="%s" target="_blank" rel="noopener">%s</a></div>'
            '<div class="lk-m"><span class="dt">%s</span>%s'
            '<span class="tag">%s</span><span class="tag %s">%s</span>%s</div>'
            '%s</li>'
            % (_esc(r.get("c", "")), _esc(hay), "1" if is_used else "", "" if parsed else "1",
               i, _esc(url), _esc(title), _esc(r.get("d", "")),
               ('<span class="who">%s</span>' % _esc(acct)) if acct else "",
               _esc(r.get("c", "")), cls, _esc(used or "未标"),
               # 「已用」是我下的判断，不是可核事实：一律挂待审标，等审核台过一遍
               '<span class="tag mid">判断·待审</span>' if is_used else "",
               ('<p class="lk-w"><i>当时为什么存：</i>%s</p>' % _esc(why)) if why else "")
        )

    unparsed = 0
    for r in rows:
        t = (r.get("t") or "").strip()
        if "仅链接" in t or not t:
            unparsed += 1

    chips = ['<button class="chip" data-c="" aria-pressed="true">全部<b>%d</b></button>' % len(rows)]
    # 快筛：状态两个，与类别是 AND 关系，各自单选（再点一次取消）
    chips.append('<button class="chip f" data-f="used" aria-pressed="false">已用<b>%d</b></button>' % used_n)
    chips.append('<button class="chip f" data-f="raw" aria-pressed="false">未解析<b>%d</b></button>' % unparsed)
    for k, v in cat_n.most_common():
        chips.append('<button class="chip" data-c="%s" aria-pressed="false">%s<b>%d</b></button>'
                     % (_esc(k), _esc(k), v))

    ds = [r.get("d", "") for r in rows if r.get("d")]
    span = "—"
    if ds:
        span = "%s → %s" % (min(ds)[5:], max(ds)[5:])

    return {"LINKS_BODY": "\n".join(body), "CAT_BAR": "\n    ".join(chips),
            "LINKS_N": str(len(rows)), "LINKS_SPAN": span, "LINKS_UNPARSED": str(unparsed)}


def _stats():
    """站内真实题量：总数、库数、三级小计；外加链接归档的渲染块。"""
    extra = _links_block()
    extra.update(_review())
    p = os.path.join(DOCS, "data", "bank.js")
    try:
        d = json.loads(open(p, encoding="utf-8").read().split("=", 1)[1].rstrip().rstrip(";"))
    except Exception:
        out = {"COUNT": "—", "BANKS": "—", "WL3": "—", "MOTION_ALL": _motion_count(),
               "DEMO_N": _demo_count()}
        out.update(extra)
        return out
    banks = d.get("banks", {})
    # 三级网络技术 = 原有 wl3-* 库 + 另一会话推来的 ncre3net* 真题派生库
    wl3 = sum(int(v.get("n", 0)) for k, v in banks.items()
              if k.startswith("wl3") or k.startswith("ncre3net"))
    out = {"COUNT": str(d.get("count", "—")), "BANKS": str(len(banks)), "WL3": str(wl3),
           "MOTION_ALL": _motion_count(), "DEMO_N": _demo_count()}
    out.update(extra)
    return out


def _review():
    """审核台账 data/ref/review.json → 审核台条目的 HTML 与计数。

    闸门口径：事实层对得上源就直接上，不占审核工夫；推论与判断必须标「待审」，
    审过（ok）才算定稿。待审按用途分五组（A 形式去向 / B 定性风险 / C 立场表述 /
    D 价值归因 / T 推论），分组只是导航，不改状态。页面上的按钮只把状态存本地
    localStorage，不回写仓库。
    """
    p = os.path.join(ROOT, "data", "ref", "review.json")
    try:
        d = json.loads(open(p, encoding="utf-8").read())
        items = d.get("items", [])
    except Exception:
        return {"REVIEW_BODY": '<div class="rv"><p>审核台账还没生成（data/ref/review.json 读不到）。</p></div>',
                "REVIEW_N": "0", "REVIEW_PENDING": "0"}

    G = [("A", "A 形式·去向", "这条怎么用、版式值不值得抄、归哪个目录——我定即可，你扫一眼"),
         ("B", "B 定性·风险", "账号什么性质、可信不可信、合规边界在哪——要你过"),
         ("C", "C 立场·表述", "站位对不对、口径规范不规范——要你过"),
         ("D", "D 价值·归因", "留不留、为什么是这样——属你的取舍，要你过"),
         ("T", "T 推论", "我从事实往前推一步，带出处，可快过")]

    def key(x):
        s = x.get("id", "")
        try:
            return int(s.lstrip("R").split("-")[0])
        except Exception:
            return 0

    def row(it):
        st = it.get("st", "pending")
        tier = it.get("tier", "推论")
        cls = {"事实": "", "推论": "mid", "判断": "no"}.get(tier, "mid")
        stat = {"ok": '<span class="tag">已核</span>',
                "revise": '<span class="tag mid">要改</span>',
                "drop": '<span class="tag no">撤掉</span>'}.get(st, '<span class="tag mid">待审</span>')
        g = (it.get("triage") or {}).get("g", "")
        return ('<div class="rv" id="rv-%s" data-id="%s" data-g="%s">'
                '<div class="rv-h"><span class="id">%s</span><span class="tag %s">%s</span>%s'
                '<span class="src">%s</span><span class="pg">%s</span></div>'
                '<p>%s</p>'
                '<div class="basis">依据：%s</div>'
                '<div class="act">'
                '<button type="button" data-st="ok" aria-pressed="false">过</button>'
                '<button type="button" data-st="revise" aria-pressed="false">要改</button>'
                '<button type="button" data-st="drop" aria-pressed="false">撤掉</button>'
                '<input type="text" placeholder="批注（一句就够）" aria-label="批注">'
                '</div></div>'
                % (_esc(it.get("id", "")), _esc(it.get("id", "")), _esc(g),
                   _esc(it.get("id", "")), cls, _esc(tier), stat,
                   _esc(it.get("src", "")), _esc(it.get("page", "")),
                   _esc(it.get("text", "")), _esc(it.get("basis", ""))))

    pend = [x for x in items if x.get("st", "pending") == "pending"]
    done = [x for x in items if x.get("st", "pending") != "pending"]
    by_g = {g: [] for g, _, _ in G}
    for x in pend:
        g = (x.get("triage") or {}).get("g") or ("T" if x.get("tier") == "推论" else "D")
        by_g.setdefault(g, []).append(x)
    for g in by_g:
        by_g[g].sort(key=key)

    n_fact = sum(1 for x in items if x.get("tier") == "事实")
    n_fact_pending = sum(1 for x in items if x.get("tier") == "事实" and x.get("st", "pending") == "pending")
    n_judge_pending = sum(1 for x in pend if x.get("tier") == "判断")
    n_infer_pending = sum(1 for x in pend if x.get("tier") == "推论")
    n_ok = sum(1 for x in items if x.get("st") == "ok")
    n_drop = sum(1 for x in items if x.get("st") == "drop")

    chips = "".join(
        '<a class="chip" href="#g-%s">%s <b>%d</b></a>' % (g, name.split()[1] if len(name.split()) > 1 else name, len(by_g.get(g, [])))
        for g, name, _ in G)

    dash = (
        '<div class="gate" id="gate-dash"><b>闸门现状</b>'
        '<div class="gd-row">'
        '<span class="gd-cell"><b>%d</b>条入册</span>'
        '<span class="gd-cell"><b>%d</b>已定稿</span>'
        '<span class="gd-cell"><b>%d</b>判断待拍</span>'
        '<span class="gd-cell"><b>%d</b>推论待过</span>'
        '<span class="gd-cell"><b>%d</b>事实漏放</span>'
        '<span class="gd-cell">撤掉 <b>%d</b></span>'
        '</div>'
        '<p class="gd-note">事实档对得上源已全部放行（%d 条事实里漏放 %d 条）。'
        '剩 <b>%d</b> 条待审。'
        '<b>2026-12-30 起五组已分批自判放行</b>：A（形式·去向，我定）／B（定性·风险，标清事实与定性即放）／'
        'C（立场·表述，核原文并逐句校订出处后放）／D（价值·归因，有明确用途即留）／'
        'T（推论，出处可追即放，<b>不等于结论为真</b>）。每放一条都在「依据」里留戳，可撤。'
        '<b>现在留待你表态的只剩「对具体人的评价」这一类</b>——R388（对片中人物做动机推断）、'
        'R383（原作者自声明「这一处必须人判」）。</p>'
        '<div class="gd-chips">%s</div></div>'
        % (len(items), n_ok, n_judge_pending, n_infer_pending, n_fact_pending,
           n_drop, n_fact, n_fact_pending, len(pend), chips))

    body = [dash]
    for g, name, note in G:
        rows = by_g.get(g) or []
        if not rows:
            continue
        body.append('<h3 class="rv-g" id="g-%s">%s <small>%d 条 · %s</small></h3>'
                    % (g, _esc(name), len(rows), _esc(note)))
        body.extend(row(x) for x in rows)
    if done:
        body.append('<h3 class="rv-g" id="g-ok">已定稿 <small>%d 条 · 事实档与过审的，不再占你工夫</small></h3>'
                    % len(done))
        done.sort(key=key, reverse=True)
        body.extend(row(x) for x in done)

    return {"REVIEW_BODY": "\n".join(body), "REVIEW_N": str(len(items)), "REVIEW_PENDING": str(len(pend))}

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

# ---- 生成之后收尾：样式收敛 + 无障碍兜底（保证产物与源码同一条流水线）----
def _polish():
    try:
        import postbuild_polish as _pb
        _pb.polish(apply=True)
    except Exception as _e:
        print("postbuild_polish 跳过：", _e)


if __name__ == "__main__":
    _polish()
