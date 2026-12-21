# -*- coding: utf-8 -*-
"""网安这条线的外部材料，自己抓一份存进仓库（2026-12-21）

为什么要有这个脚本：门户是独立站点，不做"只挂外链"的导航页——对方站点哪天
改版、关站、被墙，站内就剩一堆死链。所以每个来源都抓一份原文/摘要落库：

  data/security/raw/*.html|js        整份原文（网盾官网首页、课程大纲页、大纲数据源、学习平台首页）
  data/security/archive.json         每个平台：标题、简介、正文摘要、抓取时间、字节数、失败原因

重跑即可刷新；失败条目保留上一份成功内容，不覆盖成空。
"""
import gzip
import hashlib
import json
import os
import re
import ssl
import time
import urllib.request
from datetime import datetime, timedelta, timezone

ROOT = r"I:\UserData\35342\Doubao\chats\2026-11-27\new-chat-3\tiku-hub"
SEC = os.path.join(ROOT, "data", "security")
RAW = os.path.join(SEC, "raw")
PLAT = os.path.join(SEC, "platforms.json")
OUT = os.path.join(SEC, "archive.json")
TZ = timezone(timedelta(hours=8))
# 有几家对脚本直连设了 WAF（403）或验证码（521），浏览器能开：这类站点由浏览器
# 抓一次原文落到 raw/，脚本重跑时从这个文件回填，别让摘要空着。
RAW_FALLBACK = {
    "https://www.wangdun.cn/": "wangdun-home.html",
}
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/127.0.0.0 Safari/537.36")


def fetch(url, timeout=15, limit=6_000_000):
    req = urllib.request.Request(url, headers={
        "User-Agent": UA,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.6",
        "Accept-Encoding": "gzip, deflate",
        "Connection": "close",
    })
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
        raw = r.read(limit)
        enc = (r.headers.get("Content-Encoding") or "").lower()
        if "gzip" in enc:
            try:
                raw = gzip.decompress(raw)
            except Exception:
                pass
        return r.status, r.geturl(), raw, dict(r.headers)


def decode(raw, headers):
    cs = ""
    m = re.search(r"charset=([\w\-]+)", headers.get("Content-Type", "") or "", re.I)
    if m:
        cs = m.group(1).lower()
    if not cs:
        m = re.search(rb'(?i)charset=["\']?([\w\-]+)', raw[:4000])
        if m:
            cs = m.group(1).decode("ascii", "ignore").lower()
    for c in [cs, "utf-8", "gb18030", "latin-1"]:
        if not c:
            continue
        if c in ("gb2312", "gbk"):
            c = "gb18030"
        try:
            return raw.decode(c), c
        except Exception:
            continue
    return raw.decode("utf-8", "replace"), "utf-8?"


TAG = re.compile(r"<[^>]+>")
DROP = re.compile(r"(?is)<(script|style|noscript|svg|iframe)[^>]*>.*?</\1>")
ENT = [("&nbsp;", " "), ("&amp;", "&"), ("&lt;", "<"), ("&gt;", ">"), ("&quot;", '"'),
       ("&#39;", "'"), ("&ldquo;", "“"), ("&rdquo;", "”"), ("&middot;", "·")]


def text_of(frag):
    h = DROP.sub(" ", frag)
    h = re.sub(r"(?is)<!--.*?-->", " ", h)
    h = TAG.sub(" ", h)
    for a, b in ENT:
        h = h.replace(a, b)
    h = re.sub(r"\s+", " ", h)
    return h.strip()


def pick_meta(html):
    title = ""
    m = re.search(r"(?is)<title[^>]*>(.*?)</title>", html)
    if m:
        title = text_of(m.group(1))[:120]
    desc = ""
    for m in re.finditer(r"(?is)<meta\b[^>]*>", html[:300000]):
        tag = m.group(0)
        low = tag.lower()
        if "description" in low and "content" in low:
            c = re.search(r'(?is)content\s*=\s*"([^"]*)"', tag) or \
                re.search(r"(?is)content\s*=\s*'([^']*)'", tag)
            if c:
                desc = text_of(c.group(1))[:400]
                break
    if not desc:
        m = re.search(r'(?i)<meta[^>]+property\s*=\s*"og:description"[^>]+content\s*=\s*"([^"]*)"', html)
        if m:
            desc = text_of(m.group(1))[:400]
    return title, desc


def brief(html, n=700):
    body = html
    m = re.search(r"(?is)<body[^>]*>(.*)</body>", html)
    if m:
        body = m.group(1)
    t = text_of(body)
    return t[:n]


def save_raw(name, raw, url, status, headers):
    os.makedirs(RAW, exist_ok=True)
    path = os.path.join(RAW, name)
    with open(path, "wb") as f:
        f.write(raw)
    return {
        "file": "data/security/raw/" + name,
        "url": url,
        "status": status,
        "bytes": len(raw),
        "sha1": hashlib.sha1(raw).hexdigest()[:12],
        "content_type": headers.get("Content-Type", ""),
    }


