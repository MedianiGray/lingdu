#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""本地 mock 的 GitHub Gist API，只为把站点「GitHub Gist」后端跑通，不联外网。

模拟范围：
- GET  /user                     → {"login": "local-mock"}
- POST /gists                    → 建一个 gist，返回 id/updated_at/files
- PATCH /gists/{id}              → 覆盖同一个 gist
- GET  /gists/{id}               → 回当前内容（>1MB 置 truncated）
鉴权：Authorization: Bearer <token>，任意非空串都认（只验证前端有没有带上）。
"""
import json, os, sys, uuid, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DB = {}
PORT = int(os.environ.get("PORT", "8899"))


def now():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


class H(BaseHTTPRequestHandler):
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PATCH, DELETE, OPTIONS")
        self.send_header("Access-Control-Max-Age", "86400")

    def _json(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self._cors()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _auth(self):
        h = self.headers.get("Authorization", "")
        return h.startswith("Bearer ") and len(h) > 8

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_GET(self):
        if not self._auth():
            return self._json(401, {"message": "Bad credentials"})
        if self.path.startswith("/user"):
            return self._json(200, {"login": "local-mock", "id": 1})
        if self.path.startswith("/gists/"):
            gid = self.path.split("/gists/")[1].split("?")[0]
            g = DB.get(gid)
            if not g:
                return self._json(404, {"message": "Not Found"})
            files = {k: {"filename": k, "content": v["content"], "truncated": len(v["content"]) > 1000000}
                     for k, v in g["files"].items()}
            return self._json(200, {"id": gid, "updated_at": g["updated_at"], "files": files})
        return self._json(404, {"message": "Not Found"})

    def do_POST(self):
        if not self._auth():
            return self._json(401, {"message": "Bad credentials"})
        n = int(self.headers.get("Content-Length", "0") or 0)
        body = json.loads(self.rfile.read(n) or b"{}")
        gid = uuid.uuid4().hex
        DB[gid] = {"files": body.get("files", {}), "updated_at": now(),
                   "description": body.get("description", ""), "public": body.get("public", False)}
        print("[mock] POST gist -> %s (%d bytes)" % (gid, n), flush=True)
        return self._json(201, {"id": gid, "updated_at": DB[gid]["updated_at"],
                                "files": {k: {"filename": k} for k in DB[gid]["files"]}})

    def do_PATCH(self):
        if not self._auth():
            return self._json(401, {"message": "Bad credentials"})
        gid = self.path.split("/gists/")[1].split("?")[0]
        if gid not in DB:
            return self._json(404, {"message": "Not Found"})
        n = int(self.headers.get("Content-Length", "0") or 0)
        body = json.loads(self.rfile.read(n) or b"{}")
        DB[gid]["files"].update(body.get("files", {}))
        DB[gid]["updated_at"] = now()
        print("[mock] PATCH gist %s (%d bytes)" % (gid, n), flush=True)
        return self._json(200, {"id": gid, "updated_at": DB[gid]["updated_at"],
                                "files": {k: {"filename": k} for k in DB[gid]["files"]}})

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), H)
    print("mock gist api on http://127.0.0.1:%d" % PORT, flush=True)
    srv.serve_forever()
