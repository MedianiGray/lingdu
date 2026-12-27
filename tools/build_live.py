#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 data/live/feed.json 渲染成 site/ref/live/index.html，同时直出 docs/ref/live/index.html。

页面只呈现 feed.json 里已有的东西，不在这里补任何判断：
  · 事实项：标题、来源、时间、摘要 —— 照 feed.json 原样出，页面上不重写；
  · 去向项：k 为空就显示「待定」，不替本人填。
"""

import html
import json
import os
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FEED = os.path.join(ROOT, "data", "live", "feed.json")
OUT = os.path.join(ROOT, "site", "ref", "live", "index.html")
SHIP = os.path.join(ROOT, "docs", "ref", "live", "index.html")

CSS = """
.tools button{border:1px solid var(--line);background:var(--card);border-radius:8px;padding:5px 10px;
  font:inherit;font-size:12px;color:var(--dim);cursor:pointer}
.meta-bar{display:flex;flex-wrap:wrap;gap:8px;margin:14px 0 6px;font-size:12px;color:var(--dim)}
.meta-bar span{border:1px solid var(--line);border-radius:999px;padding:3px 10px;background:var(--card);
  font-family:ui-monospace,Consolas,monospace}
.meta-bar span b{color:var(--fg);font-weight:600}
.srcs{width:100%;border-collapse:collapse;margin:14px 0 8px;font-size:12.5px;table-layout:fixed}
.srcs col.c1{width:29%}.srcs col.c2{width:15%}.srcs col.c3{width:11%}.srcs col.c4{width:45%}
.srcs th,.srcs td{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left}
.srcs th{color:var(--dim);font-weight:500;font-size:11.5px;letter-spacing:.04em}
.srcs .ok{color:#0E5A46}.srcs .fail{color:#A33B2E}.srcs .empty{color:#A9761F}
.filters{display:flex;flex-wrap:wrap;gap:6px;margin:16px 0 10px}
.filters button{border:1px solid var(--line);background:var(--card);border-radius:999px;padding:5px 12px;
  font:inherit;font-size:12.5px;color:var(--dim);cursor:pointer}
.filters button.on{border-color:var(--mark,#0E5A46);color:var(--mark,#0E5A46);background:rgba(14,90,70,.06)}
ul.live{list-style:none;padding:0;margin:0}
ul.live li{border-bottom:1px solid var(--line);padding:13px 2px}
ul.live li[hidden]{display:none}
ul.live .lt{font-size:15.5px;line-height:1.6;color:var(--fg)}
ul.live .lt a{color:var(--fg)}
ul.live .lt a:hover{color:var(--accent)}
ul.live .lm{margin-top:5px;font-size:11.5px;color:var(--dim);font-family:ui-monospace,Consolas,monospace;
  display:flex;gap:10px;flex-wrap:wrap}
ul.live .lm i{font-style:normal}
ul.live .lw{margin-top:6px;font-size:13px;line-height:1.75;color:var(--dim)}
ul.live .lk{margin-top:5px;font-size:11.5px;color:#A9761F}
.emptybox{border:1px dashed var(--line);border-radius:10px;padding:16px;margin:16px 0;
  font-size:13px;color:var(--dim);line-height:1.9}
.runbar{border:1px solid var(--line);border-radius:10px;padding:11px 14px;margin:12px 0 4px;
  font-size:12.5px;line-height:1.85;background:var(--card);color:var(--dim)}
.runbar b{color:var(--fg);font-weight:600}
.runbar code{font-family:ui-monospace,Consolas,monospace;font-size:11.5px}
.runbar.warn{border-color:#D8B4A6;background:#FBF3EF;color:#7A2C1B}
.runbar.warn b{color:#7A2C1B}
.runbar.ok{border-color:#6FAF8E;background:#F1F8F4;color:#0A4B36}
.runbar.ok b{color:#0A4B36}
/* 未读：只记在本机浏览器，每次进来先告诉你「比上次多了什么」 */
.newbar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:10px 0 2px;padding:10px 14px;
  border:1px solid #6FAF8E;border-radius:10px;background:#F1F8F4;color:#0A4B36;font-size:12.5px;line-height:1.7}
.newbar b{font-weight:600;font-size:14px}
.newbar button{margin-left:auto;border:1px solid #6FAF8E;background:#fff;color:#0A4B36;border-radius:8px;
  padding:4px 11px;font:inherit;font-size:12px;cursor:pointer}
.newbar.quiet{border-color:var(--line);background:var(--card);color:var(--dim)}
.newbar.quiet button{border-color:var(--line);color:var(--dim);background:transparent}
ul.live li.isnew{box-shadow:inset 3px 0 0 #0E5A46;padding-left:11px;
  background:linear-gradient(90deg,rgba(14,90,70,.055),transparent 46%)}
ul.live li.isnew .lt::after{content:"新";display:inline-block;margin-left:7px;padding:1px 6px;
  border-radius:999px;background:#0E5A46;color:#fff;font-size:10px;line-height:1.5;vertical-align:2px;
  font-family:-apple-system,sans-serif}
"""


def e(s):
    return html.escape(str(s or ""), quote=True)


def fmt_at(s):
    if not s:
        return "时间未标"
    t = s.replace("Z", "+00:00")
    try:
        d = datetime.fromisoformat(t)
        # 站点读者都在北京时间：带时区的一律换算过来再显示，免得 runner 用 UTC 写、页面照着印
        if d.tzinfo is not None:
            d = d.astimezone(timezone(timedelta(hours=8)))
        if (d.hour, d.minute) == (0, 0):
            return d.strftime("%m-%d")
        return d.strftime("%m-%d %H:%M")
    except Exception:
        return s[:16].replace("T", " ")


def load_run():
    p = os.path.join(ROOT, "data", "live", "run.json")
    if not os.path.exists(p):
        return None
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return {"_bad": True}


def db_text(db):
    """入库这件事只有三种可信说法：写进去了几条 / 没配库 / 写失败。不许含糊。"""
    st = (db or {}).get("state") or "not-run"
    if st == "ok":
        return "已入库 %d 条" % db.get("written", 0)
    if st == "skipped":
        return "未接库（没配 SUPABASE_URL / SUPABASE_SERVICE_KEY）"
    if st == "fail":
        return "写库失败：%s" % (db.get("detail") or "")
    return "没跑"


def runbar_html(run):
    if run is None:
        return ('<div class="runbar warn">还没有运行记录：这一页是构建时读 <code>data/live/feed.json</code> 生成的，'
                '<b>「定时任务有没有跑过」在这里证明不了</b>。等 Actions 跑一轮，或本地跑一次 '
                '<code>python3 tools/live_runlog.py</code>，这块才会变成真实运行证据。</div>')
    if run.get("_bad"):
        return '<div class="runbar warn">运行记录 <code>data/live/run.json</code> 解析失败，这一块按「没有证据」处理。</div>'
    c = run.get("collected") or {}
    db = run.get("db") or {}
    when = fmt_at(run.get("at", ""))
    link = ('<a href="%s" target="_blank" rel="noopener">run</a>' % e(run.get("run_url"))) if run.get("run_url") else ""
    if run.get("scheduled"):
        return ('<div class="runbar ok">最近一次<b>定时</b>运行 <b>%s</b> %s · 源 %d 正常 %d 异常 · '
                '入库 <b>%s</b>。这条是 Actions 的 schedule 触发，不是本机手动跑的。</div>') % (
            e(when), link, c.get("sources_ok", 0), c.get("sources_bad", 0), e(db_text(db)))
    trig = e(run.get("trigger") or "local")
    return ('<div class="runbar warn">最近一次运行是 <b>%s</b> %s（触发方式 %s，<b>不是定时任务</b>）：'
            '这一轮不是 cron 跑出来的，<b>别当成「定时抓取」</b>。源 %d 正常 %d 异常 · 入库 <b>%s</b>。'
            '等 cron 跑过一轮，这里会换成 schedule 的那一条。</div>') % (
        e(when), link, trig, c.get("sources_ok", 0), c.get("sources_bad", 0), e(db_text(db)))


def main():
    if not os.path.exists(FEED):
        raise SystemExit("缺少 data/live/feed.json，先跑 python3 tools/live_collect.py")
    f = json.load(open(FEED, encoding="utf-8"))
    items = f.get("items", [])
    srcs = f.get("sources", [])
    built = fmt_at(f.get("built", ""))
    bad = [s for s in srcs if s.get("st") not in ("ok",)] 

    rows = []
    for it in items:
        k = it.get("k") or []
        if k:
            kk = "、".join(e(x) for x in k)
            kline = '<div class="lk">去向：%s</div>' % kk
        else:
            kline = '<div class="lk">去向：待定（本人定，机器不代签）</div>'
        w = it.get("w") or ""
        rows.append(
            '<li data-s="%s" data-at="%s"><div class="lt"><a href="%s" target="_blank" rel="noopener">%s</a></div>'
            '<div class="lm"><i>%s</i><i>%s</i><i>%s</i></div>%s%s</li>' % (
                e(it.get("s")), e(it.get("at") or ""), e(it.get("u")), e(it.get("t")), e(it.get("a")),
                fmt_at(it.get("at")), e(it.get("lv") or "事实"),
                ('<div class="lw">%s</div>' % e(w)) if w else "", kline))

    src_rows = []
    for s in srcs:
        src_rows.append(
            '<tr><td>%s</td><td class="%s">%s</td><td>%s</td><td>%s</td></tr>' % (
                e(s.get("name")), e(s.get("st")), e(s.get("st")),
                s.get("n", 0), e(s.get("err") or "—")))

    src_btns = ['<button class="on" data-f="">全部 %d</button>' % len(items)]
    for s in srcs:
        n = sum(1 for i in items if i.get("s") == s.get("id"))
        src_btns.append('<button data-f="%s">%s %d</button>' % (e(s.get("id")), e(s.get("name")), n))

    warn = ""
    if bad:
        warn = ('<div class="emptybox">这一轮有 <b>%d</b> 个源没抓到条目：%s。'
                '源状态在下表里逐条记着，没抓到就是没抓到，不当成抓到。</div>') % (
            len(bad), "、".join(e(s.get("name")) + "（" + e(s.get("err") or s.get("st")) + "）" for s in bad))

    body = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>实时采集台 · 只收不判 · 灵度工坊</title>
<meta name="description" content="灵度工坊实时采集台：按小时定时抓取公开源，只记事实（标题、来源、时间、摘要），去向留给人定。">
<link rel="icon" href='data:image/svg+xml,<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="6" fill="%%230E5A46"/><text x="16" y="23" font-size="20" font-family="sans-serif" fill="%%23FFFFFF" text-anchor="middle">采</text></svg>'>
<link rel="stylesheet" href="../../q/ld.css">
<style>%s</style>
</head>
<body>
<div class="top"><div class="top-in"><a class="back" href="../../ref/">参考库</a><div class="vt">实时采集台<small>定时抓 · 只收不判</small></div>
<div class="tools"><button data-fs="-">A-</button><button data-fs="+">A+</button><button data-theme-toggle>夜间</button></div></div></div>
<main>
<h1>实时采集台</h1>
<p>这一页只做第一步：<b>收</b>。按小时抓几个公开源，把标题、来源、时间、摘要照录取回，一条不改、一句不评。去向（形式可借 / 做法可借 / 题材只看不跟）空着，等本人定，机器不代签。顶上那条是你的未读账：比上次多了几条、亮「新」的是哪几条，只记在你本机浏览器，不上传、不跨设备。</p>
<div class="meta-bar"><span>数据生成 <b>%s</b></span><span>库内 <b>%d</b> 条</span><span>本轮新增 <b>%d</b> 条</span><span>源 <b>%d</b> 个</span></div>
<div class="newbar" id="newbar" hidden></div>
%s
%s
<h3>源状态</h3>
<table class="srcs"><colgroup><col class="c1"><col class="c2"><col class="c3"><col class="c4"></colgroup><thead><tr><th>源</th><th>状态</th><th>条数</th><th>说明</th></tr></thead><tbody>%s</tbody></table>
<h3>条目</h3>
<div class="filters">%s</div>
<ul class="live">%s</ul>
<div class="emptybox">这些条目只是被抓回来的公开信息，<b>没有经过核验，也没有写去向</b>。要用请自己回源核对；判断归判断，事实归事实。采集规则写在 <a href="../notes/">处理规则页 · 交接作业单</a>，这一块怎么配、怎么验写在 <a href="how.html">采集台怎么配、怎么验</a>，采集器是仓库里的 <code>tools/live_collect.py</code>，源清单是 <code>data/live/sources.json</code>。入库走 <code>tools/live_to_db.py</code>，表结构见 <code>data/live/schema.sql</code>（<code>public.live_items</code>）：只写「收」到的字段，<code>state</code> 从 <code>pending</code> 起，去向字段机器不写；没配密钥就不写库，上面那块会如实标「未接库」而不是装作写进去了。</div>
</main>
<footer>灵度工坊 · 实时采集台 · 静态页、无追踪、无第三方脚本</footer>
<script src="../../ref/motion-kit.js"></script>
<script>
(function(){
  var list = document.querySelectorAll('ul.live li');
  var btns = document.querySelectorAll('.filters button');
  for (var i=0;i<btns.length;i++) btns[i].addEventListener('click', function(){
    for (var j=0;j<btns.length;j++) btns[j].classList.remove('on');
    this.classList.add('on');
    var f = this.getAttribute('data-f');
    for (var k=0;k<list.length;k++) list[k].hidden = !!f && list[k].getAttribute('data-s') !== f;
  });
  /* 未读账：上次点「标为已读」的时刻记在本机，此后抓到的都算新。
   * 只读页面里已渲染的 data-at，不发请求、不上传、不跨设备。 */
  var KEY = 'ld.live.seen';
  var bar = document.getElementById('newbar');
  var lis = [].slice.call(document.querySelectorAll('ul.live li'));
  function fmt(ms){ var d = new Date(ms), p = function(n){ return (n<10?'0':'')+n; };
    return (d.getMonth()+1)+'-'+p(d.getDate())+' '+p(d.getHours())+':'+p(d.getMinutes()); }
  var last = 0;
  try { last = parseInt(localStorage.getItem(KEY) || '0', 10) || 0; } catch(e){ last = 0; }
  var fresh = 0;
  if (last > 0){
    for (var m=0;m<lis.length;m++){
      var ts = Date.parse(lis[m].getAttribute('data-at') || '');
      if (ts && ts > last) { lis[m].classList.add('isnew'); fresh++; }
    }
    bar.className = 'newbar' + (fresh ? '' : ' quiet');
    bar.innerHTML = fresh
      ? '距你上次来（' + fmt(last) + '）新增 <b>' + fresh + '</b> 条，已标绿并带「新」。'
      : '距你上次来（' + fmt(last) + '）没新增：这一轮抓回来的，和上次一样。';
  } else {
    bar.className = 'newbar quiet';
    bar.innerHTML = '第一次打开：下面这些先按整批看。翻完点右边按钮记下此刻，下次进来只亮新增的。';
  }
  bar.hidden = false;
  var mk = document.createElement('button');
  mk.type = 'button'; mk.textContent = '标为已读';
  mk.onclick = function(){
    try { localStorage.setItem(KEY, String(Date.now())); } catch(e){}
    for (var q=0;q<lis.length;q++) lis[q].classList.remove('isnew');
    bar.className = 'newbar quiet';
    bar.innerHTML = '已记下此刻（' + fmt(Date.now()) + '）。往后抓到的，下次进来会标「新」。';
    if (mk.parentNode) mk.parentNode.removeChild(mk);
  };
  bar.appendChild(mk);

  if (window.LDMotion) window.LDMotion.reveal('ul.live li', {stagger: 18, y: 10});
})();
</script>
</body>
</html>""" % (CSS, built or "还没跑过", f.get("count", len(items)), f.get("fresh", 0), len(srcs),
              runbar_html(load_run()), warn, "".join(src_rows), "".join(src_btns), "".join(rows))

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fp:
        fp.write(body)
    # 同时写一份到 docs（这就是线上产物）。整站 build_ref 会慢在遍历七千多页上，
    # 定时任务只需要这一页，所以由本脚本直接出成品；build_ref 仍会覆盖它，内容一致。
    os.makedirs(os.path.dirname(SHIP), exist_ok=True)
    with open(SHIP, "w", encoding="utf-8", newline="\n") as fp:
        fp.write(body)
    print("写好 %s 与 %s（%d 条，%d 字节）" % (
        os.path.relpath(OUT, ROOT), os.path.relpath(SHIP, ROOT), len(items), len(body)))


if __name__ == "__main__":
    main()
