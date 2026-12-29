-- =====================================================================
-- 灵度统一大库 · 第 2 步：用户表合一 + 补 service_role 权限
-- 放在 Supabase Dashboard → SQL Editor 里整段执行一次即可（幂等，可重复跑）。
-- 前置：第 1 步并库（blog schema 8 张表已搬进 public.blog_*）已完成。
-- 目标：public.profiles 成为唯一用户表；public.blog_profiles 降为对外安全投影视图；
--       blog schema 的旧地址与旧函数继续可用。
-- =====================================================================

begin;

-- ---------------------------------------------------------------- 0
-- 补权限：上一轮并库建表后漏了 service_role 的 grant（实测 GET /rest/v1/blog_posts 报 42501）
grant usage on schema public to service_role;
grant select, insert, update, delete on all tables in schema public to service_role;
grant usage, select on all sequences in schema public to service_role;
alter default privileges in schema public grant select, insert, update, delete on tables to service_role;

-- ---------------------------------------------------------------- 0.5
-- 先把要动的函数原文存进库，出问题能照着回滚（也方便之后直接查出来看）
create table if not exists public._ddl_backup (k text primary key, v text, at timestamptz default now());
insert into public._ddl_backup (k, v)
select 'fn:'||n.nspname||'.'||p.proname||'('||pg_get_function_identity_arguments(p.oid)||')',
       pg_get_functiondef(p.oid)
from pg_proc p join pg_namespace n on n.oid = p.pronamespace
where n.nspname in ('blog','public')
  and (p.proname like '%profile%' or p.proname in ('is_admin','is_super_admin'))
on conflict (k) do update set v = excluded.v, at = now();

-- ---------------------------------------------------------------- 1
-- 把博客侧字段并入 profiles（缺什么补什么，不动已有列）
alter table public.profiles add column if not exists username text;
alter table public.profiles add column if not exists bio text;
alter table public.profiles add column if not exists role text default 'user';
alter table public.profiles add column if not exists permissions jsonb;
alter table public.profiles add column if not exists updated_at timestamptz default now();
-- 有的库 email 是 NOT NULL，博客账号未必有邮箱，放宽
do $$
begin
  if exists (
    select 1 from information_schema.columns
    where table_schema='public' and table_name='profiles' and column_name='email' and is_nullable='NO'
  ) then
    alter table public.profiles alter column email drop not null;
  end if;
end $$;
-- ---------------------------------------------------------------- 1.5
-- 建唯一索引前必须先消歧：两个不同 id 撞同一个用户名，会让整段 DDL 事务报错回滚。
-- 处理原则：保留最早的那个，后来的清空用户名（数据不丢，只是放弃重名，notice 留痕）。
do $$
declare r record; n int := 0; dup int;
begin
  if exists (select 1 from information_schema.tables
             where table_schema='public' and table_name='blog_profiles' and table_type='BASE TABLE') then
    for r in
      select id, username from (
        select id, username,
               row_number() over (partition by lower(username) order by created_at nulls last, id) as rn
        from public.blog_profiles
        where username is not null
      ) t where rn > 1
    loop
      update public.blog_profiles set username = null where id = r.id;
      raise notice '用户名重复，已置空：id=% 原用户名=%', r.id, r.username;
      n := n + 1;
    end loop;
    raise notice 'blog_profiles 内重名消歧 % 条', n;
  end if;
  -- profiles 侧（补列后一般是全 NULL）也查一遍，有重名就明说出来，不静默失败
  select count(*) into dup from (
    select lower(username) from public.profiles where username is not null
    group by 1 having count(*) > 1) d;
  if dup > 0 then
    raise notice '注意：profiles 内已有 % 组重名，将在建唯一索引时报错，需人工处理', dup;
  end if;
end $$;

