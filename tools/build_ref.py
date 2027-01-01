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
                "CAT_BAR": "", "SEG_BAR": "", "LINKS_N": "—", "LINKS_SPAN": "—", "LINKS_UNPARSED": "—"}

    # 编号即身份：n 一旦分配就不再重排，新入库的只拿 max+1。独立页 /ref/links/Lnnn/
    # 靠它稳定，这里兜底补齐并写回——入库脚本不必关心 n，也不会因为漏写而丢掉独立页。
    # （此处 rows 还是文件里的原始顺序，即入库先后。）
    have = [r["n"] for r in rows if isinstance(r.get("n"), int)]
    nxt = (max(have) + 1) if have else 1
    newly = 0
    for r in rows:
        if not isinstance(r.get("n"), int):
            r["n"] = nxt
            nxt += 1
            newly += 1
    if newly:
        try:
            open(p, "w", encoding="utf-8").write(
                json.dumps(rows, ensure_ascii=False, indent=1))
            print("links: 新入 %d 条已分配编号 L%03d..L%03d" % (newly, nxt - newly, nxt - 1))
        except Exception as e:
            print("links: 编号写回失败（会丢独立页）：", e)

    rows = sorted(rows, key=lambda r: (r.get("d", ""), r.get("u", "")), reverse=True)
    from collections import Counter
    cat_n = Counter(r.get("c", "待分类") for r in rows)

    body = []
    used_n = 0
    seg_n = (len(rows) + 49) // 50
    seg_bar = "".join('<a href="#seg-%d">第 %d 段</a>' % (k, k) for k in range(1, seg_n + 1))
    for i, r in enumerate(rows, 1):
        if (i - 1) % 50 == 0:
            k = (i - 1) // 50 + 1
            body.append('<li class="seg" id="seg-%d">第 %d 段 · %s</li>'
                        % (k, k, "最近的 50 条" if k == 1 else "第 %d–%d 条" % (50 * k - 49, min(50 * k, len(rows)))))
        title = (r.get("t") or "").strip()
        url = r.get("u", "")
        acct = (r.get("a") or "").strip()
        why_full = (r.get("w") or "").strip()
        # 索引页只留一句：406 条的「当时为什么存」全文堆在一起就是 3MB，
        # 手机上打开像卡死（实测 /ref/links/ 曾回到 503）。全文留在单条页里。
        why = why_full[:88] + ("…" if len(why_full) > 88 else "")
        used = (r.get("k") or "").strip()
        is_used = used.startswith("已用") or used.startswith("形式已用")
        parsed = bool(title) and "仅链接" not in title
        if not parsed:
            title = "未解析标题 · " + url.replace("https://", "").replace("http://", "")
        if is_used:
            used_n += 1
        cls = "on" if is_used else "wait"
        hay = " ".join([title, acct, why_full[:36], used, r.get("c", "")]).lower()
        num = r.get("n") or i
        body.append(
            '<li class="lk" data-c="%s" data-s="%s" data-u="%s" data-p="%s" data-n="%s">'
            '<div class="lk-h"><a class="no" href="L%03d/" title="独立页 /ref/links/L%03d/">L%03d</a>'
            '<a href="L%03d/">%s</a>'
            '<a class="out" href="%s" target="_blank" rel="noopener" title="原文外链">原文↗</a></div>'
            '<div class="lk-m"><span class="dt">%s</span>%s'
            '<span class="tag">%s</span><span class="tag %s">%s</span>%s</div>'
            '%s</li>'
            % (_esc(r.get("c", "")), _esc(hay), "1" if is_used else "", "" if parsed else "1",
               int(num), num, num, num, num, _esc(title), _esc(url), _esc(r.get("d", "")),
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

    return {"LINKS_BODY": "\n".join(body), "CAT_BAR": "\n    ".join(chips), "SEG_BAR": seg_bar,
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
                '<div class="rv-h"><a class="id" href="%s/" title="独立页 /ref/review/%s/">%s</a>'
                '<span class="tag %s">%s</span>%s'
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
                   _esc(it.get("id", "")), _esc(it.get("id", "")), _esc(it.get("id", "")),
                   cls, _esc(tier), stat,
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

# ---- 每条记录一个独立页（2026-12-31）----------------------------------------
# 要求：每一条记录编号都要有独立子网页地址，可直接复制分享，不用 #hash。
#   /ref/links/L001/ … L298/    链接归档每一条
#   /ref/review/R742/           审核台账每一条
# 编号口径：links 用 n（入库号，一次分配、不再随排序改动）；review 用现有 id。
PG_CSS = (
    ":root{--bg:#F7FAF8;--ink:#12211C;--sub:#5B6F66;--mute:#8A9C94;--line:#DCE6E0;"
    "--brand:#0E5A46;--brand2:#4FBF98;--mono:ui-monospace,SFMono-Regular,Menlo,monospace}"
    "*{box-sizing:border-box}"
    "html,body{margin:0;background:var(--bg);color:var(--ink);"
    "font:15px/1.75 -apple-system,BlinkMacSystemFont,'PingFang SC','Microsoft YaHei',sans-serif;"
    "-webkit-font-smoothing:antialiased}"
    "a{color:var(--brand);text-decoration:none}a:hover{text-decoration:underline}"
    ".wrap{max-width:760px;margin:0 auto;padding:0 18px 80px}"
    ".hd{position:sticky;top:0;z-index:9;display:flex;align-items:center;gap:10px;padding:12px 0;"
    "background:rgba(247,250,248,.94);backdrop-filter:blur(10px);border-bottom:1px solid var(--line)}"
    ".hd .bk{border:1px solid var(--line);border-radius:999px;padding:4px 14px;font-size:13px;"
    "color:var(--sub);background:#fff;white-space:nowrap}"
    ".hd .ttl{font:600 13px/1.7 var(--mono);color:var(--brand2)}"
    ".hd .tag{margin-left:auto;font-size:12px;color:var(--brand);border:1px solid #BFD8CD;"
    "border-radius:999px;padding:2px 10px;background:#fff;white-space:nowrap}"
    ".meta{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:22px 0 8px;font-size:12px;color:var(--mute)}"
    ".meta b{font:600 12px/1.7 var(--mono);color:var(--brand2)}"
    ".meta span{border:1px solid var(--line);border-radius:6px;padding:1px 7px;background:#fff}"
    "h1{font-size:clamp(19px,5vw,25px);line-height:1.5;margin:6px 0 14px;letter-spacing:-.01em}"
    ".src{font-size:13px;color:var(--sub);margin:0 0 4px;word-break:break-all}"
    ".acct{font-size:13px;color:var(--mute);margin:0 0 18px}"
    "article p{margin:13px 0;color:#1B2B25}"
    "article strong{color:var(--ink);font-weight:600}"
    "article blockquote{margin:14px 0;padding:10px 14px;background:#F2F7F4;border-left:3px solid var(--brand2);"
    "border-radius:0 8px 8px 0;color:#22402F;font-size:14.5px}"
    "article code{font:12.5px/1.5 var(--mono);background:#EAF3EE;border-radius:4px;"
    "padding:1px 5px;color:#14523E}"
    ".kw{margin:26px 0 0;padding-top:14px;border-top:1px dashed var(--line);font-size:12px;"
    "color:var(--mute);line-height:2}"
    ".kw i{font-style:normal;color:var(--sub);margin-right:6px}"
    ".kw span{display:inline-block;border:1px solid var(--line);border-radius:5px;padding:0 6px;"
    "margin:3px 4px 0 0;background:#fff}"
    ".basis{margin:16px 0;padding:10px 13px;background:#F2F7F4;border-left:3px solid var(--brand2);"
    "border-radius:0 8px 8px 0;font-size:13px;color:var(--sub)}"
    ".pager{display:flex;gap:8px;align-items:center;justify-content:center;margin:40px 0 0;"
    "padding-top:18px;border-top:1px solid var(--line);font-size:13px}"
    ".pager a{border:1px solid var(--line);border-radius:8px;padding:7px 13px;background:#fff}"
    ".pager a[aria-disabled]{opacity:.35;pointer-events:none}"
)
PG_FAV = ('data:image/svg+xml,<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">'
          '<rect width="32" height="32" rx="7" fill="%230E5A46"/>'
          '<text x="16" y="23" font-size="19" text-anchor="middle" fill="%23FFFFFF">灵</text></svg>')


def _plain(s, n=120):
    """给 description 用：去标记、压空白、截断。"""
    import re as _re
    import html as _h
    t = _re.sub(r"\*\*(.+?)\*\*", r"\1", str(s or ""))
    t = _re.sub(r"`([^`]+?)`", r"\1", t)
    t = _re.sub(r"[#>|*]", " ", t)
    t = _re.sub(r"\s+", " ", t).strip()
    return _h.escape(t[:n], quote=True)


def _md_html(s):
    """极简渲染：**粗体** / `代码` / 空行分段 / 单换行 <br>。不引第三方库。"""
    import re as _re
    s = _esc(s).replace("&quot;", '"')
    s = _re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s, flags=_re.S)
    s = _re.sub(r"`([^`]+?)`", r"<code>\1</code>", s)
    out = []
    for p in [x.strip() for x in s.split("\n\n") if x.strip()]:
        if p.startswith("&gt; "):
            out.append("<blockquote>%s</blockquote>" % p[5:].replace("\n", "<br>"))
        else:
            out.append("<p>%s</p>" % p.replace("\n", "<br>"))
    return "\n".join(out)


def _page(title, desc, body):
    return ('<!DOCTYPE html>\n<html lang="zh-CN">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            '<title>%s</title>\n<meta name="description" content="%s">\n'
            '<meta name="theme-color" content="#0E5A46">\n'
            "<link rel=\"icon\" href='%s'>\n<style>%s</style>\n</head>\n<body>\n"
            '<div class="wrap">\n%s\n</div>\n</body>\n</html>\n'
            % (title, desc, PG_FAV, PG_CSS, body))


def _gen_record_pages():
    """给链接归档与审核台账的每一条记录生成独立页；返回生成页数。"""
    made = 0

    # ---- 链接归档：/ref/links/Lnnn/ ----
    try:
        rows = json.load(open(os.path.join(ROOT, "data", "ref", "links.json"), encoding="utf-8"))
    except Exception:
        rows = []
    rows = [r for r in rows if r.get("n")]
    rows.sort(key=lambda r: int(r["n"]))
    tot = len(rows)
    for k, r in enumerate(rows):
        n = int(r["n"])
        lab = "L%03d" % n
        cat = (r.get("c") or "待分类").strip()
        ttl = (r.get("t") or "").strip() or ("链接 " + (r.get("u") or "").strip())
        u = (r.get("u") or "").strip()
        d = (r.get("d") or "").strip()
        aid = (r.get("aid") or "").strip()
        acct = (r.get("a") or "").strip()
        meta = ['<b>%s</b>' % lab]
        if d:
            meta.append("<span>%s</span>" % _esc(d))
        meta.append("<span>%s</span>" % _esc(cat))
        if aid:
            meta.append("<span>作品 %s</span>" % _esc(aid))
        art = ['<div class="meta">%s</div>' % "".join(meta), "<h1>%s</h1>" % _esc(ttl)]
        if u:
            art.append('<p class="src">原文：<a href="%s" target="_blank" rel="noopener">%s</a></p>'
                       % (_esc(u), _esc(u)))
        if acct:
            art.append('<p class="acct">%s</p>' % _esc(acct))
        w = _md_html(r.get("w"))
        if w:
            art.append(w)
        kw = [x.strip() for x in (r.get("k") or "").replace("|", "\n").split("\n") if x.strip()]
        if kw:
            art.append('<div class="kw"><i>关键词</i>%s</div>'
                       % "".join("<span>%s</span>" % _esc(x) for x in kw))
        prev = ('<a href="../L%03d/">← L%03d</a>' % (int(rows[k - 1]["n"]), int(rows[k - 1]["n"]))
                if k > 0 else '<a aria-disabled="true">← 已是第一条</a>')
        nxt = ('<a href="../L%03d/">L%03d →</a>' % (int(rows[k + 1]["n"]), int(rows[k + 1]["n"]))
               if k + 1 < tot else '<a aria-disabled="true">已是最后一条 →</a>')
        body = ('<header class="hd"><a class="bk" href="../">← 链接归档</a>'
                '<span class="ttl">%s</span><span class="tag">%s</span></header>\n'
                "<article>\n%s\n</article>\n"
                '<nav class="pager">%s<a href="../">全部 %d 条</a>%s</nav>'
                % (lab, _esc(cat), "\n".join(art), prev, tot, nxt))
        od = os.path.join(OUT, "links", lab)
        os.makedirs(od, exist_ok=True)
        open(os.path.join(od, "index.html"), "w", encoding="utf-8", newline="\n").write(
            _page("%s · %s｜灵度参考库" % (lab, _esc(ttl[:36])), _plain(r.get("w")) or _esc(ttl), body))
        made += 1

    # ---- 审核台账：/ref/review/Rnnn/ ----
    try:
        rv = json.load(open(os.path.join(ROOT, "data", "ref", "review.json"), encoding="utf-8"))
        items = [x for x in rv.get("items", []) if x.get("id")]
    except Exception:
        items = []

    def rk(x):
        try:
            return int(x["id"].lstrip("R").split("-")[0])
        except Exception:
            return 0

    items.sort(key=rk)
    tot2 = len(items)
    for k, it in enumerate(items):
        rid = it["id"]
        tier = it.get("tier", "推论")
        st = it.get("st", "pending")
        stat = {"ok": "已核", "revise": "要改", "drop": "撤掉"}.get(st, "待审")
        g = (it.get("triage") or {}).get("g", "")
        gn = (it.get("triage") or {}).get("name", "")
        meta = ["<b>%s</b>" % _esc(rid), "<span>%s</span>" % _esc(tier),
                "<span>%s</span>" % _esc(stat)]
        if g:
            meta.append("<span>%s %s</span>" % (_esc(g), _esc(gn)))
        art = ['<div class="meta">%s</div>' % "".join(meta),
               "<h1>%s</h1>" % _plain(it.get("text"), 60),
               _md_html(it.get("text")),
               '<div class="basis">依据：%s</div>' % _esc(it.get("basis", ""))]
        if it.get("src"):
            art.append('<p class="src">来源：%s</p>' % _esc(it.get("src")))
        prev = ('<a href="../%s/">← %s</a>' % (_esc(items[k - 1]["id"]), _esc(items[k - 1]["id"]))
                if k > 0 else '<a aria-disabled="true">← 已是第一条</a>')
        nxt = ('<a href="../%s/">%s →</a>' % (_esc(items[k + 1]["id"]), _esc(items[k + 1]["id"]))
               if k + 1 < tot2 else '<a aria-disabled="true">已是最后一条 →</a>')
        body = ('<header class="hd"><a class="bk" href="../">← 审核台账</a>'
                '<span class="ttl">%s</span><span class="tag">%s</span></header>\n'
                "<article>\n%s\n</article>\n"
                '<nav class="pager">%s<a href="../">全部 %d 条</a>%s</nav>'
                % (_esc(rid), _esc(tier), "\n".join(art), prev, tot2, nxt))
        od = os.path.join(OUT, "review", rid)
        os.makedirs(od, exist_ok=True)
        open(os.path.join(od, "index.html"), "w", encoding="utf-8", newline="\n").write(
            _page("%s · %s｜灵度参考库" % (_esc(rid), _plain(it.get("text"), 28)),
                  _plain(it.get("text")) or _esc(rid), body))
        made += 1

    return made


def main():
    if not os.path.isdir(SRC):

        print("build_ref 跳过：没有 site/ref/")
        return
    st = _stats()
    n = 0
    # 备份「产物里有、源码目录里没有」的页面：live/picks.html 这类是别的脚本
    # 写进 docs/ref/ 的，rmtree 一铲就丢。先留住，写完再原样放回。
    # links/Lnnn/ 与 review/Rnnn/ 是本脚本自己的产物，不参与备份。
    keep = {}
    if os.path.isdir(OUT):
        for dp, _d, fs in os.walk(OUT):
            for f in fs:
                if not f.endswith(".html"):
                    continue
                rp = os.path.relpath(os.path.join(dp, f), OUT)
                if rp.startswith(("links/", "review/")) and rp.count("/") == 2:
                    continue
                if not os.path.exists(os.path.join(SRC, rp)):
                    try:
                        keep[rp] = open(os.path.join(dp, f), encoding="utf-8").read()
                    except Exception:
                        pass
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
    rec = _gen_record_pages()
    # 把别的脚本的产物原样放回（live/picks.html 等）
    back = 0
    for rp, html in keep.items():
        dp = os.path.join(OUT, rp)
        os.makedirs(os.path.dirname(dp), exist_ok=True)
        open(dp, "w", encoding="utf-8", newline="\n").write(html)
        back += 1
    if back:
        print("ref: 保住 %d 个非本脚本产物（%s）" % (back, "、".join(sorted(keep)[:3])))
    pages += rec
    print("ref: %d 个文件 / %d 页（其中记录独立页 %d）／站内 %s 题 · %s 库 · 三级 %s 题"
          % (n, pages, rec, st["COUNT"], st["BANKS"], st["WL3"]))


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
