#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""本地收件服务：浏览器里的数据用 POST 送出来，落到 data/_inbox/。

用途：kdocs 页面里抓到的目录树（几百个节点）没法靠控制台输出搬，用这个口子直接落盘。
只用 127.0.0.1，写死 GET 状态与 POST 保存两个行为。
"""
import os, sys, json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INBOX = os.path.join(ROOT, "data", "_inbox")
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8799


class H(BaseHTTPRequestHandler):
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.send_header("Access-Control-Allow-Methods", "POST,GET,OPTIONS")
        self.send_header("Access-Control-Allow-Private-Network", "true")

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_GET(self):
        body = json.dumps({"ok": True, "inbox": sorted(os.listdir(INBOX)) if os.path.isdir(INBOX) else []}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self._cors()
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        os.makedirs(INBOX, exist_ok=True)
        q = parse_qs(urlparse(self.path).query)
        name = (q.get("name") or ["payload.json"])[0]
        name = os.path.basename(name) or "payload.json"
        n = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(n)
        dst = os.path.join(INBOX, name)
        with open(dst, "wb") as f:
            f.write(raw)
        body = json.dumps({"ok": True, "path": dst, "bytes": len(raw)}, ensure_ascii=False).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self._cors()
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *a):
        sys.stderr.write((fmt % a) + "\n")


if __name__ == "__main__":
    os.makedirs(INBOX, exist_ok=True)
    print("bridge on 127.0.0.1:%d -> %s" % (PORT, INBOX), flush=True)
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()