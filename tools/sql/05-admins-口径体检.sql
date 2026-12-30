-- 只读体检：管理员口径与站点配置的重复性判断（不改任何东西）
-- 背景：public 里还留着 public.admins（2 行）与 public.blog_site_config（1 行），
--       而 profiles.role 里已有 super_admin、site_settings 有 88 行。
--       跑这条只为查明：它们是「同一件事存两处」还是「不同站点/不同功能各用一套」。
-- 结论用法：若 fn_write_admins 为 (none)、admins_orphan_email 全是测试数据，
--       才谈得上把 admins 换成兼容视图；否则不要动权限体系。

select 'admins_rows' k, count(*)::text v from public.admins
union all select 'admins_cols',
  string_agg(column_name, ',' order by ordinal_position)
  from information_schema.columns where table_schema='public' and table_name='admins'
union all select 'profiles_admin_roles',
  coalesce(string_agg(role||'×'||n::text, ' ' order by role), '(none)')
  from (select role, count(*) n from public.profiles
        where role in ('admin','super_admin','superadmin') group by role) t
union all select 'admins_match_by_email', count(*)::text
  from public.admins a join public.profiles p on lower(p.email)=lower(a.email)
union all select 'admins_orphan_email', count(*)::text
  from public.admins a
  where not exists (select 1 from public.profiles p where lower(p.email)=lower(a.email))
-- 有没有函数读 admins
union all select 'fn_read_admins',
  coalesce(string_agg(n.nspname||'.'||p.proname, ','), '(none)')
  from pg_proc p join pg_namespace n on n.oid=p.pronamespace
  where n.nspname in ('public','blog')
    and (p.prosrc ilike '%from admins%' or p.prosrc ilike '%public.admins%'
         or p.prosrc ilike '%join admins%')
-- 有没有函数写 admins（有写入就不能简单改成视图）
union all select 'fn_write_admins',
  coalesce(string_agg(n.nspname||'.'||p.proname, ','), '(none)')
  from pg_proc p join pg_namespace n on n.oid=p.pronamespace
  where n.nspname in ('public','blog')
    and (p.prosrc ilike '%insert into admins%' or p.prosrc ilike '%insert into public.admins%'
         or p.prosrc ilike '%update admins%' or p.prosrc ilike '%delete from admins%')
-- admins 上有没有 RLS 与策略（决定换成视图后权限会怎么变）
union all select 'admins_policies',
  coalesce(string_agg(policyname||'/'||cmd, ','), '(none)')
  from pg_policies where schemaname='public' and tablename='admins'
union all select 'site_settings_cols',
  string_agg(column_name, ',' order by ordinal_position)
  from information_schema.columns where table_schema='public' and table_name='site_settings'
union all select 'blog_site_config_site_name',
  coalesce((select site_name from public.blog_site_config limit 1), '(empty)')
union all select 'site_settings_first_row',
  coalesce((select row_to_json(t)::text from (select * from public.site_settings limit 1) t), '(empty)');
