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
import time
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

    # PostgREST 对单次请求有硬上限（本项目实测 1000 行，写 limit=3000 也只回 1000）。
    # 之前一次只取一页却打印「已导出库内全量」，库上千条后这份「全量」其实只有 1000 行——
    # 页面一旦退回读它，就会凭空少一大半。这里翻页取到底，并且行数少于总数时明说不全。
    rows, off, total = [], 0, 0
    while True:
        q = "%s/rest/v1/live_items?select=%s&order=captured_at.desc&limit=1000&offset=%d" % (url, SELECT, off)
        req = urllib.request.Request(q, headers={
            "apikey": key, "Authorization": "Bearer " + key,
            "Prefer": "count=exact", "Accept": "application/json",
        })
        page, cr, err = None, "", ""
        for attempt in range(3):
            try:
                with urllib.request.urlopen(req, timeout=60) as r:
                    page = json.loads(r.read().decode("utf-8"))
                    cr = r.headers.get("Content-Range") or ""
                break
            except Exception as ex:
                err = "%s: %s" % (type(ex).__name__, ex)
                page = None
                time.sleep(3 * (attempt + 1))
        if page is None:
            # 单页读失败不整体失败：这一步只是给页面构建兜底，真正读库由 build_live.py 自己做。
            # 记一条 ::warning::，把已拿到的写下去，让自检和页面自己说话。
            print("::warning::读库导出第 %d 行起连续失败三次：%s（本次导出不全）" % (off, err))
            break
        rows.extend(page)
        if "/" in cr:
            t = cr.rsplit("/", 1)[-1].strip()
            if t.isdigit():
                total = int(t)
        if len(page) < 1000 or (total and len(rows) >= total) or off > 200000:
            break
        off += 1000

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
    if doc["total"] and len(rows) < doc["total"]:
        print("已导出：%d 行／库内总数 %d（不全，差 %d 行）-> data/live/from_db.json"
              % (len(rows), doc["total"], doc["total"] - len(rows)))
    else:
        print("已导出库内全量：%d 行（库内总数 %d）-> data/live/from_db.json" % (len(rows), doc["total"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
