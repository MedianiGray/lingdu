-- =====================================================================
-- 灵度统一大库 · 第 3 步：勾选记录（live_picks）的整理层
-- 放在 Supabase Dashboard → SQL Editor 里整段执行一次即可（幂等，可重复跑）。
-- 目的：让「我记下的」清单能即时读出来，而不是等下一次构建。
--      anon 不直接开 live_picks 的 SELECT（那会把全站设备的选择都暴露），
--      改为只给一个按设备取自己清单的函数。
-- =====================================================================

begin;

-- ---------------------------------------------------------------- 0
-- 权限兜底（与第 2 步同款，单独跑本文件也不缺）
grant usage on schema public to service_role;
grant select, insert, update, delete on all tables in schema public to service_role;
alter default privileges in schema public grant select, insert, update, delete on tables to service_role;

-- ---------------------------------------------------------------- 1
-- 索引：按条目反查「谁记了」、按设备取「我记了什么」（后者决定清单页的速度）
create index if not exists live_picks_item_idx        on public.live_picks (item_id);
create index if not exists live_picks_device_time_idx on public.live_picks (device, created_at desc);

-- ---------------------------------------------------------------- 2
-- 本设备的完整清单（join 内容）。security definer 绕过 live_picks / live_items 的 RLS，
-- 但只返回 p_device 这一台设备的行 —— 等价于「自己看自己的」，不扩大读面。
create or replace function public.live_my_picks_full(p_device text)
returns table (
  item_id      text,
  title        text,
  url          text,
  src          text,
  src_name     text,
  published_at timestamptz,
  gist         text,
  stance       text,
  action       text,
  note         text,
  picked_at    timestamptz
)
language sql
stable
security definer
set search_path = public
as $$
  select p.item_id,
         i.title,
         i.url,
         i.src,
         i.src_name,
         i.published_at,
         i.gist,
         i.stance,
         p.action,
         p.note,
         p.created_at
  from public.live_picks p
  left join public.live_items i on i.id = p.item_id
  where p.device = p_device
  order by p.created_at desc
  limit 2000
$$;

grant execute on function public.live_my_picks_full(text) to anon, authenticated, service_role;

-- ---------------------------------------------------------------- 3
-- 聚合视图：按来源 × 动作 统计，给看板和「哪些源真的被用」用
create or replace view public.v_live_picks_by_src as
select coalesce(i.src_name, '(条目已不在)') as src_name,
       p.action,
       count(*)                            as n,
       max(p.created_at)                   as last_at
from public.live_picks p
left join public.live_items i on i.id = p.item_id
group by 1, 2;

-- 按天 × 来源：看哪些日子真的在记、哪些日子断了
create or replace view public.v_live_picks_daily as
select (p.created_at at time zone 'Asia/Shanghai')::date as day,
       coalesce(i.src_name, '(条目已不在)')             as src_name,
       count(*)                                         as n
from public.live_picks p
left join public.live_items i on i.id = p.item_id
group by 1, 2;

commit;

-- ---------------------------------------------------------------- 4
-- 自检（跑完看这一段）
with chk as (
  select 'live_picks 现有行数 = '||(select count(*) from public.live_picks) as line
  union all select '清单函数可调用 = '||case when exists (
       select 1 from pg_proc p join pg_namespace n on n.oid=p.pronamespace
       where n.nspname='public' and p.proname='live_my_picks_full') then '是' else '否' end
  union all select '索引 = '||coalesce((
       select string_agg(indexname,', ') from pg_indexes
       where schemaname='public' and tablename='live_picks'),'(无)')
  union all select '聚合视图 = '||coalesce((
       select string_agg(table_name,', ') from information_schema.views
       where table_schema='public' and table_name like 'v_live_picks%'),'(无)')
)
select string_agg(line, chr(10) order by line) as report from chk;