-- ---------------------------------------------------------------- 2
-- 数据搬迁：blog_profiles(基表) -> profiles，按 id 合并，非空优先
do $$
begin
  if exists (
    select 1 from information_schema.tables
    where table_schema='public' and table_name='blog_profiles' and table_type='BASE TABLE'
  ) then
    execute $q$
      insert into public.profiles (id, username, bio, avatar_url, role, permissions, created_at, updated_at)
      select id, username, bio, avatar_url, coalesce(role,'user'), permissions,
             coalesce(created_at, now()), coalesce(updated_at, now())
      from public.blog_profiles
      on conflict (id) do update set
        username    = coalesce(public.profiles.username,    excluded.username),
        bio         = coalesce(public.profiles.bio,         excluded.bio),
        avatar_url  = coalesce(public.profiles.avatar_url,  excluded.avatar_url),
        role        = coalesce(public.profiles.role,        excluded.role),
        permissions = coalesce(public.profiles.permissions, excluded.permissions),
        updated_at  = greatest(coalesce(public.profiles.updated_at, excluded.updated_at),
                               coalesce(excluded.updated_at, now()))
    $q$;
  end if;
end $$;

-- ---------------------------------------------------------------- 2.5
-- 搬到 profiles 之后再建唯一索引（顺序不能反：先建索引再搬迁，撞名会直接炸）
do $$
begin
  if not exists (select 1 from pg_indexes where schemaname='public' and indexname='profiles_username_key') then
    create unique index profiles_username_key on public.profiles (lower(username)) where username is not null;
    raise notice '已建唯一索引 profiles_username_key';
  end if;
end $$;

-- ---------------------------------------------------------------- 3
-- 外键重定向：所有引用 blog_profiles 的 FK 改指 profiles（先删后建，保住原 on delete 行为）
do $$
declare r record; ddl text;
begin
  if exists (select 1 from information_schema.tables
             where table_schema='public' and table_name='blog_profiles' and table_type='BASE TABLE') then
    for r in
      select conrelid::regclass::text as tbl, conname, pg_get_constraintdef(oid) as def
      from pg_constraint
      where contype='f' and confrelid = 'public.blog_profiles'::regclass
    loop
      execute format('alter table %s drop constraint %I', r.tbl, r.conname);
      ddl := regexp_replace(r.def, 'REFERENCES\s+public\.blog_profiles', 'REFERENCES public.profiles');
      ddl := regexp_replace(ddl, 'REFERENCES\s+blog_profiles', 'REFERENCES public.profiles');
      ddl := regexp_replace(ddl, 'REFERENCES\s+"?blog_profiles"?', 'REFERENCES public.profiles');
      execute format('alter table %s add constraint %I %s', r.tbl, r.conname, ddl);
      raise notice 'FK 重定向: % -> profiles', r.conname;
    end loop;
  end if;
end $$;

-- ---------------------------------------------------------------- 4
-- 原基表改名留底（不删，出问题可回滚）
do $$
begin
  if exists (select 1 from information_schema.tables
             where table_schema='public' and table_name='blog_profiles' and table_type='BASE TABLE') then
    alter table public.blog_profiles rename to blog_profiles_legacy;
  end if;
end $$;

-- ---------------------------------------------------------------- 5
-- 对外安全投影：只暴露公开资料列（不含 email / permissions），
-- 只出真正的博客账号（username 非空），避免把心理应用账号扫出来。
create or replace view public.blog_profiles as
select id, username, bio, avatar_url, coalesce(role,'user') as role, created_at, updated_at
from public.profiles
where username is not null;

alter view public.blog_profiles set (security_invoker = false);  -- definer 只读投影：绕过基表 RLS 但不泄露敏感列
grant select on public.blog_profiles to anon, authenticated, service_role;
grant insert, update, delete on public.blog_profiles to authenticated, service_role;

