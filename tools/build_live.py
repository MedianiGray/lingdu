#!/usr/bin/env python3
# 重建触发 2026-12-29T13:5x：ref(pages) 那类旧模板重建会把本页砍回 63KB 无勾选版，
# 这里改一行让 Actions 走一次 v2 构建，产物与守卫都会把状态拉回真版本。
# -*- coding: utf-8 -*-
"""把 data/live/feed.json 渲染成 site/live/index.html，同时直出 docs/live/index.html。

【迁址】2026-12-30 采集台从 docs/ref/live/ 迁到 docs/live/：旧目录被整站 ref 重建与
  并行任务的旧副本反复覆盖，本页因此被砍过、也被顶回旧版过。迁出后不再受这些流程影响；
  /ref/live/** 三个旧地址由 tools/live_moved.py 写轻量转接页兜住，不 404。

【版本】build-live v2 —— 带多选、直落 Supabase 统一大库（public.live_picks）。
  判真伪的三条硬标记：本文件 ≥500 行；产物含 `<!-- build-live:v2`；
  产物含 `function once(row)`（RLS 只给 INSERT，upsert 会被拒，重复走 409 逐条补）。
  任何一条不成立，就是被旧副本盖回去了。

页面只呈现 feed.json 里已有的东西，不在这里补任何判断：
  · 事实项：标题、来源、时间、摘要 —— 照 feed.json 原样出，页面上不重写；
  · 去向项：k 为空就显示「待定」，不替本人填。
"""

