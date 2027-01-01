#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把「这一轮到底是谁跑的、跑成什么样」记成 data/live/run.json。

为什么要有这个文件：
  feed.json 里的 built 字段只能说明「这份数据是什么时候生成的」，说明不了「定时任务有没有真的跑」。
  本地手动跑一次也会更新 built，页面照样写「最近抓取 xx:xx」——那就把本地当成定时的了。
  所以运行证据单独记一份：触发方式、GitHub run id、采集条数、入库结果，一个都不许推断。

用法：
  python3 tools/live_runlog.py            # 读环境变量 + feed.json + data/live/db.json，写 run.json
  本地跑没有 GITHUB_* 变量时，trigger 记 local，并显式标出「这一份不是定时任务跑的」。
"""

import json
import os
from datetime import datetime, timedelta, timezone

CST = timezone(timedelta(hours=8))  # 站点读者在北京时间；别让 runner 用 UTC 写

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FEED = os.path.join(ROOT, "data", "live", "feed.json")
DB = os.path.join(ROOT, "data", "live", "db.json")
OUT = os.path.join(ROOT, "data", "live", "run.json")


def main():
    feed = json.load(open(FEED, encoding="utf-8"))
    event = os.environ.get("GITHUB_EVENT_NAME") or "local"
    run_id = os.environ.get("GITHUB_RUN_ID") or ""
    repo = os.environ.get("GITHUB_REPOSITORY") or ""
    server = os.environ.get("GITHUB_SERVER_URL") or "https://github.com"
    sha = os.environ.get("GITHUB_SHA") or ""

    db = {}
    if os.path.exists(DB):
        try:
            db = json.load(open(DB, encoding="utf-8"))
        except Exception:
            db = {"state": "unreadable", "detail": "data/live/db.json 解析失败"}

    srcs = feed.get("sources") or []
    rec = {
        "at": datetime.now(CST).isoformat(timespec="seconds"),
        "trigger": event,
        "scheduled": event == "schedule",
        "run_id": run_id,
        "run_url": ("%s/%s/actions/runs/%s" % (server, repo, run_id)) if (repo and run_id) else "",
        "sha": sha[:12],
        "collected": {"count": feed.get("count", 0), "fresh": feed.get("fresh", 0),
                      "sources_ok": sum(1 for s in srcs if s.get("st") == "ok"),
                      "sources_bad": sum(1 for s in srcs if s.get("st") not in ("ok",))},
        "db": {"state": db.get("state", "not-run"), "want": db.get("want", 0),
               "written": db.get("written", 0), "detail": db.get("detail", "")},
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(rec, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    # run.json 只留最近一轮，看不出「定时轮到底命中没有」。
    # 这里再追加一行流水（按 run_id 去重、只留最近 300 行），
    # 仓库自己就能回答「过去几小时的轮次分别是 schedule 还是 push」——
    # 不必去 Actions 页面看，也不必依赖任何外部接口。
    hist = os.path.join(ROOT, "data", "live", "runs.jsonl")
    lines = []
    if os.path.exists(hist):
        try:
            lines = [ln for ln in open(hist, encoding="utf-8").read().splitlines() if ln.strip()]
        except Exception:
            lines = []
    brief = {k: rec[k] for k in ("at", "trigger", "scheduled", "run_id", "sha", "collected", "db")}
    try:
        if lines and json.loads(lines[-1]).get("run_id") == rec["run_id"]:
            lines[-1] = json.dumps(brief, ensure_ascii=False)
        elif not lines or json.loads(lines[-1]).get("run_id") != rec["run_id"]:
            lines.append(json.dumps(brief, ensure_ascii=False))
    except Exception:
        lines.append(json.dumps(brief, ensure_ascii=False))
    open(hist, "w", encoding="utf-8", newline="\n").write("\n".join(lines[-300:]) + "\n")
    print(json.dumps(rec, ensure_ascii=False))


if __name__ == "__main__":
    main()