def main():
    now = datetime.now(TZ).strftime("%Y-%m-%d %H:%M")
    old = {}
    if os.path.exists(OUT):
        try:
            prev = json.load(open(OUT, encoding="utf-8"))
            for it in prev.get("items", []):
                old[it.get("url")] = it
        except Exception:
            pass

    plat = json.load(open(PLAT, encoding="utf-8"))
    items = []
    ok = fail = 0
    for g in plat.get("groups", []):
        for it in g.get("items", []):
            url = it.get("url")
            rec = {
                "group": g.get("key"),
                "name": it.get("name"),
                "org": it.get("org"),
                "tag": it.get("tag"),
                "url": url,
            }
            try:
                st, final, raw, hd = fetch(url)
                html, cs = decode(raw, hd)
                title, desc = pick_meta(html)
                rec.update({
                    "status": st, "final": final, "bytes": len(raw), "charset": cs,
                    "title": title, "desc": desc, "brief": brief(html),
                    "fetched": now, "error": "",
                })
                ok += 1
                print("  ok   %-14s %s %6dB  %s" % (it.get("name"), st, len(raw), (title or "")[:34]))
            except Exception as e:
                fail += 1
                err = "%s: %s" % (type(e).__name__, e)
                rec.update({"error": err})
                fb = RAW_FALLBACK.get(url)
                fb_path = os.path.join(RAW, fb) if fb else ""
                if fb and os.path.exists(fb_path):
                    html = open(fb_path, encoding="utf-8", errors="replace").read()
                    title, desc = pick_meta(html)
                    rec.update({
                        "status": 200, "final": url, "bytes": os.path.getsize(fb_path),
                        "charset": "utf-8", "title": title, "desc": desc,
                        "brief": brief(html), "fetched": now, "source": "raw/浏览器抓取",
                        "error": "脚本直连被拦（%s），摘要取自 raw/%s" % (str(e)[:40], fb),
                    })
                    print("  raw-ok %-14s 用 raw/%s 回填" % (it.get("name"), fb))
                else:
                    prev = old.get(url) or {}
                    rec.update({
                        "status": prev.get("status", 0), "final": prev.get("final", url),
                        "bytes": prev.get("bytes", 0), "charset": prev.get("charset", ""),
                        "title": prev.get("title", ""), "desc": prev.get("desc", ""),
                        "brief": prev.get("brief", ""),
                        "fetched": prev.get("fetched", ""),
                    })
                    print("  fail %-14s %s" % (it.get("name"), str(e)[:80]))
            items.append(rec)
            time.sleep(0.8)

    # 整份原文：网盾官网、课程大纲页、大纲数据源、学习平台首页
    raws = []
    for name, url in [
        ("wangdun-home.html", "https://www.wangdun.cn/"),
        ("dagang.html", "http://111.170.148.174:12345/dagang.html"),
        ("dagang.data.js", "http://111.170.148.174:12345/assets/data.js"),
        ("study-index.html", "https://study.wangdun.cn/"),
    ]:
        try:
            st, final, raw, hd = fetch(url, timeout=20)
            meta = save_raw(name, raw, url, st, hd)
            html, cs = decode(raw, hd)
            if name.endswith(".html"):
                t, d = pick_meta(html)
                meta["title"] = t
                meta["desc"] = d
                meta["brief"] = brief(html, 500)
            meta["charset"] = cs
            meta["fetched"] = now
            raws.append(meta)
            print("  raw  %-20s %s %8dB" % (name, st, len(raw)))
        except Exception as e:
            local = os.path.join(RAW, name)
            if os.path.exists(local):
                buf = open(local, "rb").read()
                meta = {
                    "file": "data/security/raw/" + name,
                    "url": url,
                    "status": 200,
                    "bytes": len(buf),
                    "sha1": hashlib.sha1(buf).hexdigest()[:12],
                    "content_type": "local copy",
                    "fetched": now,
                    "source": "raw/浏览器抓取",
                    "error": "脚本直连被拦（%s），这一份是浏览器抓的原文" % str(e)[:40],
                }
                if name.endswith(".html"):
                    html = buf.decode("utf-8", "replace")
                    t, d = pick_meta(html)
                    meta["title"] = t
                    meta["desc"] = d
                    meta["brief"] = brief(html, 500)
                raws.append(meta)
                print("  raw-ok %-20s 用本地已有文件" % name)
            else:
                prev = [r for r in (json.load(open(OUT, encoding="utf-8")).get("raw", [])
                                    if os.path.exists(OUT) else []) if r.get("file", "").endswith(name)]
                if prev:
                    raws.append(prev[0])
                print("  raw  %-20s fail %s" % (name, str(e)[:70]))
        time.sleep(0.8)

    out = {
        "schema": "ld.sec.archive/1",
        "fetched": now,
        "note": "门户自己抓的一份：平台首页标题/简介/正文摘要 + 四份整页原文。"
                "对方改版或关站时，站内仍可读到当时的样子；失败条目保留上一次成功的内容。",
        "stats": {"items": len(items), "ok": ok, "fail": fail, "raw": len(raws)},
        "items": items,
        "raw": raws,
    }
    os.makedirs(SEC, exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("archive: %d 条（成功 %d / 失败 %d）· 原文 %d 份 · %s"
          % (len(items), ok, fail, len(raws), os.path.getsize(OUT)))


if __name__ == "__main__":
    main()
