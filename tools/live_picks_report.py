#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""我记下的：把统一大库里的 live_picks 整理成一页可读清单。

为什么单独一页、而且要现读库：
  「选几个就增加一个数」只解决"记没记"，不解决"记完怎么用"。
  明细在 live_picks（谁、何时、记了哪条、带什么备注），内容在 live_items。
  两表 join 出来的清单会随你勾选即时变化，属于流水型数据 —— 不能写死在 HTML 里，
  每次构建时从库现取，取不到就明说取不到，不拿旧数据冒充。

输出：docs/ref/live/picks.html（独立地址 /ref/live/picks.html）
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
OUT = os.path.join(ROOT, "docs", "ref", "live", "picks.html")
CST = timezone(timedelta(hours=8))


def _conf():
    url = ""
    pub = os.path.join(ROOT, "data", "live", "pub.json")
    if os.path.exists(pub):
        try:
            url = (json.load(open(pub, encoding="utf-8")).get("url") or "").rstrip("/")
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
    return url, key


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
    url, key = _conf()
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


def render(picks, items, note_msg):
    by_id = {it["id"]: it for it in items}
    rows = []
    for p in picks:
        it = by_id.get(p.get("item_id")) or {}
        rows.append({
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
            '去 <a href="./">采集台</a> 勾几条，点「记下来」，这里就会出现清单 —— '
            '按来源分组、按时间排，能直接点回原文。</div>'
        )
    for name, rs in groups.items():
        body.append('<section class="grp"><h2>%s <span>%d</span></h2><ol>' % (esc(name), len(rs)))
        for r in rs:
            t = esc(r["title"])
            head = ('<a href="%s" target="_blank" rel="noopener">%s</a>' % (esc(r["url"]), t)) if r["url"] else t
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
:root{--bg:#11140f;--fg:#e8e4d8;--dim:#8f9488;--line:#2a2f26;--acc:#c8b47a}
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
footer code{color:#9aa08f}
</style></head><body>
<header>
<h1>我记下的 <b>%(total)d</b> 条</h1>
<div class="sub">按来源分组 · 按时间排 · 点标题回原文｜<a href="./">← 回采集台</a></div>
</header>
<div class="sum">%(chips)s</div>
%(daybars)s
<main>%(body)s</main>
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
    }


def main():
    got, msg = build()
    if got:
        picks, items = got
        out = render(picks, items, "")
        print("清单 %d 条（库内 live_picks）-> docs/ref/live/picks.html" % len(picks))
    else:
        out = render([], [], msg)
        print("降级出页：%s" % msg)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w", encoding="utf-8").write(out)
    print("写好", OUT, len(out), "字节")
    return 0


if __name__ == "__main__":
    sys.exit(main())
