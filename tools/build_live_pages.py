#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""给实时采集台的每一条记录生成独立子网页：/live/i/<id>/

为什么要有这一页：
    列表页一屏只能看 40 条，分享出去的是「整张列表」，指向不了某一条。
    题库站的做法是每个子模块独立网址、无 hash、可直接复制；采集台照此办理，
    每条记录一个真路径 /live/i/<id>/，能单独发、能单独被搜到。

取向（跟列表页一致，不另立一套）：
    - 只记录抓到了什么：标题、来源、发布时间、抓取时间、摘要原文、原文地址。
    - 姿态（事实/观点）是机器粗判，页面上标明「机器粗判」，不冒充结论。
    - 去向字段机器不写；勾选「记下这条」走与列表页同一条 REST 路径写 public.live_picks。

增量：
    页面头部写 <!-- h:<内容哈希> -->，内容没变就跳过不重写。
    1444 条全量重写每 20 分钟一次会把仓库和历史顶爆，所以必须能被重复调用。
    库里已经没有的 id，对应旧目录会被清掉，避免留下指向空记录的死页。

用法：
    python3 tools/build_live_pages.py            # 增量生成 + 清孤儿
    python3 tools/build_live_pages.py --force    # 全量重写
"""
import os
import sys
import json
import html
import hashlib
import shutil
import urllib.request
from datetime import datetime, timezone, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTDIR = os.path.join(ROOT, "docs", "live", "i")
PUB = os.path.join(ROOT, "data", "live", "pub.json")
CST = timezone(timedelta(hours=8))

CSS_REL = "../../../q/ld.css"

# 状态是给人看的，不搬英文原值上页面（列表页同样只给中文）
STATE_CN = {"pending": "待定", "keep": "已记下", "skip": "略过", "done": "已定", "read": "已读"}

STYLE = """
:root{--ink:#16211d;--dim:#5f7169;--line:#dfe6e2;--bg:#fbfcfb;--acc:#0E5A46;--warn:#8a5a12}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.7 -apple-system,"PingFang SC","Microsoft YaHei",sans-serif}
.wrap{max-width:760px;margin:0 auto;padding:18px 16px 60px}
.crumb{font-size:13px;color:var(--dim);margin-bottom:14px}
.crumb a{color:var(--acc);text-decoration:none;border-bottom:1px dotted var(--line)}
h1{font-size:22px;line-height:1.45;margin:0 0 14px}
.tags{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 14px}
.tags i,.tags a{font-style:normal;font-size:12px;padding:2px 8px;border:1px solid var(--line);border-radius:99px;color:var(--dim);text-decoration:none}
.tags i.k,.tags a.k{color:var(--acc);border-color:#bcd8cd}
table.meta{width:100%;border-collapse:collapse;font-size:13.5px;margin:0 0 18px}
table.meta th{text-align:left;width:88px;color:var(--dim);font-weight:400;padding:5px 8px 5px 0;white-space:nowrap;vertical-align:top}
table.meta td{padding:5px 0;word-break:break-all}
.gist{background:#fff;border:1px solid var(--line);border-left:3px solid var(--acc);border-radius:6px;padding:14px 16px;margin:0 0 18px;white-space:pre-wrap}
.gist .lb{display:block;font-size:12px;color:var(--dim);margin-bottom:8px}
.act{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin:0 0 22px}
.btn{display:inline-flex;align-items:center;gap:6px;padding:9px 18px;border:1px solid var(--acc);border-radius:8px;background:var(--acc);color:#fff;font-size:14px;cursor:pointer;text-decoration:none}
.btn.ghost{background:transparent;color:var(--acc)}
.btn[disabled]{opacity:.55;cursor:default}
.st{font-size:13px;color:var(--dim)}
.st.ok{color:var(--acc)}
nav.pn{display:flex;flex-direction:column;gap:8px;border-top:1px solid var(--line);padding-top:16px;margin:26px 0 0;font-size:14px}
nav.pn a{color:var(--acc);text-decoration:none;display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
nav.pn .pv::before{content:"← 上一条： "}
nav.pn .nx{text-align:right}

.note{font-size:13px;color:var(--dim);border-top:1px dashed var(--line);margin-top:26px;padding-top:14px}
"""

TMPL = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<!-- h:%(hash)s · 由 tools/build_live_pages.py 生成，勿手改 -->
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>%(title)s · 实时采集台</title>
<meta name="description" content="%(desc)s">
<meta name="robots" content="index,follow">
<link rel="canonical" href="%(canon)s">
<link rel="stylesheet" href="%(css)s">
<style>%(style)s</style>
</head>
<body>
<div class="wrap">
<div class="crumb"><a href="../../../">灵度工坊</a> · <a href="../../">← 实时采集台</a> · 记录 %(id)s</div>
<h1>%(title)s</h1>
<div class="tags"><a class="k" href="../../s/%(srcid)s/">%(src)s</a><i>%(stance)s · 机器粗判</i><i>%(state)s</i></div>
<table class="meta">
<tr><th>发布时间</th><td>%(at)s</td></tr>
<tr><th>抓取时间</th><td>%(gat)s · <a href="../../d/%(day)s/" style="color:var(--acc);text-decoration:none;border-bottom:1px dotted var(--line)">当天全部</a></td></tr>
<tr><th>原文地址</th><td><a href="%(url)s" target="_blank" rel="noopener">%(urlshow)s ↗</a></td></tr>
</table>
<div class="gist"><span class="lb">摘要原文（照录，未经核验）</span>%(gist)s</div>
<div class="act">
<button class="btn" id="pk" type="button">记下这条</button>
<span class="st" id="st">%(st_init)s</span>
</div>
<nav class="pn">
%(prev)s
%(next)s
</nav>
<div class="note">照录未核验，姿态为机器粗判。回 <a href="../../">采集台</a> 或 <a href="../../all.html">全部记录</a>。</div>
</div>
<script>
(function(){
  var ID = %(idjson)s;
  var SUP = %(sup)s;
  var KEY = %(key)s;
  var ON = !!(SUP && KEY);
  var btn = document.getElementById('pk'), st = document.getElementById('st');
  function dev(){
    // 必须与列表页同一个键（ld.live.dev）：两页各用一套设备号，勾选就分成两拨人，
    // 清单永远凑不齐。这里曾写成 'ldev'，是「我记下的」只显示一半的直接原因。
    var d = localStorage.getItem('ld.live.dev');
    if (!d){ d = 'w' + Math.random().toString(36).slice(2, 12); localStorage.setItem('ld.live.dev', d); }
    return d;
  }
  if (!ON){ btn.disabled = true; st.textContent = '未接库 · 勾选不可用'; return; }
  st.textContent = '记一下，换设备也在';
  // 回填：这条以前记过就显示「已记下」，否则刷新一次就忘了自己勾过
  fetch(SUP + '/rest/v1/rpc/live_my_picks_full', {
    method: 'POST',
    headers: {'apikey': KEY, 'Authorization': 'Bearer ' + KEY, 'Content-Type': 'application/json'},
    body: JSON.stringify({p_device: dev()})
  }).then(function(r){ return r.ok ? r.json() : null; }).then(function(rows){
    if (!Array.isArray(rows)) return;
    for (var i = 0; i < rows.length; i++){
      if (rows[i] && rows[i].item_id === ID){
        btn.textContent = '已记下'; st.textContent = '这条已经在你的清单里'; st.className = 'st ok';
        return;
      }
    }
  }).catch(function(){});
  btn.addEventListener('click', function(){
    btn.disabled = true; st.textContent = '正在写入…';
    fetch(SUP + '/rest/v1/live_picks', {
      method: 'POST',
      headers: {'apikey': KEY, 'Authorization': 'Bearer ' + KEY, 'Content-Type': 'application/json', 'Prefer': 'return=minimal'},
      body: JSON.stringify([{item_id: ID, action: 'keep', device: dev()}])
    }).then(function(r){
      if (r.ok || r.status === 409){ st.textContent = '已记下 · 在「我记下的清单」里能看到'; st.className = 'st ok'; btn.textContent = '已记下'; }
      else { return r.text().then(function(t){ throw new Error(r.status + ' ' + t.slice(0, 120)); }); }
    }).catch(function(e){ st.textContent = '没写进去：' + e.message; st.className = 'st'; btn.disabled = false; });
  });
})();
</script>
</body>
</html>
"""


def esc(s):
    return html.escape(str(s or ""), quote=True)


def iso_cn(s):
    """ISO 时间串转成 12-30 19:36（本地 CST）。"""
    if not s:
        return ""
    try:
        d = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
        if d.tzinfo is None:
            d = d.replace(tzinfo=timezone.utc)
        return d.astimezone(CST).strftime("%Y-%m-%d %H:%M")
    except Exception:
        return str(s)[:19].replace("T", " ")


def iso_key(s):
    if not s:
        return ""
    try:
        d = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
        if d.tzinfo is None:
            d = d.replace(tzinfo=timezone.utc)
        return d.isoformat()
    except Exception:
        return str(s)


def fetch_all():
    """全量读统一大库 public.live_items（按抓取时间倒序）。没有密钥就退回同轮导出文件。"""
    env = {}
    try:
        with open(os.path.join(ROOT, "data", "live", "db.json"), encoding="utf-8") as f:
            env = json.load(f)
    except Exception:
        env = {}
    base = (env.get("url") or os.environ.get("SUPABASE_URL") or "").rstrip("/")
    key = env.get("key") or os.environ.get("SUPABASE_SERVICE_KEY") or os.environ.get("SUPABASE_KEY") or ""
    if base and key:
        rows, page, step = [], 0, 1000
        while True:
            q = (base + "/rest/v1/live_items?select=id,src,src_name,title,url,published_at,"
                 "captured_at,gist,stance,state&order=captured_at.desc&limit=%d&offset=%d" % (step, page * step))
            req = urllib.request.Request(q, headers={"apikey": key, "Authorization": "Bearer " + key,
                                                     "Prefer": "count=exact"})
            with urllib.request.urlopen(req, timeout=60) as r:
                got = json.load(r)
                cr = r.headers.get("Content-Range") or ""
            try:
                total = int(cr.split("/")[-1])
            except Exception:
                total = 0
            rows.extend(got)
            if len(got) < step:
                break
            page += 1
        return rows, "统一大库 live_items", total
    p = os.path.join(ROOT, "data", "live", "from_db.json")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            doc = json.load(f)
        items = doc.get("items") or []
        return items, "同轮导出文件 from_db.json", 0
    return [], "无数据源", 0


def page_head_hash(body):
    """从已有页面读 <!-- h:xxx --> 标记。"""
    try:
        with open(body, encoding="utf-8") as f:
            head = f.read(400)
    except Exception:
        return None
    i = head.find("<!-- h:")
    j = head.find("·", i)
    if i < 0 or j < 0:
        return None
    return head[i + 7:j].strip()


ALL_TMPL = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<!-- h:%(hash)s · 由 tools/build_live_pages.py 生成，勿手改 -->
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>全部记录 · %(n)d 条 · 实时采集台</title>
<meta name="description" content="实时采集台全部 %(n)d 条记录的索引，每条一个独立地址。">
<link rel="stylesheet" href="../q/ld.css">
<style>
body{margin:0;background:#fbfcfb;color:#16211d;font:16px/1.65 -apple-system,"PingFang SC","Microsoft YaHei",sans-serif}
.wrap{max-width:820px;margin:0 auto;padding:18px 16px 60px}
h1{font-size:22px;margin:0 0 8px}
.sub{font-size:13px;color:#5f7169;margin:0 0 18px}
.sub a{color:#0E5A46;text-decoration:none;border-bottom:1px dotted #dfe6e2}
h3{font-size:14px;margin:22px 0 8px;color:#5f7169;font-weight:600;border-bottom:1px solid #dfe6e2;padding-bottom:6px}
h3 span{font-weight:400;color:#8a9a93;margin-left:6px}
ol.al{margin:0;padding-left:20px}
ol.al li{margin:5px 0;font-size:14.5px}
ol.al li a{color:#16211d;text-decoration:none;border-bottom:1px solid transparent}
ol.al li a:hover{border-bottom-color:#bcd8cd}
ol.al li i{font-style:normal;color:#8a9a93;font-size:12.5px;margin-left:8px}
.note{font-size:13px;color:#5f7169;border-top:1px dashed #dfe6e2;margin-top:28px;padding-top:14px}
</style>
</head>
<body>
<div class="wrap">
<h1>全部记录 · %(n)d 条</h1>
<p class="sub"><a href="./">← 回采集台</a> · <a href="../">灵度工坊</a> · <a href="s/">按来源</a> · <a href="d/">按日期</a> · 每条一个独立地址，点标题进它自己的页；按抓取日分组，新的在上。</p>
%(body)s
<div class="note">这一页只做导航：只列标题与来源，摘要与原文在各条自己的页上。索引随每次构建重算，条目增减会自动反映。</div>
</div>
</body>
</html>
"""


def write_all(rows):
    """全量索引 all.html：列表页只印发 40 条，这页负责「找得到全部」。
    只放标题与来源，不放摘要——1400+ 条一旦带摘要会涨到几百 KB，反而违背了首屏瘦身的初衷。"""
    out = os.path.join(ROOT, "docs", "live", "all.html")
    by_day = {}
    order = []
    for d in rows:
        day = iso_cn(d.get("captured_at"))[:10] or "未标注日期"
        if day not in by_day:
            by_day[day] = []
            order.append(day)
        by_day[day].append(d)
    parts = []
    for day in order:
        ds = by_day[day]
        parts.append('<h3>%s <span>%d 条</span></h3><ol class="al">' % (esc(day), len(ds)))
        for d in ds:
            parts.append('<li><a href="i/%s/">%s</a><i>%s</i></li>' % (
                esc(d["id"]), esc(d.get("title") or "(无标题)"), esc(d.get("src_name") or d.get("src") or "")))
        parts.append("</ol>")
    body = "".join(parts)
    h = hashlib.sha1(body.encode("utf-8")).hexdigest()[:12]
    txt = ALL_TMPL % {"hash": h, "n": len(rows), "body": body}
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="\n") as fp:
        fp.write(txt)
    return out, len(txt)



TAXO_HEAD = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<!-- h:__HASH__ · 由 tools/build_live_pages.py 生成，勿手改 -->
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>__TITLE__ · 实时采集台</title>
<meta name="description" content="__DESC__">
<meta name="robots" content="index,follow">
<link rel="canonical" href="__CANON__">
<style>
body{margin:0;background:#fbfcfb;color:#16211d;font:16px/1.65 -apple-system,"PingFang SC","Microsoft YaHei",sans-serif}
.wrap{max-width:820px;margin:0 auto;padding:18px 16px 60px}
.crumb{font-size:13px;color:#5f7169;margin-bottom:14px}
.crumb a{color:#0E5A46;text-decoration:none;border-bottom:1px dotted #dfe6e2}
h1{font-size:21px;margin:0 0 8px}
.sub{font-size:13px;color:#5f7169;margin:0 0 18px}
ol.al{margin:0;padding-left:20px}
ol.al li{margin:6px 0;font-size:14.5px}
ol.al li a{color:#16211d;text-decoration:none;border-bottom:1px solid transparent}
ol.al li a:hover{border-bottom-color:#bcd8cd}
ol.al li i{font-style:normal;color:#8a9a93;font-size:12.5px;margin-left:8px}
.bycls{font-size:13px;color:#5f7169;margin:22px 0 0;border-top:1px dashed #dfe6e2;padding-top:14px;line-height:2.2}
.bycls a{color:#0E5A46;text-decoration:none;border-bottom:1px dotted #dfe6e2;margin-right:12px;white-space:nowrap;display:inline-block}
</style>
</head>
<body>
<div class="wrap">
<div class="crumb"><a href="__RELROOT__">灵度工坊</a> · <a href="__RELLIVE__">← 实时采集台</a> · <a href="__RELLIVE__all.html">全部记录</a></div>
<h1>__TITLE__</h1>
<p class="sub">__SUB__</p>
<ol class="al">__ITEMS__</ol>
<div class="bycls">__NAV__</div>
</div>
</body>
</html>
"""


def _taxo_page(kind, key, title, sub, ds, canon):
    items = "".join(
        '<li><a href="../../i/%s/">%s</a><i>%s</i></li>' % (
            esc(d["id"]), esc(d.get("title") or "(无标题)"), esc(iso_cn(d.get("captured_at"))[5:]))
        for d in ds)
    body = (TAXO_HEAD.replace("__TITLE__", esc(title)).replace("__SUB__", esc(sub))
            .replace("__ITEMS__", items).replace("__CANON__", canon)
            .replace("__RELCSS__", "../../../").replace("__RELLIVE__", "../../")
            .replace("__RELROOT__", "../../../"))
    h = hashlib.sha1(body.encode("utf-8")).hexdigest()[:12]
    body = body.replace("__HASH__", h)
    d_dir = os.path.join(OUTDIR, "..", kind, key)
    os.makedirs(d_dir, exist_ok=True)
    fp = os.path.join(d_dir, "index.html")
    if not os.environ.get("FORCE_TAXO") and os.path.exists(fp) and page_head_hash(fp) == h:
        return 0
    with open(fp, "w", encoding="utf-8", newline="\n") as f:
        f.write(body)
    return 1


def write_taxonomy(rows):
    """按来源 / 按抓取日各出一套独立归档页：/live/s/<src>/ 与 /live/d/<YYYY-MM-DD>/

    给每条记录一个地址只是第一步；第二步是「从哪走进去」。来源和日期是这两个最自然的入口，
    没有它们，1400+ 条只能靠人逐个碰 id。"""
    base = "https://medianigray.github.io/lingdu/live"
    srcs, days = {}, {}
    order_s, order_d = [], []
    for d in rows:
        sk = str(d.get("src") or "unknown")
        dk = iso_cn(d.get("captured_at"))[:10] or "unknown"
        if sk not in srcs:
            srcs[sk] = {"name": d.get("src_name") or sk, "items": []}
            order_s.append(sk)
        srcs[sk]["items"].append(d)
        if dk not in days:
            days[dk] = []
            order_d.append(dk)
        days[dk].append(d)
    n = 0
    links_s = "".join('<a href="../s/%s/">%s %d</a>' % (esc(k), esc(srcs[k]["name"]), len(srcs[k]["items"]))
                      for k in sorted(order_s, key=lambda x: -len(srcs[x]["items"])))
    links_d = "".join('<a href="../d/%s/">%s %d</a>' % (esc(k), esc(k), len(days[k])) for k in order_d)
    for k in order_s:
        v = srcs[k]
        n += _taxo_page("s", k, v["name"], "这个来源一共 %d 条，新的在上。" % len(v["items"]), v["items"],
                        "%s/s/%s/" % (base, k))
    for k in order_d:
        n += _taxo_page("d", k, "%s · %d 条" % (k, len(days[k])), "这一天抓到的全部条目。", days[k],
                        "%s/d/%s/" % (base, k))
    # 入口页：/live/s/ 与 /live/d/ 各给一张总表，避免只有猜对 key 才进得去
    for kind, title, links in (("s", "按来源", links_s), ("d", "按日期", links_d)):
        d_dir = os.path.join(OUTDIR, "..", kind)
        os.makedirs(d_dir, exist_ok=True)
        body = TAXO_HEAD.replace("__TITLE__", title).replace("__SUB__", "点一个进去看这个分类下的全部条目。").replace(
            "__ITEMS__", "").replace("__CANON__", "%s/%s/" % (base, kind)).replace(
            "__NAV__", links).replace("__RELCSS__", "../../").replace("__RELLIVE__", "../").replace(
            "__RELROOT__", "../../")
        h = hashlib.sha1(body.encode("utf-8")).hexdigest()[:12]
        with open(os.path.join(d_dir, "index.html"), "w", encoding="utf-8", newline="\n") as f:
            f.write(body.replace("__HASH__", h))
        n += 1
    return n, len(order_s), len(order_d)


def write_sitemap(rows):
    """把每条记录的规范地址登记进 sitemap.xml，独立页才有机会被搜索引擎发现。
    放在 /lingdu/sitemap.xml —— 子目录下的 robots.txt 爬虫不读（只读域名根），所以不放 robots。"""
    base = "https://medianigray.github.io/lingdu"
    urls = [("/live/", ""), ("/live/all.html", ""), ("/live/picks.html", ""), ("/live/how.html", ""),
            ("/live/s/", ""), ("/live/d/", "")]
    for d in rows:
        urls.append(("/live/i/%s/" % d["id"], iso_cn(d.get("captured_at"))[:10]))
    seen = set()
    for k in sorted({str(d.get("src") or "unknown") for d in rows}):
        if k not in seen:
            urls.append(("/live/s/%s/" % k, ""))
            seen.add(k)
    for k in [iso_cn(d.get("captured_at"))[:10] for d in rows]:
        if k and k not in seen:
            urls.append(("/live/d/%s/" % k, ""))
            seen.add(k)
    parts = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    seen2 = set()
    for path, lm in urls:
        loc = base + path
        if loc in seen2:
            continue
        seen2.add(loc)
        parts.append("<url><loc>%s</loc>%s</url>" % (
            loc, "<lastmod>%s</lastmod>" % lm if lm else ""))
    parts.append("</urlset>")
    out = os.path.join(ROOT, "docs", "sitemap.xml")
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(parts) + "\n")
    return out, len(seen2)


def main():
    force = "--force" in sys.argv
    rows, srcmode, db_total = fetch_all()
    if not rows:
        raise SystemExit("没有拿到任何记录，先跑 tools/live_collect.py 或检查密钥")
    rows = [d for d in rows if d.get("id")]
    print("取数：%s（%d 条）" % (srcmode, len(rows)))

    pub = {}
    try:
        with open(PUB, encoding="utf-8") as f:
            p = json.load(f)
        if p.get("url") and p.get("anon"):
            pub = {"url": p["url"].rstrip("/"), "anon": p["anon"]}
    except Exception:
        pub = {}

    made = skipped = 0
    keep = set()
    for idx, d in enumerate(rows):
        rid = str(d["id"])
        keep.add(rid)
        title = d.get("title") or "(无标题)"
        gist = d.get("gist") or ""
        state = d.get("state") or "pending"
        # 哈希要跟着「页面上真正显示的东西」走：文本用中文值、并带模板版本号，
        # 否则改了显示（比如 pending→待定）或改了模板，已有页会因为哈希没变而被跳过，改不生效。
        payload_key = "|".join(["tpl7", title, gist, STATE_CN.get(state, state),
                                 d.get("stance") or "", d.get("url") or ""])
        h = hashlib.sha1(payload_key.encode("utf-8")).hexdigest()[:12]

        d_dir = os.path.join(OUTDIR, rid)
        d_file = os.path.join(d_dir, "index.html")
        if not force and os.path.exists(d_file) and page_head_hash(d_file) == h:
            skipped += 1
            continue

        prev_html = next_html = ""
        if idx > 0:
            p0 = rows[idx - 1]
            prev_html = '<a class="pv" href="../%s/">%s</a>' % (esc(p0["id"]), esc((p0.get("title") or "")[:26]))
        if idx < len(rows) - 1:
            n0 = rows[idx + 1]
            next_html = '<a class="nx" href="../%s/">%s →</a>' % (esc(n0["id"]), esc((n0.get("title") or "")[:26]))

        url = d.get("url") or ""
        desc = (gist or title).replace("\n", " ")[:150]
        body = TMPL % {
            "hash": h,
            "title": esc(title),
            "desc": esc(desc),
            "css": CSS_REL,
            "style": STYLE,
            "id": esc(rid),
            "idjson": json.dumps(rid),
            "src": esc(d.get("src_name") or d.get("src") or ""),
            "srcid": esc(d.get("src") or "unknown"),
            "day": esc(iso_cn(d.get("captured_at"))[:10] or "unknown"),
            "canon": "https://medianigray.github.io/lingdu/live/i/%s/" % rid,
            "stance": esc(d.get("stance") or "事实"),
            "state": esc(STATE_CN.get(state, state)),
            "at": esc(iso_cn(d.get("published_at")) or "未标注"),
            "gat": esc(iso_cn(d.get("captured_at"))),
            "url": esc(url),
            "urlshow": esc(url.replace("https://", "").replace("http://", "")[:80]) if url else "（无）",
            "gist": esc(gist) if gist else "（这条没有抓到摘要，点下面的原文看）",
            "st_init": "记一下，换设备也在" if pub else "未接库",
            "prev": prev_html,
            "next": next_html,
            "sup": json.dumps(pub.get("url", "")),
            "key": json.dumps(pub.get("anon", "")),
        }
        os.makedirs(d_dir, exist_ok=True)
        with open(d_file, "w", encoding="utf-8", newline="\n") as fp:
            fp.write(body)
        made += 1

    # 库里已经没有的 id，对应旧页清掉，避免留下指向空记录的死页
    gone = 0
    purge_ok = bool(db_total) and len(rows) >= db_total
    if os.path.isdir(OUTDIR) and not purge_ok:
        print("⚠ 未清孤儿：拿到 %d 条，库内标记 %d 条。数据没读全时删页会把好页误删，先停。" % (
            len(rows), db_total))
    if os.path.isdir(OUTDIR) and purge_ok:
        for name in os.listdir(OUTDIR):
            full = os.path.join(OUTDIR, name)
            if os.path.isdir(full) and name not in keep:
                shutil.rmtree(full, ignore_errors=True)
                gone += 1

    print("写好 %d 页，跳过 %d 页（内容未变），清掉孤儿 %d 个" % (made, skipped, gone))
    print("地址形态：/live/i/<记录编号>/ （共 %d 条）" % len(keep))

    tn, ns, nd = write_taxonomy(rows)
    print("分类归档页：来源 %d 个、日期 %d 个（本轮新写/更新 %d 页）" % (ns, nd, tn))

    ap, asize = write_all(rows)
    print("全量索引 %s（%d 字节，%d 条）" % (os.path.relpath(ap, ROOT), asize, len(rows)))

    sm, sn = write_sitemap(rows)
    print("sitemap %s（%d 条 URL）" % (os.path.relpath(sm, ROOT), sn))


if __name__ == "__main__":
    main()
