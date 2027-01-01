-- 采集台「已选 / 存疑」的浏览器写入口。
-- 现状（2026-01-02 实测）：用页面里的 anon key 往 live_picks 插一行，PostgREST 回
--   42501 new row violates row-level security policy for table "live_picks"（HTTP 401）
-- 于是只能记本机，换设备就丢。这条 SQL 给 anon 开一条「只能插、不能读别人、不能改删」的口子。
-- 由本人在 Supabase 控制台 → SQL Editor 里粘一次执行即可（涉及账号权限，别人不代办）。
-- 执行完不用改任何前端代码：页面下一次写入就会成功，「库里共记 N 条」跟着涨。

alter table public.live_picks enable row level security;

-- 只允许匿名插入；device 必须是客户端自己生成的那串（长度上限防灌库）
drop policy if exists live_picks_anon_insert on public.live_picks;
create policy live_picks_anon_insert on public.live_picks
  for insert to anon
  with check (
    char_length(device) between 8 and 40
    and action in ('keep', 'doubt')
    and item_id is not null
  );

-- 不加 select / update / delete 策略：匿名写进来的行读不走、改不了、删不掉。
-- 读数走 rpc/live_my_picks_full(p_device) 与 rpc/live_pick_count()，都是数据库里的函数，按设备号返回。
