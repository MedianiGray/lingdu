-- =====================================================================
-- 灵度统一大库 · 第 6 步：把「这条什么时候采的」钉死（captured_at 守卫）
-- 在 Supabase Dashboard → SQL Editor 整段执行一次（幂等，可重复跑）。
-- =====================================================================
-- 为什么需要这一层：
--   live_to_db.py 原来用 Prefer: resolution=merge-duplicates，每条提交都带着
--   captured_at，于是每次采集重遇旧记录，都把它「什么时候采的」改写成当下。
--   后果不是丢数据，是历史归属整体向今天迁移——归档页 12-31 从 471 条掉到 326 条，
--   01-01 涨到 172 条，谁也说不清某条到底是哪天采的。
--   写层已经改成 ignore-duplicates（重遇不动整行），但那是「调用方守规矩」。
--   这里加的是库自己的约束：不管谁、用什么姿势 update，captured_at 都不许变。
--
-- 唯一例外：专门回写漂移批次时，在同一个事务里先放行
--   begin; set local lingdu.rewrite_time = 'on'; update ...; commit;
--   跑完自动失效，不会留后门常开。
-- =====================================================================

begin;

create or replace function public.live_items_guard_time()
returns trigger
language plpgsql
as $$
begin
  -- 1) 采集时间只认第一次写进来的那一个。任何 update 想改，一律按原值退回。
  if new.captured_at is distinct from old.captured_at then
    if coalesce(current_setting('lingdu.rewrite_time', true), '') <> 'on' then
      new.captured_at := old.captured_at;
    end if;
  end if;

  -- 2) 入库时间同理，只认第一次。
  if new.created_at is distinct from old.created_at then
    new.created_at := old.created_at;
  end if;

  return new;
end
$$;

drop trigger if exists live_items_guard_time_biu on public.live_items;
create trigger live_items_guard_time_biu
  before update on public.live_items
  for each row
  execute function public.live_items_guard_time();

commit;

-- ---------------------------------------------------------------- 自证
-- 下面这段会真的去改一条记录的时间，改完自己抛异常回滚，只留 NOTICE。
-- 期望输出：拦住，时间没被改
do $$
declare
  v_id   text;
  v_old  timestamptz;
  v_new  timestamptz;
begin
  select id, captured_at into v_id, v_old
    from public.live_items
   order by captured_at asc
   limit 1;

  if v_id is null then
    raise notice '跳过自证：live_items 是空的';
    return;
  end if;

  begin
    update public.live_items
       set captured_at = timestamptz '2000-01-01 00:00:00+00'
     where id = v_id;

    select captured_at into v_new from public.live_items where id = v_id;

    raise notice '守卫结果：样本 % / 原值 % / 改后 % / %',
      v_id, v_old, v_new,
      case when v_new = v_old then '拦住，时间没被改' else '没拦住，请查触发器是否装上' end;

    -- 回滚这次试探，不把改动留在库里
    raise exception 'selftest-rollback';
  exception
    when others then
      if sqlerrm <> 'selftest-rollback' then
        raise;
      end if;
  end;
end
$$;
