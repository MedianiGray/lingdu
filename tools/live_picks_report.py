#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""我记下的：把统一大库里的 live_picks 整理成一页可读清单。

为什么单独一页、而且要现读库：
  「选几个就增加一个数」只解决"记没记"，不解决"记完怎么用"。
  明细在 live_picks（谁、何时、记了哪条、带什么备注），内容在 live_items。
  两表 join 出来的清单会随你勾选即时变化，属于流水型数据 —— 不能写死在 HTML 里，
  每次构建时从库现取，取不到就明说取不到，不拿旧数据冒充。

输出：docs/live/picks.html（独立地址 /live/picks.html）；旧地址 /ref/live/picks.html 由 live_moved.py 转接。
用法：python3 tools/live_picks_report.py
"""
import html
import json
import os
import sys
import urllib.error
import urllib.request
from collections import Counter, OrderedDict
from datetime import datetime, timezone, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "live", "picks.html")
MIRROR = os.path.join(ROOT, "site", "live", "picks.html")
CST = timezone(timedelta(hours=8))


def _conf():
    url = ""
    pub = os.path.join(ROOT, "data", "live", "pub.json")
    if os.path.exists(pub):
        try:
            url = (json.load(open(pub, encoding="utf-8")).get("url") or "").rstrip("/")
        except Exception:
            pass
    anon = ""
    pub2 = os.path.join(ROOT, "data", "live", "pub.json")
    if os.path.exists(pub2):
        try:
            anon = (json.load(open(pub2, encoding="utf-8")).get("anon") or "")
        except Exception:
            pass
    key = ""
    for k in ("SUPABASE_SERVICE_KEY", "SUPABASE_SERVICE_ROLE_KEY", "SUPABASE_KEY"):
        if os.environ.get(k):
            key = os.environ[k].strip()
            break
    if not key:
        envf = os.path.expanduser("~/Doubao/实时采集审核台/review.env")
        if os.path.exists(envf):
            for ln in open(envf, encoding="utf-8"):
                if "=" in ln and not ln.strip().startswith("#"):
                    k, v = ln.split("=", 1)
                    k, v = k.strip(), v.strip()
                    if k == "SUPABASE_URL" and not url:
                        url = v.rstrip("/")
                    if k in ("SUPABASE_SERVICE_KEY", "SUPABASE_SERVICE_ROLE_KEY", "SUPABASE_KEY"):
                        key = v
    return url, key, anon


def _get(url, key, path):
    req = urllib.request.Request(
        url + "/rest/v1/" + path,
        headers={"apikey": key, "Authorization": "Bearer " + key, "Accept": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def _t(s):
    if not s:
        return ""
    try:
        d = datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(CST)
        return d.strftime("%m-%d %H:%M")
    except Exception:
        return s[:16]


def _day(s):
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(CST).strftime("%m-%d")
    except Exception:
        return "?"


def build():
    url, key, _anon = _conf()
    if not (url and key):
        return 0, "构建环境没拿到服务端密钥，这一页只能显示空壳"
    try:
        picks = _get(url, key, "live_picks?select=item_id,action,note,device,created_at&limit=5000")
        items = _get(url, key, "live_items?select=id,src,src_name,title,url,published_at,gist,stance&limit=5000")
    except urllib.error.HTTPError as e:
        return 0, "读库失败 HTTP %s（%s）" % (e.code, e.reason)
    except Exception as e:
        return 0, "读库失败：%s" % e
    return (picks, items), ""


def render(picks, items, note_msg, cfg="{}"):
    by_id = {it["id"]: it for it in items}
    rows = []
    for p in picks:
        it = by_id.get(p.get("item_id")) or {}
        rows.append({
            "id": p.get("item_id") or "",
            "title": it.get("title") or "(库里已找不到这条)",
            "url": it.get("url") or "",
            "src_name": it.get("src_name") or "未知来源",
            "pub": _t(it.get("published_at")),
            "gist": (it.get("gist") or "")[:160],
            "stance": it.get("stance") or "",
            "action": p.get("action") or "save",
            "note": p.get("note") or "",
            "at": _t(p.get("created_at")),
            "day": _day(p.get("created_at")),
        })
    rows.sort(key=lambda r: (r["src_name"], r["at"]), reverse=False)

    total = len(rows)
    srcs = Counter(r["src_name"] for r in rows)
    days = Counter(r["day"] for r in rows).most_common(7)

    groups = OrderedDict()
    for r in rows:
        groups.setdefault(r["src_name"], []).append(r)

    def esc(s):
        return html.escape(str(s or ""))

    chips = "".join(
        '<span class="chip">%s <b>%d</b></span>' % (esc(k), v) for k, v in srcs.most_common()
    ) or '<span class="chip">还没有记录</span>'
    daybars = "".join(
        '<span class="chip">%s <b>%d</b></span>' % (esc(k), v) for k, v in days
    ) or ""

    body = []
    if not rows:
        body.append(
            '<div class="empty">还没有记下任何一条。<br>'
            '去 <a href="./">采集台</a> 干两件事：定下来的勾左边的方框、点「记下来」（进这张清单）；'
            '拿不准要回源核的，点那一条上的「存疑」（也在采集台的「存疑」筛选里）。'
            '这张清单按来源分组、按时间排，点标题就能回原文。</div>'
        )
    for name, rs in groups.items():
        body.append('<section class="grp"><h2>%s <span>%d</span></h2><ol>' % (esc(name), len(rs)))
        for r in rs:
            t = esc(r["title"])
            # 标题指到这一条自己的页（每条一个独立地址），原文另给直接跳的入口
            if r["id"]:
                head = '<a href="i/%s/">%s</a>' % (esc(r["id"]), t)
                if r["url"]:
                    head += ' <a href="%s" target="_blank" rel="noopener" style="color:var(--acc);text-decoration:none;border-bottom:1px dotted var(--line);font-size:13px">原文↗</a>' % esc(r["url"])
            elif r["url"]:
                head = '<a href="%s" target="_blank" rel="noopener">%s</a>' % (esc(r["url"]), t)
            else:
                head = t
            meta = " · ".join(x for x in [esc(r["pub"]), esc(r["stance"]), "记于 " + esc(r["at"])] if x)
            note = '<p class="note">备注：%s</p>' % esc(r["note"]) if r["note"] else ""
            gist = '<p class="gist">%s</p>' % esc(r["gist"]) if r["gist"] else ""
            body.append('<li><h3>%s</h3><p class="meta">%s</p>%s%s</li>' % (head, meta, gist, note))
        body.append("</ol></section>")

    return """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>我记下的 · 实时采集台</title>
