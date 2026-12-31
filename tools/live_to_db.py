#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 data/live/feed.json 的条目送进数据库（Supabase REST，纯标准库）。

设计约束（跟作业单同一套纪律）：
  · 只搬「收」到的字段，不生成判断：state 一律 pending，decided_by / decided_at 永远不写，
    去向只能本人签，机器不代签；
  · 幂等：以 id（采集器算的稳定键）为主键 upsert，同一轮跑两遍不会多出条目；
  · 不阻塞：没配 SUPABASE_URL / SUPABASE_SERVICE_KEY 就跳过，退出码 0，并在 run.json 里如实记
    "skipped: no-credentials"——不能因为没配库就假装入库成功；
  · 失败要说清楚是哪一类：网络不通 / 鉴权 401 / 表不存在 404 / RLS 拒绝 403，分开报。

用法（仓库根目录）：
  python3 tools/live_to_db.py --dry        # 只打印会写什么，不发送
  python3 tools/live_to_db.py              # 真写；没有凭据则跳过
  python3 tools/live_to_db.py --status out # 把结果写成 JSON 片段（workflow 用来记 run.json）

环境变量：
  SUPABASE_URL           例如 https://xxxx.supabase.co
  SUPABASE_SERVICE_KEY   service_role 键（写库用它；anon 键受 RLS 限制，默认写不进去）
  SUPABASE_TABLE         默认 live_items（在 public schema）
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

BATCH = 100
TIMEOUT = 25


def now():
    return datetime.now(CST).isoformat(timespec="seconds")


def row_of(it):
    """feed 的一条 → 库里的一行。字段一一对应，不补、不猜、不改写。"""
    return {
        "id": it.get("id"),
        "src": it.get("s"),
        "src_name": it.get("a"),
        "title": it.get("t"),
        "url": it.get("u"),
        "published_at": it.get("at"),
        "captured_at": it.get("g"),
        "gist": it.get("w"),
        "stance": it.get("lv") or "事实",
        "state": "pending",
        # decided_by / decided_at 故意留空：去向由本人签
    }


def post(url, key, table, rows):
    body = json.dumps(rows, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url + "/rest/v1/" + table, data=body, method="POST")
    req.add_header("apikey", key)
    req.add_header("Authorization", "Bearer " + key)
    req.add_header("Content-Type", "application/json")
    # 冲突时整行不动、只插新行。
    # 不能用 merge-duplicates：它会把 captured_at 覆盖成本次抓取时间（历史分桶随采集漂移到今天），
    # 还会把 state 重置回 pending（审核结论被覆盖）。ignore-duplicates 保住首次入库的一切。
    req.add_header("Prefer", "resolution=ignore-duplicates,return=representation")
    ctx = ssl.create_default_context()
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT, context=ctx) as r:
            raw = r.read() or b"[]"
            # ignore-duplicates 下，返回体只含真正插进去的行；已存在的行不回吐
            try:
                back = json.loads(raw.decode("utf-8"))
                new = len(back) if isinstance(back, list) else 0
            except Exception:
                new = 0
            return r.status, "", new
    except urllib.error.HTTPError as e:
        return e.code, (e.read() or b"").decode("utf-8", "replace")[:300], 0
    except Exception as e:  # 网络层
        return 0, "%s: %s" % (type(e).__name__, e), 0


def classify(code, msg):
    if code in (200, 201, 204):
        return "ok"
    if code == 401:
        return "鉴权失败 401（key 不对或已轮换）"
    if code == 403:
        return "RLS 拒绝 403（这张表没给 service_role 写权限，或用了 anon 键）"
    if code == 404:
        return "表不存在 404（先跑 data/live/schema.sql 建 public.live_items）"
    if code == 0:
        return "网络不通：%s" % msg
    return "HTTP %s：%s" % (code, msg)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--status", help="把结果写到这个路径（JSON）")
    a = ap.parse_args()

    feed = json.load(open(FEED, encoding="utf-8"))
    items = feed.get("items") or []
    rows = [row_of(it) for it in items if it.get("id")]

    url = (os.environ.get("SUPABASE_URL") or "").rstrip("/")
    key = os.environ.get("SUPABASE_SERVICE_KEY") or ""
    table = os.environ.get("SUPABASE_TABLE") or "live_items"

    result = {
        "at": now(),
        "table": table,
        "want": len(rows),
        "written": 0,
        "new": 0,
        "state": "",
        "detail": "",
    }

    if a.dry:
        result.update(state="dry-run", detail="只打印，不发送")
        print(json.dumps(rows[:2], ensure_ascii=False, indent=1))
    elif not url or not key:
        # 没配库：如实记，不算成功，也不能算失败到阻塞采集
        result.update(state="skipped", detail="no-credentials：没配 SUPABASE_URL / SUPABASE_SERVICE_KEY")
    else:
        total = 0
        fresh = 0
        for i in range(0, len(rows), BATCH):
            code, msg, new = post(url, key, table, rows[i:i + BATCH])
            if code not in (200, 201, 204):
                result.update(state="fail", detail=classify(code, msg))
                break
            total += len(rows[i:i + BATCH])
            fresh += new
        else:
            result.update(state="ok", written=total, new=fresh, detail="")

    print(json.dumps(result, ensure_ascii=False))
    if a.status:
        os.makedirs(os.path.dirname(a.status), exist_ok=True)
        json.dump(result, open(a.status, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    # 只有真失败才非零退出；没配凭据是「跳过」，不拖垮定时任务
    return 1 if result["state"] == "fail" else 0


if __name__ == "__main__":
    sys.exit(main())
