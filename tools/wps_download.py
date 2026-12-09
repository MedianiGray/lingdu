#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""按 data/wps/signed.json 里浏览器换来的签名地址，把文本类文件下到 data/wps/files/。

签名地址有时效，过期就重跑浏览器那一步换一批。已经下过且大小正常的跳过。
"""
import json, os, sys, time, subprocess, urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODO = os.path.join(ROOT, "data", "wps", "todo.json")
SIGNED = os.path.join(ROOT, "data", "wps", "signed.json")
OUT = os.path.join(ROOT, "data", "wps", "files")

# Python 的 getaddrinfo 解不出 hwc-bj 这类多级 CNAME，直接用 curl 指定解析地址
RESOLVE = {
    "hwc-bj.ag.kdocs.cn": "171.15.136.254",
    "ksc-bj.ag.kdocs.cn": "110.43.96.203",
}


def fetch(url, dst):
    host = urllib.parse.urlparse(url).hostname or ""
    cmd = ["curl.exe", "-sS", "-L", "--max-time", "180", "-A", "Mozilla/5.0", "-o", dst, url]
    if host in RESOLVE:
        cmd[1:1] = ["--resolve", "%s:443:%s" % (host, RESOLVE[host])]
    r = subprocess.run(cmd, capture_output=True, text=True)
    ok = os.path.exists(dst) and os.path.getsize(dst) > 200
    return ok, (r.stderr or "")[:120]


def main():
    todo = json.load(open(TODO, encoding="utf-8"))["items"]
    signed = json.load(open(SIGNED, encoding="utf-8"))
    os.makedirs(OUT, exist_ok=True)
    ok = skip = fail = 0
    for it in todo:
        dst = os.path.join(OUT, it["id"] + "." + it["e"])
        if os.path.exists(dst) and os.path.getsize(dst) > 200:
            skip += 1
            continue
        url = signed.get(it["id"])
        if not url:
            fail += 1
            print("NOSIGN", it["n"][:40])
            continue
        good, err = fetch(url, dst)
        if good:
            ok += 1
            print("OK", os.path.getsize(dst), it["n"][:50])
        else:
            fail += 1
            print("FAIL", it["n"][:40], err)
            if os.path.exists(dst):
                os.remove(dst)
        time.sleep(0.15)
    print("下载完成 ok=%d skip=%d fail=%d" % (ok, skip, fail))


if __name__ == "__main__":
    main()