#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把统一大库里的 live_items 全量导出成 data/live/from_db.json，供同一次运行里的页面构建使用。

为什么要有这一步（不是多余的一跳）：
  Actions 里「入库」这一步拿得到服务端密钥（实测 db.json 写 state=ok / written=345），
  但「重建页面」这一步在线上实测拿不到（页面 meta 直接报 SUPABASE_SERVICE_KEY 为空），
  同一份 workflow、同一个 secret 表达式，两步表现不一致——这个坑不再钻。
  做法改为：在确实拿得到密钥的入库步骤之后，立刻把库内全量落成一个本地文件，
  页面构建优先读它；读不到文件再退回 HTTP 直读，再退回 feed.json 快照，逐级标记来源。

用法：
  SUPABASE_URL=... SUPABASE_SERVICE_KEY=... python3 tools/live_export_db.py
退出码：0 成功或没配密钥（写 skipped，不阻断）；读库失败退出 2（让工作流知道这次没落到文件）。
"""

import json
import os
import sys
import urllib.request
from datetime import datetime, timedelta, timezone

CST = timezone(timedelta(hours=8))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "live", "from_db.json")

SELECT = ("id,src,src_name,title,url,published_at,captured_at,gist,stance,state")
LIMIT = 3000


def main():
    url = (os.environ.get("SUPABASE_URL") or "").rstrip("/")
    key = (os.environ.get("SUPABASE_SERVICE_KEY") or os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
           or os.environ.get("SUPABASE_KEY") or "").strip()
    if not url or not key:
        print("没配 SUPABASE_URL / SUPABASE_SERVICE_KEY，本轮不导出（页面会退回快照）")
        return 0

    q = "%s/rest/v1/live_items?select=%s&order=captured_at.desc&limit=%d" % (url, SELECT, LIMIT)
    req = urllib.request.Request(q, headers={
        "apikey": key, "Authorization": "Bearer " + key,
        "Prefer": "count=exact", "Accept": "application/json",
    })
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            rows = json.loads(r.read().decode("utf-8"))
            cr = r.headers.get("Content-Range") or ""
    except Exception as ex:
        print("读库导出失败：%s" % ex)
        return 2

    total = 0
    if "/" in cr:
        t = cr.rsplit("/", 1)[-1].strip()
        if t.isdigit():
            total = int(t)

    doc = {
        "at": datetime.now(CST).isoformat(timespec="seconds"),
        "table": "live_items",
        "total": total or len(rows),
        "count": len(rows),
        "items": rows,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fp:
        json.dump(doc, fp, ensure_ascii=False)
    print("已导出库内全量：%d 行（库内总数 %d）-> data/live/from_db.json" % (len(rows), doc["total"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
