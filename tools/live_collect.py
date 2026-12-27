#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""定时采集：把几个公开源的新条目抓回来，按固定字段规范化，落成一份 feed.json。

只做「收 + 记事实」，不做「判去向」：
  · 抓到的标题、链接、发布时间、来源 —— 是事实，原样记，不改写；
  · 去向三元（形式可借 / 做法可借 / 题材只看不跟）—— 机器不代签，一律 st=pending。

用法（仓库根目录）：
  python3 tools/live_collect.py            # 抓一遍，写 data/live/feed.json
  python3 tools/live_collect.py --dry      # 只打印，不写文件
  python3 tools/live_collect.py --only hn  # 只抓某个源

字段口径跟参考库作业单一致：
  t 标题（超 70 字截断加…）  a 来源  u 链接  at 发布时间  g 抓取时间
  w 摘要（照录原文，去标签，≤160 字）  k 去向（空，待定）  lv 档位  st 状态
"""

import argparse
import hashlib
import html
import json
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "data", "live", "sources.json")
OUT = os.path.join(ROOT, "data", "live", "feed.json")
CST = timezone(timedelta(hours=8))

KEEP_DAYS = 30      # 历史保留天数
KEEP_MAX = 600      # 历史最多条数
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/122.0 Safari/537.36")

TAG = re.compile(r"<[^>]+>")
WS = re.compile(r"\s+")


def now():
    return datetime.now(CST)


def iso(d):
    return d.astimezone(CST).strftime("%Y-%m-%dT%H:%M:%S+08:00")


def fetch(url, timeout=25):
    """抓一页，返回 (bytes, 编码)。带 gzip 与超时；失败抛异常，由调用方记档。"""
    req = urllib.request.Request(url, headers={
        "User-Agent": UA,
        "Accept": "*/*",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    })
    ctx = ssl.create_default_context()
    with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
        raw = r.read()
        if r.headers.get("Content-Encoding") == "gzip":
            import gzip
            raw = gzip.decompress(raw)
        cs = r.headers.get_content_charset()
    if not cs:
        head = raw[:2000].decode("ascii", "ignore").lower()
        m = re.search(r'charset=["\']?([a-z0-9-]+)', head)
        cs = m.group(1) if m else "utf-8"
    if cs.lower() in ("gb2312", "gbk", "gb18030"):
        cs = "gb18030"
    return raw, cs


TAIL = re.compile(r"(查看全文|阅读全文|阅读原文|点击查看|Read more|Continue reading|查看原文)[\s»>…\.]*$", re.I)


def clean(s, limit=160):
    s = TAG.sub(" ", s or "")
    s = html.unescape(s)
    s = WS.sub(" ", s).strip()
    s = TAIL.sub("", s).strip()
    if limit and len(s) > limit:
        s = s[:limit].rstrip() + "…"
    return s


def parse_time(v):
    """RSS 是 RFC822、Atom 是 ISO、页面是 2026-12-26。统一成 +08:00 的 ISO，认不出就留空。"""
    v = (v or "").strip()
    if not v:
        return ""
    for fn in (lambda x: parsedate_to_datetime(x),
               lambda x: datetime.fromisoformat(x.replace("Z", "+00:00"))):
        try:
            d = fn(v)
            if d.tzinfo is None:
                d = d.replace(tzinfo=CST)
            return iso(d)
        except Exception:
            pass
    m = re.match(r"(20\d{2})[-/年](\d{1,2})[-/月](\d{1,2})", v)
    if m:
        return "%s-%02d-%02dT00:00:00+08:00" % (m.group(1), int(m.group(2)), int(m.group(3)))
    return ""


def ts_of(it):
    for k in ("at", "g"):
        v = it.get(k) or ""
        try:
            d = datetime.fromisoformat(v.replace("Z", "+00:00"))
            if d.tzinfo is None:
                d = d.replace(tzinfo=CST)
            return d.timestamp()
        except Exception:
            pass
    return 0.0


def cut(s, n=70):
    s = WS.sub(" ", (s or "")).strip()
    return s if len(s) <= n else s[:n].rstrip() + "…"


def key(url):
    return hashlib.sha1((url or "").encode("utf-8")).hexdigest()[:12]


def mk(url, title, src_id, src_name, when=None, summ=""):
    """一条规范化记录。lv=事实：标题/链接/时间/摘要都是照录，没有推断成分。"""
    return {
        "id": key(url),
        "t": cut(title),
        "a": src_name,
        "s": src_id,
        "u": url,
        "at": parse_time(when),
        "g": iso(now()),
        "w": clean(summ, 160),
        "k": [],
        "lv": "事实",
        "st": "pending",
        "ts": int(ts_of({"at": parse_time(when)})),
    }


# ---------------- 各类型解析 ----------------

def p_rss(raw, cs, src, limit):
    txt = raw.decode(cs, "replace")
    txt = re.sub(r"^\s*<\?xml[^>]*\?>", "", txt).strip()
    try:
        root = ET.fromstring(txt)
    except ET.ParseError:
        # 有些源声明与实际编码不符，退回宽松方式
        root = ET.fromstring(txt.encode("utf-8"))
    out = []
    for it in root.iter():
        if not it.tag.lower().endswith("item") and not it.tag.lower().endswith("entry"):
            continue
        title = link = pub = desc = ""
        for ch in it:
            tag = ch.tag.lower().split("}")[-1]
            if tag == "title":
                title = ch.text or ""
            elif tag == "link":
                link = (ch.text or "").strip() or ch.attrib.get("href", "")
            elif tag in ("pubdate", "published", "updated", "date"):
                pub = (ch.text or "").strip()
            elif tag in ("description", "summary", "encoded", "content"):
                desc = desc or (ch.text or "")
        if not link or not title:
            continue
        out.append(mk(link, title, src["id"], src["name"], pub, desc))
        if len(out) >= limit:
            break
    return out


def p_hn(raw, cs, src, limit):
    data = json.loads(raw.decode("utf-8", "replace"))
    out = []
    for h in data.get("hits", [])[:limit]:
        url = h.get("url") or ("https://news.ycombinator.com/item?id=" + str(h.get("objectID", "")))
        title = h.get("title") or h.get("story_title") or ""
        if not url or not title:
            continue
        pts = h.get("points")
        cmt = h.get("num_comments")
        meta = "；".join(x for x in (
            ("%s 点" % pts) if pts is not None else "",
            ("%s 条讨论" % cmt) if cmt is not None else "",
            ("作者 " + h.get("author")) if h.get("author") else "",
        ) if x)
        out.append(mk(url, title, src["id"], src["name"], h.get("created_at", ""), meta))
    return out


def p_gh(raw, cs, src, limit):
    data = json.loads(raw.decode("utf-8", "replace"))
    out = []
    for r in data.get("items", [])[:limit]:
        url = r.get("html_url")
        if not url:
            continue
        meta = "★%s · fork %s · %s" % (r.get("stargazers_count"),
                                        r.get("forks_count"), r.get("language") or "未标注语言")
        if r.get("description"):
            meta += " · " + r["description"]
        out.append(mk(url, r.get("full_name") or r.get("name") or "", src["id"], src["name"],
                      r.get("pushed_at", ""), meta))
    return out


def p_govcn(raw, cs, src, limit):
    """政府网列表页没有 RSS：按 li > a 抓，日期从同段文本里取。"""
    txt = raw.decode(cs, "replace")
    out = []
    seen = set()
    for m in re.finditer(r'<a[^>]+href="([^"]+)"[^>]*>([^<]{6,80})</a>(.{0,220})', txt, re.S):
        href, title, tail = m.group(1), m.group(2), m.group(3)
        if "/zhengce/" not in href and "content_" not in href:
            continue
        if not href.startswith("http"):
            href = "https://www.gov.cn" + ("/" + href.lstrip("./") if href.startswith(".") else href)
        if href in seen:
            continue
        seen.add(href)
        d = (re.search(r'class="date"[^>]*>\s*(20\d{2})[-/年](\d{1,2})[-/月](\d{1,2})', tail or "")
             or re.search(r"(20\d{2})[-/年](\d{1,2})[-/月](\d{1,2})", (tail or "")[:120]))
        when = "%s-%02d-%02d" % (d.group(1), int(d.group(2)), int(d.group(3))) if d else ""
        out.append(mk(href, title.strip(), src["id"], src["name"], when, ""))
        if len(out) >= limit:
            break
    return out


PARSERS = {"rss": p_rss, "hn": p_hn, "gh": p_gh, "govcn": p_govcn}


# ---------------- 主流程 ----------------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--only", default="")
    ap.add_argument("--days", type=int, default=7, help="给 {since} 用的回看天数")
    args = ap.parse_args()

    cfg = json.load(open(SRC, encoding="utf-8"))
    old = {"items": []}
    if os.path.exists(OUT):
        try:
            old = json.load(open(OUT, encoding="utf-8"))
        except Exception:
            pass

    since = (now() - timedelta(days=args.days)).strftime("%Y-%m-%d")
    got, status = [], []
    for src in cfg["sources"]:
        if args.only and src["id"] != args.only:
            continue
        url = src["url"].replace("{since}", since)
        st = {"id": src["id"], "name": src["name"], "type": src["type"], "st": "ok", "n": 0, "err": ""}
        try:
            raw, cs = fetch(url)
            items = PARSERS[src["type"]](raw, cs, src, int(src.get("limit", 10)))
            got.extend(items)
            st["n"] = len(items)
            if not items:
                st["st"] = "empty"
                m = re.search(r"<(?:lastBuildDate|pubDate|updated)>([^<]{8,60})</", raw.decode(cs, "replace"))
                when = m.group(1).strip() if m else ""
                if when:
                    st["err"] = "源本身这次没有新条目（源内标记 %s）" % parse_time(when)[:16].replace("T", " ") or when
                else:
                    st["err"] = "抓到页面但解析出 0 条，需要人看一眼源结构"
        except urllib.error.HTTPError as e:
            st["st"] = "fail"
            st["err"] = "HTTP %s" % e.code
        except Exception as e:
            st["st"] = "fail"
            st["err"] = "%s: %s" % (type(e).__name__, str(e)[:80])
        status.append(st)
        print("[%-5s] %-22s %s %s" % (st["st"], src["name"], st["n"], st["err"]))

    # 合并历史：同一链接只留一条，新的覆盖旧的抓取时间，旧摘要不丢
    idx = {}
    for it in old.get("items", []):
        idx[it.get("id")] = it
    for it in got:
        prev = idx.get(it["id"])
        if prev:
            it["at"] = it["at"] or prev.get("at", "")
            it["w"] = it["w"] or prev.get("w", "")
            # 已定的去向/状态不因重抓被清掉
            if prev.get("k"):
                it["k"] = prev["k"]
            if prev.get("st") and prev["st"] != "pending":
                it["st"] = prev["st"]
        idx[it["id"]] = it

    # 只留 KEEP_DAYS 内有时间的、以及本次抓到的
    cutoff = now() - timedelta(days=KEEP_DAYS)
    fresh_ids = set(i["id"] for i in got)
    keep = []
    for it in idx.values():
        if it["id"] in fresh_ids:
            keep.append(it)
            continue
        at = it.get("at") or ""
        try:
            d = datetime.fromisoformat(at.replace("Z", "+00:00"))
            if d.tzinfo is None:
                d = d.replace(tzinfo=CST)
            if d >= cutoff:
                keep.append(it)
        except Exception:
            g = it.get("g") or ""
            try:
                d = datetime.fromisoformat(g)
                if d >= cutoff:
                    keep.append(it)
            except Exception:
                pass

    for it in keep:
        it["ts"] = int(ts_of(it))
    keep.sort(key=lambda x: x.get("ts", 0), reverse=True)
    keep = keep[:KEEP_MAX]

    # fresh = 本轮抓到几条（源里当前就这些）；added = 其中库里原先没有的。
    # 两个数常被混着读：页面写「新增」却给抓取数，会让人以为每小时进一百多条。
    old_ids = set(i.get("id") for i in (old.get("items") or []))
    added = sum(1 for i in got if i.get("id") not in old_ids)

    feed = {
        "built": iso(now()),
        "count": len(keep),
        "fresh": len(got),
        "added": added,
        "sources": status,
        "items": keep,
    }
    if args.dry:
        print(json.dumps({k: feed[k] for k in ("built", "count", "fresh")}, ensure_ascii=False))
        return 0
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(feed, f, ensure_ascii=False, indent=1)
    print("写入 %s：本次 %d 条，累计 %d 条" % (os.path.relpath(OUT, ROOT), len(got), len(keep)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
