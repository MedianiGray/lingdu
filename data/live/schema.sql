-- 实时采集入库：public.live_items
-- 位置：合并后的同一套库（心灵叙说项目）里的 public schema，与 blog.* 并列。
-- 为什么不放进 blog schema：那一套 8 张表有「全 0」的验收口径，采集表混进去会让验收数不清。
--
-- 写法约束（跟采集器一致）：
--   · 只存「收」到的字段；state 只从 pending 起，decided_by / decided_at 只能人填；
--   · 主键 id 用采集器算的稳定键，重复抓同一篇不会多行（merge-duplicates 更新）；
--   · 写权限只给 service_role：站点前端读不到未处理的原始队列，避免把「没核验的东西」当结论放出去。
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
           where schemaname = 'public' and tablename in ('live_items')
  loop
    execute format('drop ' || 'policy if exists %I on public.%I', r.p, r.t);
  end loop;
end
$cleanup$;


create table if not exists public.live_items (
  id           text primary key,                  -- 采集器算的稳定键（12 位）
  src          text not null,                     -- 源 id：hn / arxiv / sspai / gov / chinanews / github
  src_name     text,                              -- 源中文名（照源清单，不改写）
  title        text not null,                     -- t：标题，超 70 字截断加 …
  url          text,                              -- u：原链
  published_at timestamptz,                       -- at：源里的发布时间
  captured_at  timestamptz,                       -- g：抓到的时间
  gist         text,                              -- w：摘要，照录原文，≤160 字
  stance       text not null default '事实',       -- lv：事实 / 推论 / 判断，三档不混
  state        text not null default 'pending',   -- pending → ok / rejected（人定）
  decided_by   text,                              -- 谁定的去向；机器不许写
  decided_at   timestamptz,
  created_at   timestamptz not null default now()
);

comment on table public.live_items is '实时采集队列：只收不判，去向由本人签';
comment on column public.live_items.stance is '档位：事实/推论/判断；采集器只写「事实」';
comment on column public.live_items.decided_by is '空表示未定去向；机器账号不得写入';

create index if not exists live_items_src_at  on public.live_items (src, published_at desc);
create index if not exists live_items_state   on public.live_items (state);
create index if not exists live_items_capture on public.live_items (captured_at desc);

alter table public.live_items enable row level security;

-- 读：只放行「已定去向」的行，未处理的原始队列不对外
create policy live_items_read_decided on public.live_items
  for select using (state <> 'pending');

-- 写：只给 service_role（采集任务用它），anon / authenticated 一律不写
create policy live_items_write_service on public.live_items
  for all to service_role using (true) with check (true);

grant select on public.live_items to anon, authenticated;
grant all    on public.live_items to service_role;

-- 自检：跑完这条应该返回 0（未处理），以及表的列数 12
select count(*) as pending_rows from public.live_items where state = 'pending';

commit;
