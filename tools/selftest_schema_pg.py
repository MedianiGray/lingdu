#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""在本地真 Postgres 上跑一遍 data/live/schema.sql —— 建表这件事在点"Run"之前就先自证。

为什么值得多这一步：
  那个 SQL 只在 Supabase 的 SQL Editor 里跑过一次的机会，跑错还得回头找原因。
  本地起一个真 PG（pgserver，自带二进制，不装系统包），把 Supabase 的三个角色
  （anon / authenticated / service_role）先造出来，然后整段执行，再验七件事：

  ① 表在、列数对；② 主键是 id；③ 三个索引都在；④ RLS 已开；
  ⑤ 两条 policy 都在，且读策略条件是 state <> 'pending'；
  ⑥ 整段可重复执行（幂等）；⑦ 行为对：
     · service_role 能写 pending；
     · anon 读不到 pending、读得到已定的（state=ok）；
     · anon 写不进去（RLS 拒）；
     · 机器能改 state，但没有 policy 允许它写 decided_by 之外的东西——这一条靠"谁写"约定，
       脚本只能验权限边界，不能验人在不在。

跑法：python3 tools/selftest_schema_pg.py      全过退出码 0
依赖：pip install pgserver "psycopg[binary]"
"""

import os
import sys
import tempfile

import pgserver
import psycopg

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SQL = os.path.join(ROOT, "data", "live", "schema.sql")

ROLES = [("anon", "nologin"), ("authenticated", "nologin"), ("service_role", "nologin")]


def q1(cur, sql, *args):
    cur.execute(sql, args)
    r = cur.fetchone()
    return r[0] if r else None


def main():
    if not os.path.exists(SQL):
        print("找不到 %s" % SQL)
        return 2
    body = open(SQL, encoding="utf-8").read()
    fails = []

    srv = pgserver.get_server(tempfile.mkdtemp())
    uri = srv.get_uri()

    with psycopg.connect(uri, autocommit=True) as c, c.cursor() as cur:
        # 造 Supabase 里本来就有的三个角色（裸 PG 没有）
        for name, attrs in ROLES:
            cur.execute(
                "do $$ begin if not exists (select 1 from pg_roles where rolname=%s) then "
                "execute 'create role %s %s'; end if; end $$;" % ("'%s'" % name, name, attrs))

        # ① 整段执行（多语句，autocommit 下走 simple query）
        try:
            cur.execute(body)
            while cur.nextset():
                pass
        except Exception as e:
            print("✗ 整段执行失败：%s: %s" % (type(e).__name__, e))
            return 1
        print("① 整段执行通过（%d 字节）" % len(body.encode()))

        # ② 表与列
        ncol = q1(cur, "select count(*) from information_schema.columns "
                       "where table_schema='public' and table_name='live_items'")
        cols = [r[0] for r in (cur.execute(
            "select column_name from information_schema.columns "
            "where table_schema='public' and table_name='live_items' order by ordinal_position"
        ) and cur.fetchall())]
        print("② 列数 %s：%s" % (ncol, ",".join(cols)))
        if ncol != 13:
            fails.append("列数应为 13，实际 %s" % ncol)

        # ③ 主键 + 索引
        pk = q1(cur, "select a.attname from pg_index i join pg_attribute a "
                     "on a.attrelid=i.indrelid and a.attnum=any(i.indkey) "
                     "where i.indrelid='public.live_items'::regclass and i.indisprimary")
        idx = sorted(r[0] for r in (cur.execute(
            "select indexname from pg_indexes where schemaname='public' and tablename='live_items'"
        ) and cur.fetchall()))
        print("③ 主键 %s；索引 %s" % (pk, idx))
        if pk != "id":
            fails.append("主键应为 id，实际 %s" % pk)
        for want in ("live_items_src_at", "live_items_state", "live_items_capture"):
            if want not in idx:
                fails.append("缺索引 %s" % want)

        # ④ RLS
        rls = q1(cur, "select relrowsecurity from pg_class where oid='public.live_items'::regclass")
        print("④ RLS 开启：%s" % rls)
        if rls is not True:
            fails.append("RLS 没开")

        # ⑤ policy
        pol = dict((r[0], r[1]) for r in (cur.execute(
            "select polname, coalesce(pg_get_expr(polqual, polrelid),'') "
            "from pg_policy where polrelid='public.live_items'::regclass") and cur.fetchall()))
        print("⑤ policy：%s" % list(pol))
        if "live_items_read_decided" not in pol:
            fails.append("缺读策略 live_items_read_decided")
        elif "pending" not in pol["live_items_read_decided"]:
            fails.append("读策略条件里没出现 pending（应为 state <> 'pending'）")
        if "live_items_write_service" not in pol:
            fails.append("缺写策略 live_items_write_service")

        # ⑥ 幂等：再跑一遍
        try:
            cur.execute(body)
            while cur.nextset():
                pass
            print("⑥ 重复执行不报错（幂等）")
        except Exception as e:
            fails.append("重复执行失败：%s" % e)

        # ⑦ 行为验证
        cur.execute("insert into public.live_items (id, src, src_name, title, url, stance) "
                    "values ('t-pending','hn','Hacker News','待定的一条','https://e.com/1','事实')")
        cur.execute("insert into public.live_items (id, src, title, url, stance, state) "
                    "values ('t-ok','hn','已定的一条','https://e.com/2','事实','ok')")

        def as_role(role, sql, *a):
            cur.execute("set role %s" % role)
            try:
                cur.execute(sql, a)
                return cur.fetchall()
            finally:
                cur.execute("reset role")

        try:
            seen = [r[0] for r in as_role("anon", "select id from public.live_items order by id")]
            print("⑦ anon 看得到：%s" % seen)
            if "t-pending" in seen:
                fails.append("anon 能看到 pending 的行（越权）")
            if "t-ok" not in seen:
                fails.append("anon 看不到已定去向的行")
            # anon 写
            try:
                as_role("anon", "insert into public.live_items (id, src, title, stance) "
                                "values ('t-evil','hn','越权写入','事实')")
                fails.append("anon 竟然写进去了（RLS 没拦住）")
            except psycopg.errors.InsufficientPrivilege:
                print("⑦ anon 写入被拒（符合预期）")
            except psycopg.Error as e:
                print("⑦ anon 写入被拒：%s" % type(e).__name__)
        finally:
            cur.execute("reset role")

        # service_role 能写（模拟采集器）
        try:
            cur.execute("set role service_role")
            cur.execute("insert into public.live_items (id, src, title, stance) "
                        "values ('t-svc','hn','采集器写的','事实')")
            cur.execute("reset role")
            print("⑦ service_role 可写（采集器这条路通）")
        except Exception as e:
            cur.execute("reset role")
            fails.append("service_role 写不进去：%s" % e)

    if fails:
        print("\n没通过：")
        for f in fails:
            print(" -", f)
        return 1
    print("\n全部通过：13 列、id 主键、三索引、RLS 开、两条 policy、幂等、anon 读不到 pending 也写不进、service_role 能写。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
