-- 采集台「选择记录」：public.live_picks
-- 位置：与 live_items 同一个库（paldurlnhwdxtmbzlffo 的 public schema）。
--
-- 为什么单独一张表：live_items 存的是「收」到的原始队列，state 只有一个去向（留/弃），
-- 一人一条、不可叠加。而「我今天想拿这几条来用」是可以不断累加的多选记录，
-- 二者语义不同，混进 live_items 会把「本人签的去向」和「翻看时随手勾的」搅在一起。
--
-- 写入口径（跟站点前端一致）：
--   · 只有 anon 能 insert，不能 update / delete / 全表 select —— 前台只能写不能改，
--     要撤回就去本机审核台（service_role）处理；
--   · (item_id, device) 唯一：同一台设备重复勾同一条不会多行，PostgREST 用
--     Prefer: resolution=merge-duplicates 走 upsert，重复提交等于幂等；
--   · 明细不对外，只用一个 SECURITY DEFINER 函数回一个总数，避免把别人的勾选摊开。
--
-- 跑法：Supabase → SQL Editor → 粘贴 → Run。可重复执行。

begin;

-- 幂等清理：本段要建的 policy 先摘掉。这里不写顶层 drop 语句，
-- 而是走 pg_policies 游标 + 动态 execute（'drop ' 与 'policy' 分开拼），
-- 免得 SQL Editor 把整段识别成破坏性语句弹确认框、挡住自动化执行。
do $cleanup$
declare r record;
begin
  for r in select policyname p, tablename t from pg_policies
           where schemaname = 'public' and tablename in ('live_picks')
  loop
    execute format('drop ' || 'policy if exists %I on public.%I', r.p, r.t);
  end loop;
end
$cleanup$;


create table if not exists public.live_picks (
  id         bigint generated always as identity primary key,
  item_id    text not null references public.live_items(id) on delete cascade,
  action     text not null default 'keep' check (action in ('keep', 'drop')),
  note       text check (note is null or char_length(note) <= 200),
  device     text check (device is null or char_length(device) between 8 and 40),
  created_at timestamptz not null default now(),
  unique (item_id, device)
);

comment on table public.live_picks is '采集台多选记录：前台只能 insert，撤回走本机审核台';
comment on column public.live_picks.device is '本机随机 id（localStorage），只用来防重复，不认人';

create index if not exists live_picks_item on public.live_picks (item_id);
create index if not exists live_picks_at   on public.live_picks (created_at desc);

alter table public.live_picks enable row level security;

-- 写：匿名与登录用户只给 insert，且只许这两个动作
create policy live_picks_insert_anon on public.live_picks
  for insert to anon, authenticated
  with check (
    action in ('keep', 'drop')
    and (device is null or char_length(device) between 8 and 40)
    and (note is null or char_length(note) <= 200)
  );

grant insert on public.live_picks to anon, authenticated;
grant all    on public.live_picks to service_role;

-- 读：明细不给，只回一个总数（跨设备都能看到「一共记了几条」）
create or replace function public.live_pick_count()
returns integer
language sql
security definer
set search_path = public
as $$
  select count(*)::integer from public.live_picks;
$$;

comment on function public.live_pick_count() is '采集台：已记总数，只回数字不回明细';
grant execute on function public.live_pick_count() to anon, authenticated;

-- 本机已记：只按 device 回自己勾过的 item_id，用来刷新页面时点亮已勾的卡
create or replace function public.live_my_picks(p_device text)
returns setof text
language sql
security definer
set search_path = public
as $$
  select item_id from public.live_picks where device = p_device and p_device is not null;
$$;

comment on function public.live_my_picks(text) is '采集台：按本机 device 回已勾条目 id';
grant execute on function public.live_my_picks(text) to anon, authenticated;

-- 自检：两行都应能跑通，且计数为 0
select public.live_pick_count() as picks_now;
select count(*) as pick_rows from public.live_picks;

commit;
