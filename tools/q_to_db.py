#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 data/banks/*.json 的题库送进统一大库（Supabase REST，纯标准库）。

纪律（与 live_to_db.py 同一套）：
  · 只搬不判：题号 no、题干、选项、答案、topic、tip、answerNote 原样进库，
    a=["C"] 这种数组不在这里翻译成选项文本——判断留给人；
  · 幂等：q_items 以 (bank, no) 为主键 upsert，q_banks 以 id upsert，
    同一份 JSON 跑两遍不会多行、不会改行数；
  · 没凭据就明说"跳过"，不假装成功，退出码 0 但打印 skipped 原因；
  · 失败分四类报：网络不通 / 401 鉴权 / 404 表不存在 / 403 RLS 拒绝。

用法（仓库根目录）：
  python3 tools/q_to_db.py --dry            # 只算行数，不发送
  python3 tools/q_to_db.py                  # 真写
  python3 tools/q_to_db.py --status out.json  # 结果写成 JSON 片段
"""

import argparse
import glob
import json
import os
import ssl
import sys
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BANKS = os.path.join(ROOT, "data", "banks")
BATCH = 200
TIMEOUT = 30


def creds():
    return os.environ.get("SUPABASE_URL", "").rstrip("/"), os.environ.get("SUPABASE_SERVICE_KEY", "")


def bank_row(meta, stats, key):
    """一份 JSON → q_banks 的一行。字段一一对应，不补、不猜。"""
    return {
        "id": key,
        "name": meta.get("name") or key,
        "exam_case": meta.get("case"),
        "source_note": meta.get("source"),
        "note": meta.get("note"),
        "base_no": meta.get("base"),
        "n_total": stats.get("n", 0),
        "n_single": stats.get("s", 0),
        "n_multi": stats.get("m", 0),
        "n_judge": stats.get("j", 0),
        "n_fill": stats.get("f", 0),
        "meta": {"meta": meta, "stats": stats},
    }


def item_rows(key, questions):
    out = []
    for q in questions:
        out.append({
            "bank": key,
            "no": q.get("no"),
            "seq": q.get("seq"),
            "type": q.get("t"),
            "stem": q.get("q") or "",
            "options": q.get("o") if q.get("o") is not None else None,
            "answer": q.get("a") if q.get("a") is not None else None,
            "answer_fmt": q.get("af") or None,
            "topic": q.get("topic") or None,
            "tip": q.get("tip") or None,
            "note": q.get("answerNote") or None,
        })
    return out


def load_all():
    banks, items = [], []
    for f in sorted(glob.glob(os.path.join(BANKS, "*.json"))):
        with open(f, encoding="utf-8") as fh:
            d = json.load(fh)
        meta = d.get("meta") or {}
        stats = d.get("stats") or {}
        key = meta.get("key") or os.path.basename(f)[:-5]
        qs = d.get("questions") or []
        banks.append(bank_row(meta, stats, key))
        items.extend(item_rows(key, qs))
    return banks, items


def post(url, key, path, rows):
    body = json.dumps(rows, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url + "/rest/v1/" + path,
        data=body,
        method="POST",
        headers={
            "apikey": key,
            "Authorization": "Bearer " + key,
            "Content-Type": "application/json",
            "Prefer": "resolution=merge-duplicates,return=minimal",
        },
    )
    ctx = ssl.create_default_context()
    with urllib.request.urlopen(req, timeout=TIMEOUT, context=ctx) as r:
        return r.status


def classify(err):
    """把失败分成四类，报的话不一样。"""
    if isinstance(err, urllib.error.HTTPError):
        code = err.code
        try:
            raw = err.read().decode("utf-8", "replace")
        except Exception:
            raw = ""
        if code == 401:
            return "401 鉴权失败：键不对或已吊销", raw
        if code == 404:
            return "404 表不存在：先去 SQL Editor 跑 dbmerge/q-schema.sql", raw
        if code == 403:
            return "403 被 RLS 拒绝：service_role 的策略/授权没生效", raw
        return "%d 没预料到的状态" % code, raw
    if isinstance(err, urllib.error.URLError):
        return "网络不通：%s" % getattr(err, "reason", err), ""
    return "其它错误：%s" % err, ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true", help="只算行数，不发送")
    ap.add_argument("--status", default="", help="把结果写成 JSON 片段到这里")
    args = ap.parse_args()

    banks, items = load_all()
    res = {"banks": len(banks), "items": len(items), "sent": 0, "ok": False, "msg": ""}
    print("读到 %d 份题库、%d 道题" % (len(banks), len(items)))
    for b in banks:
        n = sum(1 for i in items if i["bank"] == b["id"])
        print("  %-14s 登记 %4d / 实读 %4d  %s" % (b["id"], b["n_total"], n, b["name"]))

    if args.dry:
        res["msg"] = "dry-run，未发送"
        print("\n[dry] 不发送。要真写就去掉 --dry。")
        _finish(res, args.status, 0)

    url, key = creds()
    if not url or not key:
        res["msg"] = "skipped: no-credentials"
        print("\n跳过：没有 SUPABASE_URL / SUPABASE_SERVICE_KEY —— 没写就是没写，不当成功。")
        _finish(res, args.status, 0)

    try:
        post(url, key, "q_banks?on_conflict=id", banks)
        print("\nq_banks 写入 %d 行" % len(banks))
        sent = 0
        for i in range(0, len(items), BATCH):
            chunk = items[i:i + BATCH]
            post(url, key, "q_items?on_conflict=bank,no", chunk)
            sent += len(chunk)
            print("  q_items %d/%d" % (sent, len(items)), end="\r")
        print("\nq_items 写入 %d 行" % sent)
        res.update({"sent": sent, "ok": True, "msg": "ok"})
        print("\n完成：%d 份题库 / %d 道题都进了 public.q_banks、public.q_items" % (len(banks), sent))
        _finish(res, args.status, 0)
    except Exception as e:  # noqa: BLE001
        msg, raw = classify(e)
        res["msg"] = msg
        print("\n失败：%s" % msg)
        if raw:
            print("  服务端原话：%s" % raw[:300])
        _finish(res, args.status, 1)


def _finish(res, status, code):
    if status:
        with open(status, "w", encoding="utf-8") as fh:
            json.dump(res, fh, ensure_ascii=False, indent=1)
        print("结果已写到 %s" % status)
    sys.exit(code)


if __name__ == "__main__":
    main()
