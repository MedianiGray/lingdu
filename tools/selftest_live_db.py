#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""本地假 Supabase，把 live_to_db.py 真跑一遍，验四件事——不连真库、不花额度。

为什么要自测：入库脚本里"失败了会报什么"是最容易写成装饰的部分。
如果 401 / 404 / 网络断三种情况都报同一句"写库失败"，那现场出问题时还是分不清是哪一类。
这里用本地起一个假 REST 端点，把四条路径各跑一遍：

  ① 201      → ok，written 等于条目数（证明请求体、batch、Prefer 头都对）
  ② 401      → 鉴权失败（key 不对）
  ③ 404      → 表不存在（还没建 public.live_items）
  ④ 连不上    → 网络层失败（URL 写错 / 出网被挡）

另外验 ① 的请求体：id/title/url 原样、state 恒为 pending、decided_by 不出现。

跑法：python3 tools/selftest_live_db.py        全部通过退出码 0
"""

import json
import os
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "tools", "live_to_db.py")

SEEN = {"n": 0, "rows": [], "prefer": "", "apikey": ""}


class H(BaseHTTPRequestHandler):
    mode = "201"

    def do_POST(self):
        ln = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(ln).decode("utf-8")
        SEEN["n"] += 1
        SEEN["prefer"] = self.headers.get("Prefer", "")
        SEEN["apikey"] = self.headers.get("apikey", "")
        try:
            SEEN["rows"] = json.loads(body)
        except Exception:
            SEEN["rows"] = []
        code = int(self.mode)
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b"{}" if code < 300 else b'{"message":"simulated"}')

    def log_message(self, *a):
        pass


def serve(mode):
    H.mode = mode
    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, "http://127.0.0.1:%d" % srv.server_port


def run(url, key="test-key"):
    env = dict(os.environ)
    env["SUPABASE_URL"] = url
    env["SUPABASE_SERVICE_KEY"] = key
    r = subprocess.run([sys.executable, SCRIPT], cwd=ROOT, capture_output=True, text=True, env=env)
    try:
        return r.returncode, json.loads(r.stdout.strip().splitlines()[-1])
    except Exception:
        return r.returncode, {"raw": r.stdout + r.stderr}


def main():
    fails = []

    # ① 201
    srv, url = serve("201")
    code, out = run(url)
    srv.shutdown()
    if not (code == 0 and out.get("state") == "ok" and out.get("written") == out.get("want") > 0):
        fails.append("① 201 正常路径没走通：%s" % out)
    rows = SEEN["rows"]
    if rows:
        r0 = rows[0]
        if r0.get("state") != "pending":
            fails.append("① state 应为 pending，实际 %s" % r0.get("state"))
        if "decided_by" in r0 or "decided_at" in r0:
            fails.append("① 机器不许写 decided_by/decided_at，实际带了")
        for k in ("id", "title", "url"):
            if not r0.get(k):
                fails.append("① 请求体缺字段 %s" % k)
    if "merge-duplicates" not in SEEN["prefer"]:
        fails.append("① 没带 Prefer: resolution=merge-duplicates，重复抓会撞主键")
    if SEEN["apikey"] != "test-key":
        fails.append("① apikey 头没带上（真库会 401）")
    batches = SEEN["n"]
    print("① 201 → state=%s written=%s，共 %d 批" % (out.get("state"), out.get("written"), batches))

    # ② 401
    srv, url = serve("401")
    code, out = run(url)
    srv.shutdown()
    if not (code == 1 and "鉴权失败 401" in (out.get("detail") or "")):
        fails.append("② 401 没报成鉴权失败：%s" % out)
    print("② 401 → %s" % out.get("detail"))

    # ③ 404
    srv, url = serve("404")
    code, out = run(url)
    srv.shutdown()
    if not (code == 1 and "表不存在 404" in (out.get("detail") or "")):
        fails.append("③ 404 没报成表不存在：%s" % out)
    print("③ 404 → %s" % out.get("detail"))

    # ④ 连不上（关掉的端口）
    code, out = run("http://127.0.0.1:9")   # 9 是 discard，正常没人听
    if not (code == 1 and "网络不通" in (out.get("detail") or "")):
        fails.append("④ 网络不通没报成网络失败：%s" % out)
    print("④ 连不上 → %s" % out.get("detail"))

    # ⑤ 没配凭据
    env = dict(os.environ)
    env.pop("SUPABASE_URL", None)
    env.pop("SUPABASE_SERVICE_KEY", None)
    r = subprocess.run([sys.executable, SCRIPT], cwd=ROOT, capture_output=True, text=True, env=env)
    out = json.loads(r.stdout.strip().splitlines()[-1])
    if not (r.returncode == 0 and out.get("state") == "skipped"):
        fails.append("⑤ 没配凭据应当 skipped 且退出码 0：%s" % out)
    print("⑤ 没配凭据 → %s（退出码 %d）" % (out.get("state"), r.returncode))

    if fails:
        print("\n没通过：")
        for f in fails:
            print(" -", f)
        return 1
    print("\n全部通过：请求体干净（state=pending、无 decided_*）、幂等头对、四类失败分得清、没凭据不假装成功。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
