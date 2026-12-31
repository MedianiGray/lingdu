#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从统一大库把全部历史条目拉回本地 feed.json，补上被 KEEP_MAX=600 截掉的那段。

为什么要有这个：采集端一直用 upsert 写库，**库里从来没删过**；但本地 feed.json 曾经写死
「最多 600 条」，两天就把更早的历史挤出本地文件。库是全的、本地是残的，这个脚本负责把两边对齐。

只读库、只写 data/live/feed.json，不动库里的任何一行。

用法（仓库根目录，需要密钥）：
  set -a; . ~/Doubao/实时采集审核台/review.env; set +a
  python3 tools/live_backfill.py            # 全量回填
  python3 tools/live_backfill.py --dry      # 只看能拉多少条，不写
"""

import argparse
import json
import os
import ssl
import sys
import urllib.request
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "live", "feed.json")
CST = timezone(timedelta(hours=8))
PAGE = 1000


def now():
    return datetime.now(CST)


def iso(d):
    return d.isoformat(timespec="seconds")


def creds():
    """密钥来源与 build_live_pages 一致：先 data/live/db.json，再环境变量。"""
    env = {}
    p = os.path.join(ROOT, "data", "live", "db.json")
    if os.path.exists(p):
        try:
            env = json.load(open(p, encoding="utf-8"))
        except Exception:
            env = {}
    url = (env.get("url") or os.environ.get("SUPABASE_URL") or "").rstrip("/")
    key = env.get("key") or os.environ.get("SUPABASE_SERVICE_KEY") or ""
    return url, key


def fetch_all(url, key):
    rows, off, total = [], 0, 0
    ctx = ssl.create_default_context()
    while True:
        q = (url + "/rest/v1/live_items?select=id,src,src_name,title,url,published_at,"
             "captured_at,gist,stance,state&order=captured_at.desc&limit=%d&offset=%d" % (PAGE, off))
        req = urllib.request.Request(q, headers={
            "apikey": key, "Authorization": "Bearer " + key, "Prefer": "count=exact"})
        with urllib.request.urlopen(req, timeout=60, context=ctx) as r:
            got = json.load(r)
            cr = r.headers.get("Content-Range") or ""
        try:
            total = int(cr.split("/")[-1])
        except Exception:
            total = total or 0
        rows.extend(got)
        if len(got) < PAGE:
            break
        off += PAGE
    return rows, total


def beijing_day(g):
    """把 UTC 时间戳算成北京时间的那一天（YYYY-MM-DD）。"""
    if not g:
        return ""
    try:
        t = g.replace("Z", "+00:00")
        # 本文件第 23 行 from datetime import datetime 已把名字 datetime 绑成类，
        # 写成 datetime.datetime 会抛 AttributeError 而悄悄落到兜底分支（之前就栽在这）。
        dt = datetime.fromisoformat(t)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return (dt + timedelta(hours=8)).strftime("%Y-%m-%d")
    except Exception:
        return g[:10]


def to_feed_item(r):
    """库行 → feed 条目，字段口径按 live_to_db.row_of 反过来写。"""
    return {
        "id": r.get("id"),
        "s": r.get("src") or "",
        "a": r.get("src_name") or "",
        "t": r.get("title") or "",
        "u": r.get("url") or "",
        "at": r.get("published_at") or "",
        "g": r.get("captured_at") or "",
        "w": r.get("gist") or "",
        "lv": r.get("stance") or "事实",
        "st": r.get("state") or "pending",
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    args = ap.parse_args()

    url, key = creds()
    if not (url and key):
        print("没有密钥：先 source review.env，或把 url/key 写进 data/live/db.json")
        return 2

    rows, total = fetch_all(url, key)
    print("库里 %d 条，读到 %d 条" % (total, len(rows)))
    if total and len(rows) < total:
        print("⚠ 没读全，先不写，免得把本地已有的条目冲掉")
        return 3

    items = [to_feed_item(r) for r in rows]
    items = [i for i in items if i.get("id")]

    # 库里没有的「去向」不该被抹掉：本地已有的 k（去向）比库里的 state 更细
    old = {}
    if os.path.exists(OUT):
        try:
            od = json.load(open(OUT, encoding="utf-8"))
            for it in od.get("items") or []:
                old[it.get("id")] = it
        except Exception:
            old = {}
    kept_k = 0
    for it in items:
        p = old.get(it["id"])
        if p and p.get("k"):
            it["k"] = p["k"]
            kept_k += 1
            if p.get("st") and p["st"] != "pending":
                it["st"] = p["st"]
    print("保留本地已定去向 %d 条" % kept_k)

    # 时间戳用于排序 / 后续 KEEP 判断
    for it in items:
        ts = it.get("at") or it.get("g") or ""
        try:
            d = datetime.fromisoformat(ts.replace("Z", "+00:00"))
            if d.tzinfo is None:
                d = d.replace(tzinfo=CST)
            it["ts"] = int(d.timestamp())
        except Exception:
            it["ts"] = 0
    items.sort(key=lambda x: x.get("ts", 0), reverse=True)

    days = {}
    for it in items:
        # 按北京时间算归属日：库里存的是 UTC，页面上的「按日期」也是按北京时间分桶的，
        # 这里若直接截 UTC 字符串，会报出比页面多一天的「12-26」，两边对不上。
        d = beijing_day(it.get("g"))
        if d:
            days[d] = days.get(d, 0) + 1
    print("日期范围：%s ~ %s（%d 天）" % (
        min(days) if days else "-", max(days) if days else "-", len(days)))
    for d in sorted(days):
        print("   %s  %d 条" % (d, days[d]))

    if args.dry:
        print("（--dry，不写盘）")
        return 0

    # 源表沿用旧文件（里面是各源的 id/name/type），条数 n 按回填后的实际分布重算
    sources = []
    meta = {}
    try:
        raw = json.load(open(os.path.join(ROOT, "data/live/sources.json"), encoding="utf-8"))
        for x in (raw.get("sources") or raw):
            if isinstance(x, dict) and x.get("id"):
                meta[x["id"]] = x
    except Exception:
        pass
    try:
        old = json.load(open(OUT, encoding="utf-8"))
        if isinstance(old.get("sources"), list):
            sources = [dict(x) for x in old["sources"] if isinstance(x, dict)]
    except Exception:
        pass
    cnt = {}
    for it in items:
        cnt[it.get("s")] = cnt.get(it.get("s"), 0) + 1
    if not sources:
        # 没有旧源表时，从 sources.json 取回真实源名与类型，别让页面上的「来源」退化成 id
        sources = [{"id": k, "name": (meta.get(k) or {}).get("name") or k,
                    "type": (meta.get(k) or {}).get("type") or "",
                    "st": "ok", "n": v, "err": ""}
                   for k, v in sorted(cnt.items())]
    for x in sources:
        x["n"] = cnt.get(x.get("id"), x.get("n", 0))
        m = meta.get(x.get("id")) or {}
        if m.get("name"):
            x["name"] = m["name"]
        if m.get("type"):
            x["type"] = m["type"]
    feed = {
        "built": iso(now()),
        "count": len(items),
        "fresh": 0,
        # sources 必须是 [{id,name,type,st,n,err}] 结构，build_live.py 要按 s.get("st") 判断哪些源异常；
        # 早先这里写成一句说明字符串，直接把 rebuild 打断（AttributeError: 'str' object has no attribute 'get'）。
        "sources": sources,
        "sources": sources,
        "items": items,
    }
    tmp = OUT + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(feed, f, ensure_ascii=False, indent=1)
    os.replace(tmp, OUT)
    print("写好 %s（%d 条，%.1f MB）" % (
        os.path.relpath(OUT, ROOT), len(items), os.path.getsize(OUT) / 1048576))
    return 0


if __name__ == "__main__":
    sys.exit(main())
