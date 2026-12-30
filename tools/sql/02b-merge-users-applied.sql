-- =====================================================================
-- 02b 用户表合一 · 生产已执行版（2026-12-30 在 Dashboard SQL Editor 跑通）
-- 项目：paldurlnhwdxtmbzlffo（MedianiGray's Project）
-- 对照：02-merge-users.sql 是「备而未用」的加固版，本文件才是实际落库的原文。
-- 一次事务，失败整体回滚。
--
-- 执行前实测前提（全部满足才敢跑）：
--   profiles 3 行 / blog_profiles 3 行
--   id 交集 3、blog_only 0、profiles_only 0   → 用户集合完全重合
--   lower(username) 重复组 0                  → 无重名
--   blog_posts/comments/community_posts/community_replies/favorites 全 0 行
--   5 条外键孤儿全 0
--   4 个函数（blog.ensure_profile / handle_new_user / is_admin / is_super_admin）
--     各只引用 blog_profiles 1 次 → 文本替换安全
-- =====================================================================

begin;

-- ① profiles 补列（avatar_url 原有，不重复加）
alter table public.profiles add column if not exists username text;
alter table public.profiles add column if not exists bio text;
alter table public.profiles add column if not exists role text not null default 'user';
alter table public.profiles add column if not exists permissions jsonb not null default '[]'::jsonb;
alter table public.profiles add column if not exists updated_at timestamptz not null default now();

-- ② 按 id 回填，只填空值，不覆盖已有
update public.profiles p
set username = coalesce(nullif(p.username,''), b.username),
    bio = coalesce(p.bio, b.bio),
    role = coalesce(nullif(b.role,''), p.role, 'user'),
    permissions = coalesce(b.permissions, p.permissions, '[]'::jsonb),
    avatar_url = coalesce(nullif(p.avatar_url,''), b.avatar_url),
    updated_at = coalesce(b.updated_at, p.updated_at, now())
from public.blog_profiles b
where b.id = p.id;

-- ③ username 唯一（不分大小写），空值不参与
create unique index if not exists profiles_username_lower_uidx
  on public.profiles (lower(username)) where username is not null;

-- ④ 五条外键从 blog_profiles(id) 重定向到 profiles(id)，保留原删除动作
alter table public.blog_posts drop constraint if exists blog_posts_user_id_fkey;
alter table public.blog_posts add constraint blog_posts_user_id_fkey
  foreign key (user_id) references public.profiles(id) on delete set null;

alter table public.blog_comments drop constraint if exists blog_comments_user_id_fkey;
alter table public.blog_comments add constraint blog_comments_user_id_fkey
  foreign key (user_id) references public.profiles(id) on delete cascade;

alter table public.blog_community_posts drop constraint if exists blog_community_posts_user_id_fkey;
alter table public.blog_community_posts add constraint blog_community_posts_user_id_fkey
  foreign key (user_id) references public.profiles(id) on delete cascade;

alter table public.blog_community_replies drop constraint if exists blog_community_replies_user_id_fkey;
alter table public.blog_community_replies add constraint blog_community_replies_user_id_fkey
  foreign key (user_id) references public.profiles(id) on delete cascade;

alter table public.blog_favorites drop constraint if exists blog_favorites_user_id_fkey;
alter table public.blog_favorites add constraint blog_favorites_user_id_fkey
  foreign key (user_id) references public.profiles(id) on delete cascade;

-- ⑤ 四个函数：取定义 → 文本替换表名 → 原地覆盖（签名不变，OID 不变）
do $$
declare r record; def text;
begin
  for r in select p.oid from pg_proc p join pg_namespace n on n.oid=p.pronamespace
           where n.nspname='blog' and p.prosrc ilike '%blog_profiles%' loop
    def := pg_get_functiondef(r.oid);
    def := replace(def, 'public.blog_profiles', 'public.profiles');
    def := replace(def, 'blog_profiles', 'profiles');
    execute def;
  end loop;
end $$;

-- ⑥ 旧地址兼容视图先拆（它依赖旧表），旧表随后删
drop view if exists blog.profiles cascade;
drop table if exists public.blog_profiles cascade;

-- ⑦ 兼容视图重建，指向唯一用户表；security_invoker 保证仍受 RLS 约束
create view blog.profiles with (security_invoker = true) as
select id, username, bio, avatar_url, role, permissions, created_at, updated_at
from public.profiles;

-- ⑧ 补 service_role 读写（原来 8 张 blog_* 只缺 SELECT，导致 42501）
do $$
declare t text;
begin
  for t in select tablename from pg_tables where schemaname='public' loop
    execute format('grant select, insert, update, delete on public.%I to service_role', t);
  end loop;
end $$;

-- ⑨ 自检（2026-12-30 实测输出）
select 'profiles_rows' k, count(*)::text v from public.profiles               -- 3
union all select 'blog_profiles_gone', case when to_regclass('public.blog_profiles') is null then 'yes' else 'NO' end  -- yes
union all select 'profiles_with_username', count(*)::text from public.profiles where username is not null            -- 3
union all select 'svc_missing_select', coalesce(string_agg(t.table_name,','),'(none)') from information_schema.tables t
 where t.table_schema='public' and t.table_type='BASE TABLE'
   and not exists (select 1 from information_schema.role_table_grants g
     where g.table_schema='public' and g.table_name=t.table_name and g.grantee='service_role' and g.privilege_type='SELECT')  -- (none)
union all select 'fk_to_old_table', count(*)::text from pg_constraint
 where confrelid = (select c.oid from pg_class c where c.relname='blog_profiles' and c.relnamespace='public'::regnamespace)  -- 0
union all select 'view_rows', count(*)::text from blog.profiles;                                                      -- 3

commit;

-- =====================================================================
-- 回滚（若必须退回，全在事务里做）
--   1) create table public.blog_profiles (like 结构见下) 并回灌数据
--      create table public.blog_profiles (
--        id uuid primary key, username text, bio text, avatar_url text,
--        role text not null default 'user', permissions jsonb not null default '[]'::jsonb,
--        created_at timestamptz not null default now(), updated_at timestamptz
--      );
--      insert into public.blog_profiles (id, username, bio, avatar_url, role, permissions, created_at, updated_at)
--        select id, username, bio, avatar_url, role, permissions, created_at, updated_at from public.profiles;
--   2) 五条外键改回 references public.blog_profiles(id)
--   3) 四个函数把 profiles 替换回 blog_profiles（同样的 do $$ 循环，方向取反）
--   4) drop view blog.profiles; 依赖旧表重建
--   注意：profiles 上新增的 5 列不回滚（留着无害，且线上已按新结构读）
-- =====================================================================
