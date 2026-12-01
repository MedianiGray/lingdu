#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""题库工坊 · 云同步服务（最小可用，标准库零依赖）

一个文件、一张表、三个接口，给静态站点补上"跨设备"能力。

接口
  GET  /api/health              → {ok, service, ver, items, updated}
  GET  /api/state/<key>         → {key, ver, updated, payload}
  PUT  /api/state/<key>         → body {base_ver, payload} ，ver 递增；base_ver 不匹配返回 409 与当前 ver
  DELETE /api/state/<key>       → 删除，返回 {ok}

安全
  共享口令走 X-Sync-Token 头，服务端只认环境变量 SYNC_TOKEN。
  这不是账号体系：一个口令对应一台自用实例，适合单人把自己的记录托管起来。
  要真多用户，请换成 OAuth 或每用户口令表，别在这上面硬套。

用法
  SYNC_TOKEN=你的口令 python3 cloud/server.py            # 默认 127.0.0.1:8787
  SYNC_TOKEN=你的口令 PORT=8787 HOST=0.0.0.0 python3 cloud/server.py
"""
import json, os, sqlite3, sys, threading, time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, unquote

ROOT = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("DB_PATH", os.path.join(ROOT, "sync.db"))
TOKEN = os.environ.get("SYNC_TOKEN", "")
HOST = os.environ.get("HOST", "127.0.0.1")
PORT = int(os.environ.get("PORT", "8787"))
MAX_BODY = int(os.environ.get("MAX_BODY", str(16 * 1024 * 1024)))

_lock = threading.Lock()
_conn = None


def now():
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def db():
    global _conn
    if _conn is None:
        _conn = sqlite3.connect(DB_PATH, check_same_thread=False)
        _conn.execute("CREATE TABLE IF NOT EXISTS sync ("
                      "key TEXT PRIMARY KEY, payload TEXT NOT NULL, ver INTEGER NOT NULL, updated TEXT NOT NULL)")
        _conn.commit()
    return _conn


def read_state(key):
    with _lock:
        row = db().execute("SELECT payload, ver, updated FROM sync WHERE key=?", (key,)).fetchone()
    if not row:
        return None
    return {"key": key, "ver": row[1], "updated": row[2], "payload": json.loads(row[0])}


def write_state(key, payload, base_ver):
    with _lock:
        c = db()
        row = c.execute("SELECT ver FROM sync WHERE key=?", (key,)).fetchone()
        cur = row[0] if row else 0
        if base_ver is not None and int(base_ver) != cur:
            return {"conflict": True, "ver": cur}
        ver = cur + 1
        c.execute("INSERT INTO sync(key, payload, ver, updated) VALUES(?,?,?,?) "
                  "ON CONFLICT(key) DO UPDATE SET payload=excluded.payload, ver=excluded.ver, updated=excluded.updated",
                  (key, json.dumps(payload, ensure_ascii=False, separators=(",", ":")), ver, now()))
        c.commit()
    return {"conflict": False, "ver": ver}


class Handler(BaseHTTPRequestHandler):
    server_version = "tiku-sync/1"
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        sys.stderr.write("[%s] %s\n" % (now(), fmt % args))

    def _send(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Sync-Token")
        self.send_header("Access-Control-Allow-Methods", "GET, PUT, DELETE, OPTIONS")
        self.end_headers()
        self.wfile.write(body)

    def _auth(self):
        if not TOKEN:
            self._send(503, {"error": "服务未配置 SYNC_TOKEN，先设口令再启动"})
            return False
        if self.headers.get("X-Sync-Token", "") != TOKEN:
            self._send(401, {"error": "口令不对"})
            return False
        return True

    def _path(self):
        p = urlparse(self.path).path.rstrip("/")
        if p.startswith("/api/state/"):
            return unquote(p[len("/api/state/"):])
        return None

    def do_OPTIONS(self):
        self._send(204, {})

    def do_GET(self):
        p = urlparse(self.path).path.rstrip("/")
        if p == "/api/health":
            with _lock:
                n = db().execute("SELECT COUNT(*) FROM sync").fetchone()[0]
            return self._send(200, {"ok": True, "service": "tiku-sync", "ver": 1,
                                    "items": n, "updated": now()})
        key = self._path()
        if not key:
            return self._send(404, {"error": "没有这个接口"})
        if not self._auth():
            return
        st = read_state(key)
        if not st:
            return self._send(404, {"error": "这个键还没有数据"})
        return self._send(200, st)

    def do_PUT(self):
        key = self._path()
        if not key:
            return self._send(404, {"error": "没有这个接口"})
        if not self._auth():
            return
        try:
            n = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            n = 0
        if n <= 0:
            return self._send(400, {"error": "空请求体"})
        if n > MAX_BODY:
            return self._send(413, {"error": "请求体过大（上限 %d 字节）" % MAX_BODY})
        try:
            body = json.loads(self.rfile.read(n).decode("utf-8"))
        except Exception:
            return self._send(400, {"error": "不是合法 JSON"})
        if "payload" not in body:
            return self._send(400, {"error": "缺少 payload"})
        r = write_state(key, body["payload"], body.get("base_ver"))
        if r["conflict"]:
            return self._send(409, {"error": "云端已有更新的版本", "ver": r["ver"]})
        return self._send(200, {"ok": True, "key": key, "ver": r["ver"], "updated": now()})

    def do_DELETE(self):
        key = self._path()
        if not key:
            return self._send(404, {"error": "没有这个接口"})
        if not self._auth():
            return
        with _lock:
            c = db()
            c.execute("DELETE FROM sync WHERE key=?", (key,))
            c.commit()
        return self._send(200, {"ok": True, "key": key})


def main():
    if not TOKEN:
        print("提示：没设 SYNC_TOKEN，所有读写都会被拒绝（503）。", file=sys.stderr)
    print("tiku-sync on http://%s:%d  db=%s" % (HOST, PORT, DB_PATH), file=sys.stderr)
    srv = ThreadingHTTPServer((HOST, PORT), Handler)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
