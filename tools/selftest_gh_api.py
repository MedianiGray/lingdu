#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""本地 mock 掉 api.github.com，把 gh_api_push.py 的流程真跑一遍（自测，不碰真仓库）。

验的是逻辑而不是 GitHub：blob → tree → commit → 更新 ref 的顺序对不对、
乐观锁在「远端被别人推过」时会不会中止、patch 的 sha 是不是 new commit。

用法：python3 tools/selftest_gh_api.py          # 场景一：正常提交
     python3 tools/selftest_gh_api.py --race   # 场景二：写前发现远端已变，应中止

验的是逻辑不是 GitHub：blob → tree → commit → 更新 ref 的顺序、乐观锁会不会中止、
patch 的 sha 是不是新 commit。无 token 也能跑，用来证明脚本自身可用。
"""
import json
import os
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

RACE = "--race" in sys.argv
BASE = "a" * 40
NEW_AFTER = "b" * 40
TREE = "c" * 40
COMMIT = "d" * 40
state = {"refs": 0, "blobs": [], "tree": None, "commit": None, "patched": None}


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _json(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n) or b"{}")

    def do_GET(self):
        p = self.path
        assert self.headers.get("Authorization"), "没带 token"
        if "/git/ref/heads/" in p:
            state["refs"] += 1
            # 第二次取 ref（写前乐观锁）时，--race 场景假装远端被推过
            sha = NEW_AFTER if (RACE and state["refs"] >= 2) else BASE
            return self._json(200, {"object": {"sha": sha}})
        if "/git/commits/" in p:
            return self._json(200, {"tree": {"sha": TREE}})
        return self._json(404, {"message": "not found " + p})

    def do_POST(self):
        p = self.path
        b = self._body()
        if p.endswith("/git/blobs"):
            sha = "e" * 40
            state["blobs"].append(b.get("encoding"))
            return self._json(201, {"sha": sha})
        if p.endswith("/git/trees"):
            state["tree"] = b
            return self._json(201, {"sha": TREE})
        if p.endswith("/git/commits"):
            state["commit"] = b
            return self._json(201, {"sha": COMMIT})
        return self._json(404, {"message": "not found " + p})

    def do_PATCH(self):
        state["patched"] = self._body()
        return self._json(200, {"object": {"sha": COMMIT}})


srv = HTTPServer(("127.0.0.1", 0), H)
port = srv.server_port
threading.Thread(target=srv.serve_forever, daemon=True).start()

env = dict(os.environ, GITHUB_API="http://127.0.0.1:%d" % port, GITHUB_TOKEN="mock-token")
args = [sys.executable, "-X", "utf8", "tools/gh_api_push.py",
        "--repo", "mock/repo", "--paths", "tools/UPLOAD.md", "-m", "mock 提交"]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
r = subprocess.run(args, cwd=ROOT, env=env, capture_output=True, text=True)
print(r.stdout.strip())
if r.stderr.strip():
    print("STDERR:", r.stderr.strip()[:800])

ok = True
if RACE:
    ok = ok and (r.returncode != 0)  # 乐观锁应当中止
    ok = ok and (state["commit"] is None)  # 中止后不应再建 commit
    ok = ok and (state["patched"] is None)  # 中止后不应更新 ref
    print("\n[race] 中止逻辑：", "通过" if ok else "不通过")
else:
    ok &= r.returncode == 0
    ok = ok and (state["patched"] and state["patched"]["sha"] == COMMIT)  # ref 应指到新 commit
    ok = ok and (state["commit"] and state["commit"]["parents"] == [BASE])  # parent 应是 base
    ok &= state["commit"] and state["commit"]["tree"] == TREE
    ok &= state["tree"] and state["tree"].get("base_tree") == TREE
    ok &= len(state["tree"]["tree"]) == 1 and state["tree"]["tree"][0]["path"] == "tools/UPLOAD.md"
    ok &= all(e == "base64" for e in state["blobs"])
    print("\n[正常] 流程校验：", "通过" if ok else "不通过")

srv.shutdown()
sys.exit(0 if ok else 1)