import html
import json
import os
import urllib.request
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FEED = os.path.join(ROOT, "data", "live", "feed.json")
OUT = os.path.join(ROOT, "site", "live", "index.html")
SHIP = os.path.join(ROOT, "docs", "live", "index.html")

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
.newbar[hidden]{display:none}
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
/* 主题与距离的粗标：机器初判，判错了信息也不丢，全量流一条不少 */
ul.live .lm i.trk{border:1px solid var(--line);border-radius:999px;padding:1px 7px;color:var(--dim)}
ul.live .lm i.rel{border-radius:999px;padding:1px 7px}
ul.live .lm i.r-near{background:rgba(14,90,70,.1);color:#0A4B36;border:1px solid #9CC7B4}
ul.live .lm i.r-mid{background:rgba(169,118,31,.1);color:#8A6118;border:1px solid #D9C49A}
ul.live .lm i.r-far{color:#9AA8A2;border:1px solid var(--line)}
.pick{border:1px solid #9CC7B4;border-radius:12px;padding:12px 14px;margin:12px 0 4px;background:#F5FBF8}
.pick h3{margin:0 0 4px;font-size:13.5px;color:#0A4B36}
.pick .phint{font-size:11.5px;color:#5C7A6C;margin:0 0 8px;line-height:1.7}
.pick ul{list-style:none;margin:0;padding:0}
.pick li{padding:6px 0;border-top:1px solid #DCEAE3;font-size:13.5px;line-height:1.6}
.pick li:first-child{border-top:0;padding-top:0}
.pick li a{color:#12211C}
.pick .pm{display:block;font-size:11px;color:#6B8078;font-family:ui-monospace,Consolas,monospace;margin-top:2px}
.pick .none{font-size:12px;color:#6B8078}
.fhint{font-size:11.5px;color:var(--dim);line-height:1.75;margin:-2px 0 12px}
.fhint b{color:var(--fg);font-weight:600}
/* 多选：勾几条记几条，数字当场加；不勾就还是原来的只看 */
ul.live li{position:relative;padding:13px 2px 13px 32px}
ul.live li.isnew{padding-left:34px}
ul.live .pk{position:absolute;left:2px;top:12px;display:block;width:26px;height:26px;cursor:pointer;z-index:2}
ul.live .pk input{position:absolute;left:0;top:0;width:26px;height:26px;margin:0;opacity:0;cursor:pointer}
ul.live .pk i{display:block;width:20px;height:20px;margin:3px;border:1.5px solid #C4CFC9;border-radius:6px;background:#fff}
ul.live .pk input:focus-visible + i{outline:2px solid #0E5A46;outline-offset:2px}
ul.live .pk input:checked + i{background:#0E5A46;border-color:#0E5A46;position:relative}
ul.live .pk input:checked + i::after{content:"";position:absolute;left:6px;top:3px;width:5px;height:9px;
  border:2px solid #fff;border-top:0;border-left:0;transform:rotate(40deg)}
ul.live li.pkd .lt a{color:var(--dim)}
.pkbar{position:fixed;left:10px;right:10px;bottom:10px;z-index:70;display:flex;flex-wrap:wrap;gap:9px;
  align-items:center;background:var(--card);border:1px solid var(--line);border-radius:12px;
  padding:10px 13px;box-shadow:0 8px 26px rgba(20,30,26,.16);font-size:13px;line-height:1.5}
.pkbar[hidden]{display:none}
.pkbar .pkn b{font-size:16px;color:#0E5A46}
.pkbar button{border:1px solid var(--line);background:var(--card);border-radius:8px;padding:6px 12px;
  font:inherit;font-size:12.5px;color:var(--dim);cursor:pointer}
.pkbar button.go{border-color:#0E5A46;background:#0E5A46;color:#fff}
.pkbar button:disabled{opacity:.45;cursor:default}
.pkbar .pks{flex:1 1 100%;min-width:0;text-align:right;font-size:11.5px;color:var(--dim);font-family:ui-monospace,Consolas,monospace;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
body.has-pk main{padding-bottom:120px}
/* 存疑按钮：只在条目行尾，小、不抢眼，标了就变深 */
ul.live .dbt{border:1px solid var(--line);background:var(--card);border-radius:9px;padding:1px 7px;
  font:inherit;font-size:11.5px;line-height:1.7;color:var(--dim);cursor:pointer}
ul.live .dbt.on{border-color:#6b2b2b;background:#6b2b2b;color:#fff}
.filters button b{font-weight:600;font-size:11px;opacity:.75;margin-left:2px}
"""


# ---- 粗分类：机器初判，不是结论 ----------------------------------------
# 用途只有一个：把「跟你有关的」从几百条里挑出来摆在最上面。
# 判错了不丢信息——下面全量流一条不少；页面上一律标「机器初判·可改」。
# 标题常常只是个名字（GitHub 仓库名、周刊期号、英文短句），所以摘要也要看。
import re as _re

TRACKS = [
    ("net", "网络与安全",
     ["路由", "交换", "协议", "防火墙", "渗透", "漏洞", "攻防", "运维", "数据中心", "光网", "带宽",
      "网安", "网关", "抓包", "网段", "子网", "网络",
      "network", "protocol", "router", "switch", "dns", "tcp", "ipv6", "vpn", "firewall",
      "security", "exploit", "vulnerability", "cve", "bandwidth", "packet", "subnet", "5g"]),
    ("ai", "AI 与大模型",
     ["大模型", "智能体", "推理", "微调", "多模态", "算力", "神经网络", "训练", "芯片",
      "ai", "llm", "gpt", "claude", "deepseek", "agent", "neural", "inference",
      "gpu", "dataset", "transformer", "prompt"]),
    ("web", "建站与前端",
     ["前端", "静态站", "浏览器", "渲染", "性能优化", "网页", "排版", "响应式",
      "web", "browser", "css", "javascript", "react", "vue", "html", "frontend",
      "static site", "layout", "dom"]),
    ("dev", "开源与开发",
     ["开源", "仓库", "框架", "编程", "代码", "插件", "命令行", "终端",
      "open source", "github", "repo", "framework", "cli", "npm", "docker", "linux",
      "compiler", "library", "rust", "golang", "python", "typescript", "sdk"]),
    ("policy", "政策与公共",
     ["政策", "国务院", "通知", "意见", "规划", "条例", "办法", "监管", "试点", "统计",
      "部署", "乡村", "振兴", "农业", "政府",
      "policy", "government", "regulation", "ministry"]),
    ("media", "内容与剪辑",
     ["视频", "剪辑", "拍摄", "镜头", "字幕", "配音", "直播", "短视频", "纪录片",
      "video", "editing", "camera", "subtitle", "podcast"]),
]
TRACK_NAME = dict((k, n) for k, n, _ in TRACKS)
TRACK_NAME["news"] = "时事与消费"

# 「跟你近」：落到你手头在办的事上（题库、站点、网络工程、备考、政策、开源）
REL_NEAR = ["网络工程", "题库", "学习", "考试", "备考", "静态站", "github pages", "站点",
            "网页", "自动化", "脚本", "命令行", "终端", "linux", "ai 工具", "大模型",
            "agent", "工作流", "广西", "乡村", "振兴", "政策", "协议", "路由", "交换",
            "安全", "漏洞", "网安", "带宽", "开源"]
REL_MID = ["开源", "github", "框架", "插件", "浏览器", "前端", "后端", "鸿蒙", "系统",
           "芯片", "算力", "服务器", "云", "数据库", "接口", "api", "编程", "代码",
           "python", "javascript", "docker", "linux", "ai", "model", "gpu"]


def _hit(txt, kws):
    low = txt.lower()
    for w in kws:
        if all(ord(c) < 128 for c in w):
            if _re.search(r"(?<![a-z0-9])" + _re.escape(w) + r"(?![a-z0-9])", low):
                return True
        elif w in txt:
            return True
    return False


# 强词：标题里出现就算「跟你近」，这是唯一能进顶上那块的口径
REL_STRONG = ["题库", "学习", "考试", "备考", "静态站", "github pages", "网络工程", "路由",
              "交换", "协议", "网安", "漏洞", "安全", "政策", "开源", "大模型", "agent",
              "广西", "乡村", "振兴", "自动化", "工作流", "linux", "命令行", "终端"]


def classify(t, a, s, w=""):
    """返回 (轨道, 距离, 一句话用法)。全是粗判，页面上标「机器初判」。
    先看标题；标题没信息（仓库名、期号、英文短句）才看摘要——摘要泛词多，只降级用作兜底。"""
    title = " ".join([t or "", a or ""])
    body = (w or "")[:280]
    low_t = title.lower()
    low_b = (title + " " + body).lower()
    track = "news"
    for k, _n, kws in TRACKS:
        if _hit(title, kws):
            track = k
            break
    if track == "news" and body:
        for k, _n, kws in TRACKS:
            if _hit(body, kws):
                track = k
                break
    strong = sum(1 for x in REL_STRONG if x.lower() in low_t)
    soft = sum(1 for x in REL_STRONG if x.lower() in low_b)
    if strong >= 1:
        rel = "near"
    elif soft >= 1 or _hit(title, REL_MID) or track in ("net", "ai", "web", "dev", "policy"):
        rel = "mid"
    else:
        rel = "far"
    return track, rel, {"near": "可看做法", "mid": "可借形式", "far": "常识储备"}[rel]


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


def runhist_html(run):
    """把最近几轮的时刻、触发方式、间隔摊开：cron 排每小时不等于真每小时，这段给的是实测。"""
    hs = [h for h in (run.get("history") or []) if h.get("at")][-8:]
    if len(hs) < 2:
        return ""
    lbl = {"schedule": "定时", "push": "推送", "workflow_dispatch": "手动", "local": "本机"}
    parts, prev = [], None
    for h in hs:
        try:
            t = datetime.fromisoformat(h["at"].replace("Z", "+00:00"))
        except Exception:
            continue
        cur = "%s %s" % (t.strftime("%m-%d %H:%M"), lbl.get(h.get("trigger") or "", h.get("trigger") or "?"))
        if prev is not None:
            gap = (t - prev).total_seconds() / 3600.0
            if gap * 60 < 1:      # 同一分钟的重跑不算一轮
                continue
            cur += "（隔 %.1f 小时）" % gap
        parts.append(cur)
        prev = t
    if len(parts) < 2:
        return ""
    return ('<div class="runbar sub">排程写的是每小时（cron <code>17,47 * * * *</code>），'
            '但 GitHub 免费排程会延迟也会跳，实际最近几轮：%s。这段来自 <code>data/live/run.json</code> 的 history，不是估的。</div>') % " · ".join(parts)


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
                '<b>%s</b>。定时触发。</div>') % (
            e(when), link, c.get("sources_ok", 0), c.get("sources_bad", 0), e(db_text(db))) + runhist_html(run)
    trig = e(run.get("trigger") or "local")
    return ('<div class="runbar warn">最近一次 <b>%s</b> %s 是手动跑的（%s），不是定时抓取；'
            '源 %d 正常 %d 异常 · <b>%s</b></div>') % (
        e(when), link, e(trig), c.get("sources_ok", 0), c.get("sources_bad", 0), e(db_text(db))) + runhist_html(run)


def _svc_key():
    """只给构建用的服务端密钥：环境变量优先（Actions secrets），其次本机 review.env。
    这个 key 只用来「读全量」，绝不写进页面；页面下发的永远只有 anon。"""
    k = (os.environ.get("SUPABASE_SERVICE_KEY") or os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
         or os.environ.get("SUPABASE_KEY") or "").strip()
    if k:
        return k
    for p in (r"C:\Users\35342\Doubao\实时采集审核台\review.env",
              os.path.expanduser("~/Doubao/实时采集审核台/review.env")):
        try:
            if os.path.exists(p):
                for ln in open(p, encoding="utf-8", errors="ignore"):
                    if ln.strip().startswith("SUPABASE_SERVICE_KEY="):
                        return ln.split("=", 1)[1].strip()
        except Exception:
            continue
    return ""


def _iso_cn(s):
    """库里的 timestamptz 是 UTC，页面按 +08:00 显示，否则时间会整体差 8 小时。"""
    if not s:
        return ""
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone(timedelta(hours=8))).isoformat(timespec="seconds")
    except Exception:
        return s


def _rows_to_items(rows):
    """把 REST 原始行（或 from_db.json 里的同样结构）转成页面内部条目。"""
    items = []
    for d in rows:
        at = _iso_cn(d.get("published_at"))
        g = _iso_cn(d.get("captured_at"))
        ts = 0
        try:
            ts = int(datetime.fromisoformat(g).timestamp()) if g else 0
        except Exception:
            ts = 0
        items.append({
            "id": d.get("id") or "",
            "t": d.get("title") or "",
            "a": d.get("src_name") or d.get("src") or "",
            "s": d.get("src") or "",
            "u": d.get("url") or "",
            "at": at,
            "g": g,
            "w": d.get("gist") or "",
            "k": [],
            "lv": d.get("stance") or "事实",
            "st": d.get("state") or "pending",
            "ts": ts,
        })
    return items


def fetch_db(pub, limit=40):
    """三级取数，逐级如实标注来源：

       首屏只印发最近 40 条：实测 600 条会把整页顶到 569KB，Pages 上首屏要 13–20 秒，
       现象就是「点了没反应」。数据一条不少地在 public.live_items 里，页面只负责印发最近的。
       这个数改大即变慢，改小即变快，别为了「看起来多」把它调回 600。

       ① HTTP 直读统一大库 public.live_items
       ② 同一次运行里「入库」之后导出的 data/live/from_db.json（Actions 里重建那步拿不到密钥时的兜底）
       ③ 都没有就返回 None，调用方退回 feed.json 快照
    返回 (items, total, err, tag)。"""
    key = _svc_key()
    base = (pub.get("url") or os.environ.get("SUPABASE_URL") or "").rstrip("/")
    err = ""
    if key and base:
        hdr = {"apikey": key, "Authorization": "Bearer " + key,
               "Prefer": "count=exact", "Accept": "application/json"}
        q = (base + "/rest/v1/live_items?select=id,src,src_name,title,url,published_at,"
             "captured_at,gist,stance,state&order=captured_at.desc&limit=%d" % limit)
        try:
            req = urllib.request.Request(q, headers=hdr)
            with urllib.request.urlopen(req, timeout=25) as r:
                rows = json.loads(r.read().decode("utf-8"))
                cr = r.headers.get("Content-Range") or ""
            total = 0
            if "/" in cr:
                t = cr.rsplit("/", 1)[-1].strip()
                if t.isdigit():
                    total = int(t)
            items = _rows_to_items(rows)
            return items, (total or len(items)), "", "统一大库 live_items"
        except Exception as ex:
            msg = str(ex)
            code = getattr(ex, "code", "")
            if code:
                msg = "HTTP %s %s" % (code, msg)
            err = msg
            print("读库失败，看同轮导出文件：%s" % msg)
    elif not key:
        err = "构建环境没拿到服务端密钥（SUPABASE_SERVICE_KEY 为空）"
        print("没密钥，看同轮导出文件")
    else:
        err = "缺库地址"
        print("缺库地址，看同轮导出文件")

    # ② 同轮导出文件：由 tools/live_export_db.py 在「入库」之后写出（那一步确实拿得到密钥）
    fp = os.path.join(ROOT, "data", "live", "from_db.json")
    if os.path.exists(fp):
        try:
            doc = json.load(open(fp, encoding="utf-8"))
            at = doc.get("at") or ""
            age = 1e9
            if at:
                _a = datetime.fromisoformat(at)
                if _a.tzinfo is None:
                    _a = _a.replace(tzinfo=timezone(timedelta(hours=8)))
                age = (datetime.now(timezone(timedelta(hours=8))) - _a).total_seconds() / 60.0
            if age <= 360:
                rows = (doc.get("items") or [])[:limit]
                items = _rows_to_items(rows)
                total = int(doc.get("total") or len(items))
                print("用同轮导出文件 from_db.json：%d 条（%.0f 分钟前导出）" % (len(items), age))
                return items, total, "", "统一大库 live_items（本轮导出）"
            err += "；导出文件已过期 %.0f 分钟" % age
        except Exception as ex2:
            err += "；导出文件不可用：%s" % ex2
    return None, 0, err or "读库失败"


def main():
    if not os.path.exists(FEED):
        raise SystemExit("缺少 data/live/feed.json，先跑 python3 tools/live_collect.py")
    f = json.load(open(FEED, encoding="utf-8"))
    # 前端能写库的前提是有一个公开的 anon key（RLS 只放行 insert）。
    # 没有就如实标「未接库」，勾选只记本机，不假装写进去了。
    pub = {}
    try:
        _pp = os.path.join(ROOT, "data", "live", "pub.json")
        if os.path.exists(_pp):
            _d = json.load(open(_pp, encoding="utf-8"))
            if _d.get("url") and _d.get("anon"):
                pub = {"on": True, "url": _d["url"].rstrip("/"), "key": _d["anon"]}
    except Exception:
        pub = {}
    if not pub:
        pub = {"on": False}
    items = f.get("items", [])
    srcs = f.get("sources", [])
    built = fmt_at(f.get("built", ""))
    bad = [s for s in srcs if s.get("st") not in ("ok",)] 

    # 数据源：以统一大库 public.live_items 为准；库读不到才退回 feed.json 快照，并在页面上如实标明是哪一种。
    # 这么做是因为 feed.json 是仓库文件，会被别的自动提交截断（曾从 414 掉到 207），而库里的行数不会。
    db_items, db_total, db_err, db_tag = fetch_db(pub)
    srcmode = "本地快照 feed.json"
    if db_items:
        items = db_items
        srcmode = db_tag or "统一大库 live_items"
    elif db_err:
        srcmode = "本地快照 feed.json（读库失败：%s）" % db_err
    if db_total <= 0:
        db_total = f.get("count", len(items))
    print("数据源：%s（库内 %d 条 / 本页 %d 条）" % (srcmode, db_total, len(items)))

    # 新鲜度：库内最新一条 captured_at 距今多久。断流时页面自己要喊出来，
    # 不能只靠人去看时间戳——实测 cron 每小时一次，两天里只落成 8 个小时桶。
    latest_g, ago_text, stale_min = "", "未知", 0
    if items:
        latest_g = items[0].get("g") or ""
        try:
            _lt = datetime.fromisoformat(latest_g)
            if _lt.tzinfo is None:
                _lt = _lt.replace(tzinfo=timezone(timedelta(hours=8)))
            stale_min = int((datetime.now(timezone(timedelta(hours=8))) - _lt).total_seconds() // 60)
            ago_text = ("%d 分钟前" % stale_min) if stale_min < 120 else ("%.1f 小时前" % (stale_min / 60.0))
        except Exception:
            ago_text = latest_g or "未知"
    else:
        ago_text = "读不到库"

    # 主题与「距你」一次性算好：按钮上的数字和每条 data-track 必须同源，
    # 否则按钮写 24、点进去 35（摘要参与判定，按钮却没传摘要），看着就是坏的。
    cal = [classify(it.get("t"), it.get("a"), it.get("s"), it.get("w") or "") for it in items]

    rows = []
    for idx, it in enumerate(items):
        k = it.get("k") or []
        if k:
            kk = "、".join(e(x) for x in k)
            kline = '<div class="lk">去向：%s</div>' % kk
        else:
            # 去向没定就不印这一行：每一条都重复一句「待定（本人定，机器不代签）」纯属噪音，
            # 规则写一次在页脚就够了。
            kline = ""
        w = it.get("w") or ""
        tr, rel, use = cal[idx]
        tags = ('<i class="trk t-%s">%s</i><i class="rel r-%s">%s</i>' % (
            tr, TRACK_NAME[tr], rel, use))
        # 标题指向本地详情页 /live/i/<id>/（每条记录一个独立地址），原文另给一个直接跳的入口，
        # 免得「点标题」这一步反而绕远：想看原文就点原文↗，想看这一条自己的页就点标题。
        srclink = ('<a class="so" href="%s" target="_blank" rel="noopener" '
                   'style="color:var(--acc);text-decoration:none;border-bottom:1px dotted var(--line)">原文↗</a>'
                   % e(it.get("u"))) if it.get("u") else ""
        dbt = ('<button class="dbt" type="button" data-id="%s" title="标为存疑：要回源核的">存疑</button>'
               % e(it.get("id")))
        rows.append(
            '<li data-s="%s" data-at="%s" data-track="%s" data-rel="%s" data-id="%s" data-st="" data-new="0">'
            '<label class="pk" title="记下这条"><input type="checkbox" data-id="%s" aria-label="记下这条"><i></i></label>'
            '<div class="lt"><a href="i/%s/">%s</a></div>'
            '<div class="lm"><i>%s</i><i>%s</i><i>%s</i>%s%s%s</div>%s%s</li>' % (
                e(it.get("s")), e(it.get("at") or ""), tr, rel, e(it.get("id")),
                e(it.get("id")),
                e(it.get("id")), e(it.get("t")), e(it.get("a")),
                fmt_at(it.get("at")), e(it.get("lv") or "事实"), tags, dbt, srclink,
                ('<div class="lw">%s</div>' % e(w)) if w else "", kline))

    src_rows = []
    for s in srcs:
        src_rows.append(
            '<tr><td>%s</td><td class="%s">%s</td><td>%s</td><td>%s</td></tr>' % (
                e(s.get("name")), e(s.get("st")), e(s.get("st")),
                s.get("n", 0), e(s.get("err") or "—")))

    # 一套筛选就够：全部 / 未读 / 已选 / 存疑。来源与主题不再各占一行按钮——
    # 同一批条目被四套导航各暴露一遍，人只会在里面迷路。来源在每条下面已经印着。
    st_btns = ['<button class="on" data-st="">全部 %d</button>' % len(items),
               '<button data-st="new">未读 <b>0</b></button>',
               '<button data-st="keep">已选 <b>0</b></button>',
               '<button data-st="doubt">存疑 <b>0</b></button>']
    trk_btns = ['未读＝上次来过之后新抓的；已选＝勾了「记下来」进库的；存疑＝你标了要回源核的。'
                '三个都能点第二下取消，回到全部。主题与「距你」是<b>机器粗判</b>，判偏了跟我说，别当结论。']

    warn = ""
    if stale_min >= 120:
        warn = ('<div class="emptybox" style="border-color:#6b2b2b;background:#2a1516">'
                '断流：最新一条是 <b>%s</b>（%s）。任务没跑，数据没丢。</div>') % (e(fmt_at(latest_g)), e(ago_text))
    if bad:
        warn += ('<div class="emptybox">这一轮有 <b>%d</b> 个源没抓到条目：%s。'
                 '源状态在下表里逐条记着，没抓到就是没抓到，不当成抓到。</div>') % (
            len(bad), "、".join(e(s.get("name")) + "（" + e(s.get("err") or s.get("st")) + "）" for s in bad))

    body = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<!-- build-live:v2 · 多选落库版（纯 INSERT + 409 逐条补），本注释被回退时应立即发现 -->
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>实时采集台 · 只收不判 · 灵度工坊</title>
<meta name="description" content="灵度工坊实时采集台：按小时定时抓取公开源，只记事实（标题、来源、时间、摘要），去向留给人定。">
<link rel="icon" href='data:image/svg+xml,<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="6" fill="%%230E5A46"/><text x="16" y="23" font-size="20" font-family="sans-serif" fill="%%23FFFFFF" text-anchor="middle">采</text></svg>'>
<link rel="stylesheet" href="../q/ld.css">
<style>%s</style>
</head>
<body>
<div class="top"><div class="top-in"><a class="back" href="../">← 灵度工坊</a><a class="back" href="../ref/">参考库</a><div class="vt">实时采集台<small>定时抓 · 只收不判</small></div>
<div class="tools"><button data-fs="-">A-</button><button data-fs="+">A+</button><button data-theme-toggle>夜间</button></div></div></div>
<main>
<h1>实时采集台</h1>
<p>按小时抓公开源，照录未核验，去向本人定。<a href="how.html" style="color:var(--acc);text-decoration:none;border-bottom:1px dotted var(--line)">怎么抓、怎么验 →</a></p>
<div class="meta-bar"><span>库内 <b>%d</b> 条</span><span>本页 <b>%d</b> 条</span><span>最近入库 <b>%s</b></span><span>数据生成 <b>%s</b></span></div>
<p style="font-size:13px;margin:8px 0 0"><a href="all.html" style="color:var(--acc);text-decoration:none;border-bottom:1px dotted var(--line)">全部记录 →</a> · <a href="picks.html" style="color:var(--acc);text-decoration:none;border-bottom:1px dotted var(--line)">我记下的 →</a></p>
<div class="newbar" id="newbar" hidden></div>
<div class="pick" id="pick" hidden></div>
%s
%s
<h3>源状态</h3>
<table class="srcs"><colgroup><col class="c1"><col class="c2"><col class="c3"><col class="c4"></colgroup><thead><tr><th>源</th><th>状态</th><th>条数</th><th>说明</th></tr></thead><tbody>%s</tbody></table>
<h3>条目</h3>
<div class="filters" data-kind="state">%s</div>
<div class="fhint">%s</div>
<div class="pkbar" id="pkbar" hidden>
<span class="pkn">已选 <b id="pknum">0</b> 条</span>
<button class="go" id="pkgo" type="button">记下来</button>
<button id="pkclr" type="button">清空</button>
<span class="pks" id="pks"></span>
</div>
<ul class="live">%s</ul>
<div class="emptybox"><b>本页只印发最近 %d 条</b>（库里一共 %d 条）。不是丢了：整页内联 600 条时这页会涨到 569KB、首屏要等十几秒，看着就像卡死，所以改成只印发最近的；要更多往库里取，别把 600 调回来。这些条目只是被抓回来的公开信息，<b>没有经过核验，也没有写去向</b>。要用请自己回源核对；判断归判断，事实归事实。采集规则写在 <a href="../ref/notes/">处理规则页 · 交接作业单</a>，这一块怎么配、怎么验写在 <a href="how.html">采集台怎么配、怎么验</a>，采集器是仓库里的 <code>tools/live_collect.py</code>，源清单是 <code>data/live/sources.json</code>。入库走 <code>tools/live_to_db.py</code>，表结构见 <code>data/live/schema.sql</code>（<code>public.live_items</code>）：只写「收」到的字段，<code>state</code> 从 <code>pending</code> 起，去向字段机器不写；没配密钥就不写库，上面那块会如实标「未接库」而不是装作写进去了。勾选「记下来」与「存疑」现在先记本机：往库里写的口子被表的行级策略挡着（实测 42501／HTTP 401），要开就照 <code>tools/sql/07-live-picks-anon-insert.sql</code> 在 Supabase 的 SQL Editor 里执行一次，前端不用改，下一次写入就会成功、「库里共记」跟着涨。</div>
</main>
<footer>灵度工坊 · 实时采集台 · 静态页、无追踪、无第三方脚本</footer>
<script src="../../ref/motion-kit.js"></script>
<script>window.LD_LIVE=%s;</script>
<script>
(function(){
  var list = [].slice.call(document.querySelectorAll('ul.live li'));
  var groups = document.querySelectorAll('.filters');
  var bar = document.getElementById('newbar');
  var pick = document.getElementById('pick');
  var KEY = 'ld.live.seen';
  var state = { st: '' };

  function fmt(ms){ var d = new Date(ms), p = function(n){ return (n<10?'0':'')+n; };
    return (d.getMonth()+1)+'-'+p(d.getDate())+' '+p(d.getHours())+':'+p(d.getMinutes()); }

  var last = 0;
  try { last = parseInt(localStorage.getItem(KEY) || '0', 10) || 0; } catch(e){ last = 0; }

  function visible(){ return list.filter(function(l){ return !l.hidden; }); }

  /* 一套筛选：全部 / 未读 / 已选 / 存疑。条目只需一个状态字段，不再叠两维 */
  function apply(){
    for (var k=0;k<list.length;k++){
      var li = list[k], ok = true;
      if (state.st === 'new') ok = li.getAttribute('data-new') === '1';
      else if (state.st === 'keep') ok = li.getAttribute('data-st') === 'keep';
      else if (state.st === 'doubt') ok = li.getAttribute('data-st') === 'doubt';
      li.hidden = !ok;
    }
    recount();
  }
  window.__ldLiveApply = apply;

  /* 「已选／存疑」的标记由下面那段写库脚本维护，它改完就把这里重算一遍 */
  function chipCount(){
    var c = {n:0, k:0, d:0};
    for (var i=0;i<list.length;i++){
      if (list[i].getAttribute('data-new') === '1') c.n++;
      var s = list[i].getAttribute('data-st');
      if (s === 'keep') c.k++;
      if (s === 'doubt') c.d++;
    }
    var m = {'new': c.n, keep: c.k, doubt: c.d};
    for (var key in m){
      var b = document.querySelector('.filters [data-st="' + key + '"] b');
      if (b) b.textContent = m[key];
    }
  }

  for (var g=0; g<groups.length; g++){
    (function(box){
      box.addEventListener('click', function(e){
        var b = e.target.closest('button');
        if (!b) return;
        var v = b.getAttribute('data-st') || '';
        var bs = box.querySelectorAll('button');
        for (var j=0;j<bs.length;j++) bs[j].classList.remove('on');
        if (v && state.st === v){
          /* 再点一下同一枚＝取消，回到全部 */
          state.st = '';
          bs[0].classList.add('on');
        } else {
          state.st = v;
          b.classList.add('on');
        }
        apply();
      });
    })(groups[g]);
  }

  /* 未读账：只算「当前筛选下看得见的那批」，筛了就跟着变 */
  function recount(){
    chipCount();
    var vis = visible(), fresh = 0;
    for (var i=0;i<vis.length;i++){
      var ts = Date.parse(vis[i].getAttribute('data-at') || '');
      if (last > 0 && ts && ts > last) fresh++;
    }
    if (last <= 0){
      // 第一次来没有「上次」可比，这条整块不显示；下面不能再无条件打开
      bar.className = 'newbar quiet';
      bar.innerHTML = ''; bar.hidden = true;
      buildPick();
      return;
    } else {
      bar.className = 'newbar' + (fresh ? '' : ' quiet');
      bar.innerHTML = fresh
        ? '当前这 ' + vis.length + ' 条里，距你上次来（' + fmt(last) + '）新增 <b>' + fresh + '</b> 条。'
        : '当前这 ' + vis.length + ' 条里没有新的：这一轮抓回来的，和上次一样。';
    }
    bar.hidden = false;
    var old = bar.querySelector('button');
    if (old) old.parentNode.removeChild(old);
    var mk = document.createElement('button');
    mk.type = 'button'; mk.textContent = '标为已读';
    mk.onclick = function(){
      try { localStorage.setItem(KEY, String(Date.now())); } catch(e){}
      for (var q=0;q<list.length;q++){
        list[q].classList.remove('isnew');
        list[q].setAttribute('data-new', '0');
      }
      last = Date.now();
      recount();
    };
    bar.appendChild(mk);
    buildPick();
  }

  /* 顶上一小块：只放「跟你近」的，最多 8 条；没有就说没有，不拿远的凑数 */
  function buildPick(){
    if (!pick) return;
    pick.hidden = false;
    var near = list.filter(function(l){ return l.getAttribute('data-rel') === 'near'; });
    var show = [];
    if (last > 0){
      for (var i=0;i<near.length;i++){
        var ts = Date.parse(near[i].getAttribute('data-at') || '');
        if (ts && ts > last) show.push(near[i]);
      }
    } else {
      show = near;
    }
    show = show.slice(0, 8);
    var freshAll = 0;
    for (var z=0;z<list.length;z++){
      var tz = Date.parse(list[z].getAttribute('data-at') || '');
      if (last > 0 && tz && tz > last) freshAll++;
    }
    var html = '<h3>' + (last > 0
      ? '这次新增 ' + freshAll + ' 条，其中跟你最近的 ' + show.length + ' 条'
      : '先看跟你最近的 ' + show.length + ' 条') + '</h3>' +
      '<p class="phint">按你在办的事粗筛，机器初判</p>';
    if (!show.length){
      html += '<p class="none">' + (last > 0 ? '这一轮没有跟你近的新条目，往下翻全量。' : '暂时没有命中「跟你近」的，往下翻全量。') + '</p>';
    } else {
      html += '<ul>';
      for (var m=0;m<show.length;m++){
        var a = show[m].querySelector('.lt a');
        var mo = show[m].querySelector('.lm');
        var meta = '';
        if (mo){
          var ps = [], is = mo.querySelectorAll('i');
          for (var q=0;q<is.length;q++) ps.push(is[q].textContent.trim());
          meta = ps.join(' · ');
        }
        html += '<li><a href="' + a.getAttribute('href') + '" target="_blank" rel="noopener">' +
                a.textContent + '</a><span class="pm">' + meta + '</span></li>';
      }
      html += '</ul>';
    }
    pick.innerHTML = html;
  }

  for (var n=0;n<list.length;n++){
    var t0 = Date.parse(list[n].getAttribute('data-at') || '');
    var isnew = !!(last > 0 && t0 && t0 > last);
    list[n].setAttribute('data-new', isnew ? '1' : '0');
    if (isnew) list[n].classList.add('isnew');
  }

  apply();

  if (window.LDMotion) window.LDMotion.reveal('ul.live li', {stagger: 18, y: 10});
})();
</script>
<script>
/* 多选记录：勾几条 → 记下来 → 写库 → 数字加。沿用 Supabase 的标准做法：
   前台只拿 anon key（RLS 只放行 insert），重复提交靠 (item_id,device) 唯一键走 upsert。 */
(function(){
  var C = window.LD_LIVE || {};
  var ON = !!C.on, SUP = C.url || '', KEY = C.key || '';
  var bar = document.getElementById('pkbar');
  if (!bar) return;
  var num = document.getElementById('pknum');
  var go = document.getElementById('pkgo');
  var clr = document.getElementById('pkclr');
  var st = document.getElementById('pks');
  var boxes = [].slice.call(document.querySelectorAll('ul.live .pk input'));
  var picked = {};
  var DK = 'ld.live.dev', SK = 'ld.live.pick', SD = 'ld.live.saved', SQ = 'ld.live.doubt';

  /* 条目三态只有一处落点：li 的 data-st。上面那段筛选就按它算「已选／存疑」 */
  function markSt(id, v){
    var li = document.querySelector('ul.live li[data-id="' + id + '"]');
    if (!li) return;
    li.setAttribute('data-st', v || '');
    if (window.__ldLiveApply) window.__ldLiveApply();
  }
  function lsGet(k){
    var a = [];
    try { a = JSON.parse(localStorage.getItem(k) || '[]'); } catch(e) { a = []; }
    return Array.isArray(a) ? a : [];
  }
  function lsPut(k, a){ try { localStorage.setItem(k, JSON.stringify(a)); } catch(e) {} }

  function dev(){
    var d = '';
    try { d = localStorage.getItem(DK) || ''; } catch(e) { d = ''; }
    if (!d){
      d = 'd' + Date.now().toString(36) + Math.random().toString(36).slice(2, 10);
      try { localStorage.setItem(DK, d); } catch(e) {}
    }
    return d;
  }
  function save(){
    try { localStorage.setItem(SK, JSON.stringify(Object.keys(picked))); } catch(e) {}
  }
  function restore(){
    var a = [];
    try { a = JSON.parse(localStorage.getItem(SK) || '[]'); } catch(e) { a = []; }
    (a || []).forEach(function(id){ picked[id] = 1; });
  }
  function sync(){
    boxes.forEach(function(b){
      if (picked[b.getAttribute('data-id')]) b.checked = true;
    });
  }
  /* 记过的条目：库里记、本机也记一份，刷新才知道哪几条动过（换设备看库里的那份） */
  function markSaved(ids){
    var a = [];
    try { a = JSON.parse(localStorage.getItem(SD) || '[]'); } catch(e) { a = []; }
    ids.forEach(function(id){ if (a.indexOf(id) < 0) a.push(id); });
    try { localStorage.setItem(SD, JSON.stringify(a)); } catch(e) {}
    ids.forEach(function(id){
      var b = document.querySelector('.pk input[data-id="' + id + '"]');
      if (b && b.parentNode.parentNode) b.parentNode.parentNode.classList.add('pkd');
      markSt(id, 'keep');
    });
  }
  function applySaved(){
    var a = lsGet(SD);
    (a || []).forEach(function(id){
      var b = document.querySelector('.pk input[data-id="' + id + '"]');
      if (b && b.parentNode.parentNode) b.parentNode.parentNode.classList.add('pkd');
      markSt(id, 'keep');
    });
  }
  function paint(){
    var n = Object.keys(picked).length;
    num.textContent = n;
    go.disabled = n === 0;
    bar.hidden = !(n > 0 || st.textContent);
    if (n > 0) document.body.classList.add('has-pk');
    else document.body.classList.remove('has-pk');
  }
  function call(path, body, prefer){
    var h = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY, 'Content-Type': 'application/json'};
    if (prefer) h['Prefer'] = prefer;
    return fetch(SUP + '/rest/v1/' + path, {
      method: 'POST', headers: h,
      body: body === undefined ? '{}' : JSON.stringify(body)
    });
  }
  function total(){
    if (!ON) return;
    call('rpc/live_pick_count').then(function(r){ return r.json(); }).then(function(n){
      st.textContent = '库里共记 ' + (typeof n === 'number' ? n : 0) + ' 条';
      paint();
    }).catch(function(){});
  }
  function mine(){
    if (!ON) return;
    // 库里的函数叫 live_my_picks_full（返回整行，含 item_id）；曾经写成 live_my_picks，
    // 那个函数不存在，接口 404，于是「我记过的」永远回填不上，只能靠本机 localStorage 撑。
    call('rpc/live_my_picks_full', {p_device: dev()}).then(function(r){ return r.json(); }).then(function(rows){
      if (!Array.isArray(rows)) return;
      var ids = [], db = [];
      rows.forEach(function(x){
        if (!x || !x.item_id) return;
        db.push(x);
        if (x.action === 'doubt'){
          markSt(x.item_id, 'doubt');
          if (doubt.indexOf(x.item_id) < 0) doubt.push(x.item_id);
        } else {
          ids.push(x.item_id);
          picked[x.item_id] = 1;
        }
      });
      lsPut(SQ, doubt);
      sync(); save(); paint();
      if (ids.length) markSaved(ids);
    }).catch(function(){});
  }

  /* 存疑：本机先标，再往库里记一条 action=doubt。粗判要回源核的条目走这条线，
     免得跟「已选」混成一堆——已选是定下来的，存疑是还没判完的。 */
  var doubt = lsGet(SQ);
  function dbtFlush(){
    lsPut(SQ, doubt);
    [].forEach.call(document.querySelectorAll('ul.live .dbt'), function(b){
      var id = b.getAttribute('data-id');
      var on = doubt.indexOf(id) >= 0;
      b.classList.toggle('on', on);
      b.textContent = on ? '存疑✓' : '存疑';
      if (on) markSt(id, 'doubt');
    });
  }
  function call1(row){
    return call('live_picks', row).then(function(x){
      if (!x.ok && x.status !== 409) throw new Error('HTTP ' + x.status);
    });
  }
  [].forEach.call(document.querySelectorAll('ul.live .dbt'), function(b){
    b.addEventListener('click', function(){
      var id = b.getAttribute('data-id');
      var i = doubt.indexOf(id);
      if (i >= 0){
        /* 只在本机取消：库里那行删不掉（RLS 只给 insert），如实说，不装作撤回了 */
        doubt.splice(i, 1);
        markSt(id, '');
        dbtFlush();
        st.textContent = '本机取消存疑；库里那条还在（只给 insert，删不了），回源核完在审核台处理。';
        paint();
        return;
      }
      doubt.push(id);
      markSt(id, 'doubt');
      dbtFlush();
      if (!ON){ st.textContent = '本机标了 ' + doubt.length + ' 条存疑（未接库，换设备看不到）'; paint(); return; }
      call1({item_id: id, action: 'doubt', device: dev()})
        .then(function(){ st.textContent = '存疑已记：本机 ' + doubt.length + ' 条'; paint(); })
        .catch(function(err){
          st.textContent = '存疑没写进库：' + (err && err.message ? err.message : '网络不通') + '（本机已标）';
          paint();
        });
    });
  });

  /* 本机存的存疑与记过的一进来就还原成 li 的 data-st，否则筛选会是空的 */
  applySaved();
  doubt.forEach(function(id){ markSt(id, 'doubt'); });
  dbtFlush();

  boxes.forEach(function(b){
    b.addEventListener('change', function(){
      var id = b.getAttribute('data-id');
      if (b.checked) picked[id] = 1; else delete picked[id];
      save(); paint();
    });
  });
  clr.addEventListener('click', function(){
    picked = {}; boxes.forEach(function(b){ b.checked = false; });
    save(); paint();
  });
  go.addEventListener('click', function(){
    var ids = Object.keys(picked);
    if (!ids.length) return;
    go.disabled = true;
    if (!ON){
      st.textContent = '本机记下 ' + ids.length + ' 条（未接库，换设备看不到）';
      markSaved(ids);
      picked = {}; boxes.forEach(function(b){ b.checked = false; });
      save(); paint();
      return;
    }
    var rows = ids.map(function(id){ return {item_id: id, action: 'keep', device: dev()}; });
    // 只做纯 INSERT：本库 RLS 只给 insert，upsert（merge/ignore-duplicates）在 Postgres
    // 侧会撞 RLS 被拒；重复靠 (item_id,device) 唯一键返回 409，碰 409 就逐条补一遍，
    // 已记过的当成功跳过——效果与幂等 upsert 一致，但只用到 insert 权限。
    function once(row){
      return call('live_picks', row).then(function(x){
        if (!x.ok && x.status !== 409) throw new Error('HTTP ' + x.status);
      });
    }
    call('live_picks', rows)
      .then(function(r){
        if (r.ok) return null;
        if (r.status !== 409) throw new Error('HTTP ' + r.status);
        return Promise.all(rows.map(once));
      })
      .then(function(){ return call('rpc/live_pick_count'); })
      .then(function(r){ return r.json(); })
      .then(function(n){
        st.textContent = '这次记了 ' + ids.length + ' 条 · 库里共 ' + (typeof n === 'number' ? n : 0) + ' 条';
        markSaved(ids);
        picked = {};
        boxes.forEach(function(b){ b.checked = false; });
        save(); paint();
      })
      .catch(function(err){
        st.textContent = '没写进去：' + (err && err.message ? err.message : '网络不通') + '（勾选还在本机）';
        go.disabled = false; paint();
      });
  });

  if (!ON){
    st.textContent = '未接库 · 只记本机';
  }
  restore(); sync(); applySaved(); paint(); mine(); total();
})();
</script>
</body>
</html>""" % (CSS, db_total, len(items), ago_text, built or "还没跑过",
              runbar_html(load_run()), warn, "".join(src_rows), "".join(st_btns),
              "".join(trk_btns), "".join(rows), len(items), db_total, json.dumps(pub, ensure_ascii=False))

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
