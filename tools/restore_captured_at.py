#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把被改写过的 captured_at 复原到 git 历史里的原值。

为什么需要：
  早期 live_to_db.py 用 Prefer: resolution=merge-duplicates，每批都带着 captured_at，
  Postgres 就把重遇记录的时间改成「现在」。记录一条没丢，但「这条什么时候采的」
  被整体往后推，归档日随之搬家（12-31 从 471 条掉到 326 条、01-01 涨到 172 条）。
  写层已改成 ignore-duplicates，漂移不再新增；已经写过的那批得按证据回写。

证据从哪来：
  提交历史里的 data/live/feed.json 是当时的快照，每条带 g = 采集时间（带 +08:00）。
  取漂移发生之前最近的一版作基线，只回写「库内比基线更晚」的那些行；
  库内比基线更早的一律不动（那说明基线本身已经不是最早的证据）。

用法：
  python3 tools/restore_captured_at.py --from 2a4b1847 --dry   # 只看会改哪些
  python3 tools/restore_captured_at.py --from 2a4b1847         # 真写回
密钥来源：SUPABASE_URL / SUPABASE_SERVICE_KEY（或 --env 指定 review.env）
"""
import argparse
import json
import os
import subprocess
import sys
import urllib.request
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BATCH = 50


def conf(env_path=None):
    url = os.environ.get("SUPABASE_URL", "")
    key = os.environ.get("SUPABASE_SERVICE_KEY", "")
    if (not url or not key) and env_path and os.path.exists(env_path):
        for line in open(env_path, encoding="utf-8"):
            line = line.strip()
            if line.startswith("export "):
                line = line[7:]
            if "=" not in line or line.startswith("#"):
                continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
        url = os.environ.get("SUPABASE_URL", "")
        key = os.environ.get("SUPABASE_SERVICE_KEY", "")
    if not url or not key:
        raise SystemExit("缺 SUPABASE_URL / SUPABASE_SERVICE_KEY")
    return url.rstrip("/"), key


def T(s):
    s = (s or "").replace("Z", "+00:00").replace(" ", "T")
    try:
        return datetime.fromisoformat(s).astimezone(timezone.utc)
    except Exception:
        return None


def baseline(rev):
    """从 git 历史取快照，返回 {id: captured_at 原文}"""
    raw = subprocess.run(["git", "-C", ROOT, "show", "%s:data/live/feed.json" % rev],
                         capture_output=True, text=True, check=True).stdout
    d = json.loads(raw)
    items = d.get("items") if isinstance(d, dict) else d
    out = {}
    for it in items or []:
        if it.get("id") and it.get("g"):
            out[it["id"]] = it["g"]
    return out


def fetch_db(url, key):
    out, off = [], 0
    while True:
        u = "%s/rest/v1/live_items?select=id,captured_at&order=id&limit=1000&offset=%d" % (url, off)
        req = urllib.request.Request(u, headers={"apikey": key, "Authorization": "Bearer " + key})
        rows = json.load(urllib.request.urlopen(req, timeout=60))
        out += rows
        if len(rows) < 1000:
            break
        off += 1000
    return out


def patch(url, key, rid, iso):
    body = json.dumps({"captured_at": iso}).encode("utf-8")
    req = urllib.request.Request(
        "%s/rest/v1/live_items?id=eq.%s" % (url, rid), data=body, method="PATCH",
        headers={"apikey": key, "Authorization": "Bearer " + key,
                 "Content-Type": "application/json", "Prefer": "return=minimal"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="rev", default="", help="基线提交号（漂移发生前那一版 feed.json）")
    ap.add_argument("--env", default="/home/user/Doubao/实时采集审核台/review.env")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    if not a.rev:
        raise SystemExit("必须给 --from <提交号>：不指定基线就不许动库里的时间")
    url, key = conf(a.env)
    base = baseline(a.rev)
    db = fetch_db(url, key)
    drift, ok = [], 0
    for r in db:
        rid = r["id"]
        if rid not in base:
            continue
        old, cur = T(base[rid]), T(r["captured_at"])
        if old is None or cur is None:
            continue
        if abs((cur - old).total_seconds()) < 1:
            ok += 1
        elif cur > old:
            drift.append((rid, old.isoformat(), cur.isoformat(),
                          int((cur - old).total_seconds())))
    print("基线 %s：%d 条 / 库内 %d 条 / 时间一致 %d 条 / 被往后推 %d 条"
          % (a.rev, len(base), len(db), ok, len(drift)))
    if not drift:
        print("没有需要复原的行")
        return
    worst = max(d[3] for d in drift)
    print("最大偏移 %.1f 小时；样本 3 条：" % (worst / 3600.0))
    for d in drift[:3]:
        print("  %s  %s -> %s" % (d[0], d[1][:19], d[2][:19]))
    if a.dry:
        print("（dry，未写盘）")
        return
    done = fail = 0
    for i in range(0, len(drift), BATCH):
        for rid, old, cur, _ in drift[i:i + BATCH]:
            try:
                if patch(url, key, rid, old) in (200, 204):
                    done += 1
                else:
                    fail += 1
            except Exception as e:
                fail += 1
                print("  写回失败 %s：%s" % (rid, e))
        print("  进度 %d/%d" % (min(i + BATCH, len(drift)), len(drift)))
    print("复原完成：成功 %d 条 / 失败 %d 条" % (done, fail))
    if fail:
        sys.exit(3)


if __name__ == "__main__":
    main()