<style>
:root{--bg:#fbfcfb;--fg:#16211d;--dim:#5f7169;--line:#dfe6e2;--acc:#0E5A46}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.65 -apple-system,"PingFang SC","Microsoft YaHei",sans-serif;padding:0 16px 64px}
header{padding:20px 0 10px;border-bottom:1px solid var(--line);margin-bottom:14px}
header h1{margin:0;font-size:19px;font-weight:600}
header h1 b{color:var(--acc)}
header .sub{color:var(--dim);font-size:13px;margin-top:4px}
header a{color:var(--acc);text-decoration:none;font-size:13px}
.sum{display:flex;flex-wrap:wrap;gap:6px;margin:12px 0 6px}
.chip{border:1px solid var(--line);border-radius:999px;padding:2px 10px;font-size:12px;color:var(--dim)}
.chip b{color:var(--fg);font-weight:600}
.grp{margin:22px 0}
.grp h2{font-size:15px;margin:0 0 8px;color:var(--acc);font-weight:600}
.grp h2 span{color:var(--dim);font-weight:400;font-size:12px}
.grp ol{list-style:none;margin:0;padding:0}
.grp li{border-left:2px solid var(--line);padding:0 0 12px 12px;margin-bottom:10px}
.grp h3{margin:0 0 2px;font-size:15px;font-weight:500;line-height:1.45}
.grp h3 a{color:var(--fg);text-decoration:none;border-bottom:1px dotted var(--line)}
.grp h3 a:hover{color:var(--acc)}
.meta{color:var(--dim);font-size:12px;margin:0}
.gist{color:#b9b3a0;font-size:13px;margin:4px 0 0}
.note{color:var(--acc);font-size:13px;margin:4px 0 0}
.empty{border:1px dashed var(--line);border-radius:10px;padding:22px;color:var(--dim);font-size:14px;line-height:1.9}
.empty a{color:var(--acc)}
footer{margin-top:28px;padding-top:12px;border-top:1px solid var(--line);color:var(--dim);font-size:12px}
footer code{color:#5f7169}
</style></head><body>
<header>
<h1>我记下的 <b>%(total)d</b> 条</h1>
<div class="sub">按来源分组 · 按时间排 · 点标题回原文｜<a href="./">← 回采集台</a></div>
</header>
<div class="sum">%(chips)s</div>
%(daybars)s
<main id="mine">%(body)s</main>
<script>window.LD_LIVE=%(cfg)s;</script>
<script>
/* 渐进增强：清单函数已建好（03-live-picks-organize.sql）时，本设备记过的条目即时读出来，
   不用等下一次构建；函数还没建或读不到，就保持上面这份构建时生成的静态版本，不报错、不装死。 */
(function(){
  var C = window.LD_LIVE || {};
  if (!C.on || !C.url) return;
  var dev = '';
  try { dev = localStorage.getItem('ld.live.dev') || ''; } catch(e) { return; }
  if (!dev) return;
  function esc(s){ return String(s==null?'':s).replace(/[&<>"]/g, function(c){
    return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  function pad(n){ return n<10 ? '0'+n : ''+n; }
  function tm(s){
    if (!s) return '';
    var d = new Date(s);
    if (isNaN(d.getTime())) return String(s).slice(0,16);
    return pad(d.getMonth()+1)+'-'+pad(d.getDate())+' '+pad(d.getHours())+':'+pad(d.getMinutes());
  }
  fetch(C.url+'/rest/v1/rpc/live_my_picks_full', {
    method:'POST',
    headers:{'apikey':C.key,'Authorization':'Bearer '+C.key,'Content-Type':'application/json'},
    body:JSON.stringify({p_device:dev})
  }).then(function(r){ if(!r.ok) throw new Error('HTTP '+r.status); return r.json(); })
    .then(function(rows){
      if (!Array.isArray(rows) || !rows.length) return;
      var bySrc = {}, order = [];
      rows.forEach(function(r){
        var k = r.src_name || '未知来源';
        if (!bySrc[k]) { bySrc[k] = []; order.push(k); }
        bySrc[k].push(r);
      });
      var h = '';
      order.forEach(function(k){
        h += '<section class="grp"><h2>'+esc(k)+' <span>'+bySrc[k].length+'</span></h2><ol>';
        bySrc[k].forEach(function(r){
          var title = esc(r.title || '(库里已找不到这条)');
          // 每条记录有自己的页 /live/i/<记录编号>/；函数返回里字段名按 item_id 优先、兼容 id
          var iid = r.item_id || r.id || '';
          var head = iid ? '<a href="i/'+esc(String(iid))+'/">'+title+'</a>'
                   : (r.url ? '<a href="'+esc(r.url)+'" target="_blank" rel="noopener">'+title+'</a>' : title);
          if (iid && r.url) head += ' <a href="'+esc(r.url)+'" target="_blank" rel="noopener" style="color:var(--acc);text-decoration:none;border-bottom:1px dotted var(--line);font-size:13px">原文↗</a>';
          var meta = [tm(r.published_at), esc(r.stance || ''), '记于 '+tm(r.picked_at)]
                     .filter(function(x){ return !!x; }).join(' · ');
          h += '<li><h3>'+head+'</h3><p class="meta">'+meta+'</p>'
             + (r.gist ? '<p class="gist">'+esc(String(r.gist).slice(0,160))+'</p>' : '')
             + (r.note ? '<p class="note">备注：'+esc(r.note)+'</p>' : '')
             + '</li>';
        });
        h += '</ol></section>';
      });
      var box = document.getElementById('mine');
      if (box) box.innerHTML = h;
      var tot = document.querySelector('header h1 b');
      if (tot) tot.textContent = rows.length;
    })
    .catch(function(){ /* 读不到就保持静态版本，不打扰 */ });
})();
</script>
<footer>
数据来源 <code>live_picks</code> join <code>live_items</code>（统一大库）· 生成于 %(now)s%(note)s
</footer>
</body></html>
""" % {
        "total": total,
        "chips": chips,
        "daybars": ('<div class="sum">%s</div>' % daybars) if daybars else "",
        "body": "".join(body),
        "now": datetime.now(CST).strftime("%Y-%m-%d %H:%M"),
        "note": ("｜<b style='color:#d08a5a'>" + html.escape(note_msg) + "</b>") if note_msg else "",
        "cfg": cfg,
    }


def main():
    url, key, anon = _conf()
    cfg = json.dumps({"on": bool(url and anon), "url": url, "key": anon}, ensure_ascii=False)
    got, msg = build()
    if got:
        picks, items = got
        out = render(picks, items, "", cfg)
        print("清单 %d 条（库内 live_picks）-> docs/live/picks.html" % len(picks))
    else:
        out = render([], [], msg, cfg)
        print("降级出页：%s" % msg)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w", encoding="utf-8").write(out)
    os.makedirs(os.path.dirname(MIRROR), exist_ok=True)
    open(MIRROR, "w", encoding="utf-8", newline="\n").write(out)
    print("写好", OUT, "与", MIRROR, len(out), "字节")
    return 0


if __name__ == "__main__":
    sys.exit(main())
