#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""按批下载：签名地址寿命很短（过期返回 ExpiredTicket 的 XML，约 215 字节），
所以每批只取几十个、取到就立刻下，不存着。

用法：python tools/wps_dl_batch.py <ids.json>   # ids.json = [{"id":..,"e":..}, ...]
"""
import json, os, subprocess, sys, urllib.parse, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data", "wps")
OUT = os.path.join(D, "files")
SIGNED = os.path.join(D, "signed.json")
RESOLVE = {"hwc-bj.ag.kdocs.cn": "171.15.136.254", "ksc-bj.ag.kdocs.cn": "110.43.96.203"}


def fetch(url, dst):
    host = urllib.parse.urlparse(url).hostname or ""
    cmd = ["curl.exe", "-sS", "-L", "--max-time", "180", "-A", "Mozilla/5.0",
           "-H", "Referer: https://www.kdocs.cn/", "-o", dst, url]
    if host in RESOLVE:
        cmd[1:1] = ["--resolve", "%s:443:%s" % (host, RESOLVE[host])]
    subprocess.run(cmd, capture_output=True, text=True)
    if not os.path.exists(dst):
        return False, "nodata"
    n = os.path.getsize(dst)
    if n < 400:
        head = open(dst, "rb").read(80)
        os.remove(dst)
        if b"ExpiredTicket" in head:
            return False, "expired"
        if b"<Error" in head:
            return False, "error-xml"
        return False, "tiny:%d" % n
    return True, str(n)


def main():
    ids = json.load(open(sys.argv[1], encoding="utf-8"))
    signed = json.load(open(SIGNED, encoding="utf-8"))
    ok = skip = miss = 0
    bad_reason = {}
    for it in ids:
        dst = os.path.join(OUT, "%s.%s" % (it["id"], it["e"]))
        if os.path.exists(dst) and os.path.getsize(dst) > 400:
            skip += 1
            continue
        url = signed.get(it["id"])
        if not url:
            miss += 1
            bad_reason[it["id"]] = "nosign"
            continue
        good, why = fetch(url, dst)
        if good:
            ok += 1
        else:
            miss += 1
            bad_reason[it["id"]] = why
        time.sleep(0.05)
    print("批完成 ok=%d skip=%d fail=%d" % (ok, skip, miss))
    if bad_reason:
        from collections import Counter
        print("失败原因", Counter(bad_reason.values()).most_common())


if __name__ == "__main__":
    main()