#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把数据库里「本人签过的去向」回灌进 data/live/feed.json 的 k 字段。

完整链路：
  live_collect.py → data/live/feed.json（只收）
  → live_to_db.py → public.live_items（state=pending，decided_* 永不写）
  → 本机审核台（reviewer）逐条签 state=ok / rejected
  → 本脚本：拉 state <> pending 的 id/state/decided_at，回灌 feed.json 的 k
  → build_live.py 重建页面，页面上「去向」从「待定」变成「留 · 12-27」

纪律（与作业单同一套）：
  · 只读库、只写 feed.json 的 k，任何采集字段（t/u/at/w/lv）一个字节都不动；
  · 库里有、feed 里没有的 id 直接忽略（那一轮已经滚走了）；
  · feed 里有、库里没有的 id 保持原样（可能是手写去向，不覆盖）；
  · 没配密钥就跳过、退出码 0，如实打印 skipped，不假装同步成功；
  · 幂等：同一条回灌两遍，feed.json 不变。

用法（仓库根目录）：
  python3 tools/live_review_sync.py --dry
  python3 tools/live_review_sync.py
  python3 tools/live_review_sync.py --status data/live/review.json

环境变量：
  SUPABASE_URL / SUPABASE_SERVICE_KEY / SUPABASE_TABLE（默认 live_items）
"""

import argparse
import json
import os
import ssl
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

CST = timezone(timedelta(hours=8))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FEED = os.path.join(ROOT, "data", "live", "feed.json")
LIMIT = 5000
TIMEOUT = 25


def now():
    return datetime.now(CST).isoformat(timespec="seconds")


def k_of(state, decided_at):
    """库里的 state → 页面上「去向：」后面那串字。留 / 弃 + 签的日期。"""
    label = "留" if state == "ok" else "弃"
    if decided_at:
        try:
            d = datetime.fromisoformat(str(decided_at).replace("Z", "+00:00"))
            if d.tzinfo is not None:
                d = d.astimezone(CST)
            return [label + " · " + d.strftime("%m-%d")]
        except Exception:
            pass
    return [label]


def fetch_decided(url, key, table):
    q = ("%s/rest/v1/%s?select=id,state,decided_at&state=neq.pending"
         "&order=decided_at.desc&limit=%d") % (url, table, LIMIT)
    req = urllib.request.Request(q, method="GET")
    req.add_header("apikey", key)
    req.add_header("Authorization", "Bearer " + key)
    req.add_header("Accept", "application/json")
    ctx = ssl.create_default_context()
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT, context=ctx) as r:
            return json.loads(r.read().decode("utf-8")), ""
    except urllib.error.HTTPError as e:
        body = (e.read() or b"").decode("utf-8", "replace")[:300]
        if e.code == 401:
            return None, "鉴权失败 401（key 不对或已轮换）"
        if e.code == 404:
            return None, "表不存在 404（先建 public.%s）" % table
        if e.code == 403:
            return None, "RLS 拒绝 403：%s" % body
        return None, "HTTP %s：%s" % (e.code, body)
    except Exception as e:
        return None, "网络不通：%s: %s" % (type(e).__name__, e)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true", help="只打印会改什么，不落盘")
    ap.add_argument("--status", help="把结果写到这个路径（JSON 片段）")
    a = ap.parse_args()

    if not os.path.exists(FEED):
        raise SystemExit("缺少 data/live/feed.json，先跑 python3 tools/live_collect.py")

    feed = json.load(open(FEED, encoding="utf-8"))
    items = feed.get("items") or []

    url = (os.environ.get("SUPABASE_URL") or "").rstrip("/")
    key = os.environ.get("SUPABASE_SERVICE_KEY") or ""
    table = os.environ.get("SUPABASE_TABLE") or "live_items"

    result = {"at": now(), "table": table, "decided": 0, "applied": 0,
              "state": "", "detail": ""}

    if not url or not key:
        result.update(state="skipped", detail="no-credentials：没配 SUPABASE_URL / SUPABASE_SERVICE_KEY")
        print(json.dumps(result, ensure_ascii=False))
        return 0

    rows, err = fetch_decided(url, key, table)
    if rows is None:
        result.update(state="fail", detail=err)
        print(json.dumps(result, ensure_ascii=False))
        return 1

    decided = {}
    for r in rows:
        iid = r.get("id")
        if iid:
            decided[str(iid)] = r

    result["decided"] = len(decided)
    changed = 0
    for it in items:
        iid = str(it.get("id") or "")
        r = decided.get(iid) if iid else None
        mine = (it.get("kv") == "db")   # 这个 k 是本脚本写的（不是手写的）

        if r:
            want = k_of(r.get("state"), r.get("decided_at"))
            if (it.get("k") or []) != want:
                it["k"] = want
                changed += 1
            if it.get("kv") != "db":
                it["kv"] = "db"          # 打标记，便于本人撤销后同步清掉
                changed += 1
        elif mine:
            # 库里已经回到 pending（或这条已不在库），把脚本写过的 k 收回去
            if it.pop("k", None) is not None:
                changed += 1
            it.pop("kv", None)
            changed += 1

    result["applied"] = changed
    result.update(state="ok", detail="库里已签 %d 条，本轮改动 %d 条" % (len(decided), changed))

    if changed and not a.dry:
        with open(FEED, "w", encoding="utf-8", newline="\n") as fp:
            json.dump(feed, fp, ensure_ascii=False, indent=1)

    print(json.dumps(result, ensure_ascii=False))
    if a.status:
        os.makedirs(os.path.dirname(a.status), exist_ok=True)
        json.dump(result, open(a.status, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
