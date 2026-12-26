#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""用 Supabase Management API 执行 data/live/schema.sql —— DDL 不用手点 SQL Editor。

为什么要这个脚本：
  PostgREST（{ref}.supabase.co/rest/v1）只能收发数据，**不能建表**；建表要项目所有权的连接。
  Supabase 官方给的自动化入口是 Management API 的「执行 SQL」端点，认证用 Personal Access Token
  （账号级，sbp_ 开头，Supabase → Account → Access Tokens 生成），路径带上项目 ref。

用法：
  # 只看会发什么，不真跑
  SUPABASE_ACCESS_TOKEN=sbp_xxx python3 tools/supabase_apply_sql.py --project paldurlnhwdxtmbzlffo --dry

  # 真跑（读 data/live/schema.sql 全文，一次 begin…commit）
  SUPABASE_ACCESS_TOKEN=sbp_xxx python3 tools/supabase_apply_sql.py --project paldurlnhwdxtmbzlffo

  # token 不落盘：从标准输入读
  python3 tools/supabase_apply_sql.py --project paldurlnhwdxtmbzlffo --token-stdin

判据：
  · 只发一个请求：整段 SQL 作为一个 query，失败就整段回滚（脚本里是 begin…commit）；
  · 打印管理接口的原始返回，不吞错误；返回里带 rows 的，逐行打出来；
  · 绝不把 token 写进任何文件、任何日志。
"""

import argparse
import json
import os
import sys
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SQL = os.path.join(ROOT, "data", "live", "schema.sql")
API = "https://api.supabase.com/v1/projects/%s/database/query"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True, help="项目 ref，例如 paldurlnhwdxtmbzlffo")
    ap.add_argument("--sql", default=SQL, help="要执行的 SQL 文件，默认 data/live/schema.sql")
    ap.add_argument("--dry", action="store_true", help="只打印，不发请求")
    ap.add_argument("--token-stdin", action="store_true", help="从标准输入读 token（不落盘）")
    a = ap.parse_args()

    sql = open(a.sql, encoding="utf-8").read()

    if a.token_stdin:
        token = sys.stdin.readline().strip()
    else:
        token = os.environ.get("SUPABASE_ACCESS_TOKEN", "").strip()

    if a.dry:
        print("POST %s" % (API % a.project))
        print("Headers: Authorization: Bearer <token> · Content-Type: application/json")
        print("SQL: %d 字节 / %d 行 / %d 条语句" % (
            len(sql.encode()), len(sql.splitlines()),
            sum(1 for ln in sql.splitlines() if ln.strip().endswith(";"))))
        print("--- 前 6 行 ---")
        print("\n".join(sql.splitlines()[:6]))
        print("--- 末 3 行 ---")
        print("\n".join(sql.splitlines()[-3:]))
        if not token:
            print("提示：现在是干跑；正式执行要有 token（见文件头用法）。")
        return 0

    if not token:
        print("缺 token。要么 SUPABASE_ACCESS_TOKEN=sbp_... ，要么加 --token-stdin 从标准输入喂。", file=sys.stderr)
        return 2

    body = json.dumps({"query": sql}).encode("utf-8")
    req = urllib.request.Request(API % a.project, data=body, method="POST")
    req.add_header("Authorization", "Bearer " + token)
    req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            raw = r.read().decode("utf-8", "replace")
            print("HTTP %s" % r.status)
            print(raw[:4000])
            return 0
    except urllib.error.HTTPError as e:
        msg = (e.read() or b"").decode("utf-8", "replace")
        print("HTTP %s" % e.code, file=sys.stderr)
        print(msg[:2000], file=sys.stderr)
        if e.code == 401:
            print("→ token 无效或过期：Supabase → Account → Access Tokens 重新生成。", file=sys.stderr)
        elif e.code == 404:
            print("→ 项目 ref 不对，或这个 token 所属账号没有该项目。", file=sys.stderr)
        return 1
    except Exception as e:
        print("网络层失败：%s: %s" % (type(e).__name__, e), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