-- ---------------------------------------------------------------- 6
-- 写转发：旧前端对 blog_profiles 的增删改落到 profiles
create or replace function public.blog_profiles_write() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  if tg_op = 'INSERT' then
    insert into public.profiles (id, username, bio, avatar_url, role, created_at, updated_at)
    values (coalesce(new.id, gen_random_uuid()), new.username, new.bio, new.avatar_url,
            coalesce(new.role,'user'), coalesce(new.created_at, now()), now())
    on conflict (id) do update set
      username   = coalesce(excluded.username,   public.profiles.username),
      bio        = coalesce(excluded.bio,        public.profiles.bio),
      avatar_url = coalesce(excluded.avatar_url, public.profiles.avatar_url),
      role       = coalesce(excluded.role,       public.profiles.role),
      updated_at = now();
    return new;
  elsif tg_op = 'UPDATE' then
    update public.profiles set
      username   = coalesce(new.username,   username),
      bio        = coalesce(new.bio,        bio),
      avatar_url = coalesce(new.avatar_url, avatar_url),
      role       = coalesce(new.role,       role),
      updated_at = now()
    where id = old.id;
    return new;
  else
    -- 删除只清空公开资料，不删账号本体（避免博客侧误删心理应用账号）
    update public.profiles
       set username = null, bio = null, avatar_url = null, updated_at = now()
     where id = old.id;
    return old;
  end if;
end $$;

drop trigger if exists trg_blog_profiles_write on public.blog_profiles;
create trigger trg_blog_profiles_write
  instead of insert or update or delete on public.blog_profiles
  for each row execute function public.blog_profiles_write();

-- ---------------------------------------------------------------- 7
-- 旧函数改指向：blog.ensure_profile 之类仍在写 blog_profiles 的，改写到 profiles
do $$
declare r record; body text; hit int := 0;
begin
  for r in
    select n.nspname, p.proname, pg_get_functiondef(p.oid) as def
    from pg_proc p join pg_namespace n on n.oid = p.pronamespace
    where n.nspname in ('blog','public')
      and p.prokind = 'f'
      and p.proname <> 'blog_profiles_write'     -- 刚建的那个写转发函数既不用改，也不能被改名
      and (p.proname like '%profile%' or p.proname in ('is_admin','is_super_admin'))
  loop
    body := r.def;
    body := replace(body, 'blog.blog_profiles', 'public.profiles');
    body := replace(body, 'public.blog_profiles', 'public.profiles');
    body := replace(body, 'blog.profiles',       'public.profiles');
    body := replace(body, 'blog_profiles',       'profiles');
    if body <> r.def then
      execute body;
      hit := hit + 1;
      raise notice '函数改指 profiles: %.%', r.nspname, r.proname;
    end if;
  end loop;
  raise notice '共改写函数 % 个', hit;
end $$;

-- ---------------------------------------------------------------- 8
-- blog schema 旧地址跟随（原来指基表，改名后要指过来）
drop view if exists blog.profiles cascade;
create view blog.profiles with (security_invoker = true) as
select * from public.blog_profiles;
grant select on blog.profiles to anon, authenticated, service_role;

commit;

-- ---------------------------------------------------------------- 9
-- 自检报告（跑完看这一段）
with chk as (
  select 'profiles 行数 = '||(select count(*) from public.profiles) as line
  union all select '博客可读行数（视图）= '||(select count(*) from public.blog_profiles)
  union all select 'blog_profiles_legacy 留底表 = '||coalesce(to_regclass('public.blog_profiles_legacy')::text,'(无)')
  union all select 'service_role 仍缺 SELECT 的表 = '||coalesce((
     select string_agg(t.table_name,',') from information_schema.tables t
     where t.table_schema='public' and t.table_type='BASE TABLE'
       and not exists (select 1 from information_schema.role_table_grants g
         where g.table_schema='public' and g.table_name=t.table_name
           and g.grantee='service_role' and g.privilege_type='SELECT')),'(无)')
  union all select '仍指向 legacy 的外键 = '||coalesce((
     select string_agg(conname,',') from pg_constraint
     where contype='f' and confrelid = to_regclass('public.blog_profiles_legacy')),'(无)')
  union all select 'profiles 新增列 = '||(
     select string_agg(column_name,',') from information_schema.columns
     where table_schema='public' and table_name='profiles'
       and column_name in ('username','bio','role','permissions','updated_at'))
  union all select '备份的函数定义 = '||coalesce((select string_agg(k,', ') from public._ddl_backup),'(无)')
)
select string_agg(line, chr(10) order by line) as report from chk;
