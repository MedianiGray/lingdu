-- 统一大库 · 第 2 步执行前的只读基线（不建表、不改数据、不弹确认框）
-- 在 Supabase Dashboard → SQL Editor 整段跑一次，把 report 那一行存下来。

with cols as (
  select 'COL '||table_name||'.'||column_name||' '||data_type||' null='||is_nullable||' def='||coalesce(column_default,'-') as line
  from information_schema.columns where table_schema='public' and table_name in ('profiles','blog_profiles')
), con as (
  select 'CON '||conrelid::regclass::text||' | '||conname||' | '||pg_get_constraintdef(oid) as line
  from pg_constraint where conrelid::regclass::text in ('public.profiles','public.blog_profiles')
), ref as (
  select 'REF '||conrelid::regclass::text||' | '||conname||' | '||pg_get_constraintdef(oid) as line
  from pg_constraint
  where contype='f' and confrelid::regclass::text in ('public.profiles','public.blog_profiles')
), pol as (
  select 'POL '||tablename||' | '||policyname||' | '||cmd||' | r='||array_to_string(roles,',')||' | u='||coalesce(qual,'-')||' | c='||coalesce(with_check,'-') as line
  from pg_policies where schemaname='public' and tablename in ('profiles','blog_profiles')
), idx as (
  select 'IDX '||tablename||' | '||indexname||' | '||indexdef as line
  from pg_indexes where schemaname='public' and tablename in ('profiles','blog_profiles')
), dat as (
  select 'DATA profiles '||count(*)||' rows: '||coalesce(string_agg(coalesce(email,'-')||'/'||coalesce(display_name,'-'),' ; '),'-') as line from public.profiles
  union all
  select 'DATA blog_profiles '||count(*)||' rows: '||coalesce(string_agg(coalesce(username,'-')||'/'||coalesce(role,'-'),' ; '),'-') from public.blog_profiles
  union all
  -- 两表 id 交集：交集为 0 说明两套账号从来没共用人，合一就是纯并表；不为 0 说明是同一批人，合并要按 id 覆盖取值
  select 'OVERLAP id in both = '||(
    select count(*) from (
      select id from public.blog_profiles intersect select id from public.profiles
    ) x)||' ; blog-only = '||(
    select count(*) from public.blog_profiles where id not in (select id from public.profiles))||' ; profiles-only = '||(
    select count(*) from public.profiles where id not in (select id from public.blog_profiles))
  union all
  -- 重名：不同 id 撞同一个用户名，会让唯一索引建不起来，先在这里看清有几组
  select 'DUPUSER lower(username) dup groups = '||(
    select count(*) from (
      select lower(username) from public.blog_profiles where username is not null
      group by 1 having count(*) > 1) d)
), svc as (
  select 'SVCNOSELECT '||coalesce(string_agg(t.table_name,','),'(none)') as line
  from information_schema.tables t
  where t.table_schema='public' and t.table_type='BASE TABLE'
    and not exists (select 1 from information_schema.role_table_grants g
      where g.table_schema='public' and g.table_name=t.table_name and g.grantee='service_role' and g.privilege_type='SELECT')
), fns as (
  select 'FN '||n.nspname||'.'||p.proname||'('||pg_get_function_identity_arguments(p.oid)||')' as line
  from pg_proc p join pg_namespace n on n.oid = p.pronamespace
  where n.nspname in ('blog','public') and p.prokind='f'
    and (p.proname like '%profile%' or p.proname in ('is_admin','is_super_admin'))
), oldview as (
  select 'BLOGSCHEMAVIEWS '||coalesce(string_agg(table_name,','),'(none)') as line
  from information_schema.views where table_schema='blog'
)
select string_agg(line, chr(10) order by line) as report
from (select * from cols union all select * from con union all select * from ref union all select * from pol
      union all select * from idx union all select * from dat union all select * from svc
      union all select * from fns union all select * from oldview) u;
