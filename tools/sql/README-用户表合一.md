# 统一大库 · 用户表合一（第 2 步）

## ⚠️ 执行状态：已完成（2026-12-30 生产执行）

**实际跑的是 `02b-merge-users-applied.sql`，不是下面这份 `02-merge-users.sql` 的复杂方案。**

因为执行前体检发现两表用户集合完全重合（id 交集 3 / 只在一侧各 0 / 无重名）、5 张业务表全空、外键孤儿全 0，
所以直接走了更短的路：补列 → 回填 → 外键重定向 → 4 个函数文本替换 → 删旧表 → 兼容视图重建 → 补授 `service_role`。

实测结论与全库对象清单见 `04-执行记录-2026-12-30.md`。下面第 2 节起的「视图投影 + INSTEAD OF 触发器 + legacy 留底」
是当时为「两表都有独立数据」设计的方案；本次数据重合度是 100%，用不上，故未采用。**以 02b + 04 为准。**

## 为什么合

上一轮把 `blog` schema 的 8 张表搬进了 `public`（同名加 `blog_` 前缀），`blog` 只留视图做旧地址兼容。
但用户表当时**没合**，库里还是两张：

| 表 | 来自 | 字段 | 行数（2026-12-29 实测） |
|---|---|---|---|
| `public.profiles` | 心理应用 | id / email / display_name / avatar_url / is_anonymous / created_at / last_login | 3 |
| `public.blog_profiles` | 博客 | id / username / bio / avatar_url / role / permissions / created_at / updated_at | 4 |

同一批人（`auth.users` 同一套），资料却分两处存 —— 这就是"一个统一大库"没做到底的地方。

## 合完是什么样（原设计方案，本次未采用——见顶部状态说明）

- **`public.profiles` 是唯一用户表**：两表字段取并集，按 `id` 合并，非空值优先，不覆盖。
- **`public.blog_profiles` 变成只读投影视图**：只出 `id / username / bio / avatar_url / role / created_at / updated_at`，
  不含 `email`、`permissions`；且只出 `username` 非空的真正博客账号（心理应用账号不会被扫出来）。
- **写操作经 `INSTEAD OF` 触发器落回 `profiles`**：旧前端对 `blog_profiles` 的增删改照旧能写，实际写进真表。
- **删除只清空公开资料，不删账号本体**：博客侧误删不会连带删掉心理应用账号。
- **`blog.profiles` 旧地址**继续可用，指到新视图。
- **`public.blog_profiles_legacy`** 留底原表（4 行），回滚用。
- 顺带补上 `service_role` 对 `public.blog_*` 的 `GRANT`（并库时漏了，实测 42501）。

## 怎么跑

1. 打开 `https://supabase.com/dashboard/project/paldurlnhwdxtmbzlffo/sql/new`（需登录你自己的账号）。
2. 把 `02-merge-users.sql` **整段**粘进编辑器。
3. 点 **Run**。含 `drop view` 会弹一次 "Potential issue" 确认，点确认执行。
4. 看最后的 `report` 那一行：应显示
   - `profiles 行数 = 7`（3 + 4，按 id 去重后可能是 7 或更少）
   - `service_role 仍缺 SELECT 的表 = (无)`
   - `仍指向 legacy 的外键 = (无)`
   - `profiles 新增列 = bio,permissions,role,updated_at,username`
   - `备份的函数定义 = fn:blog.ensure_profile() ...`

先跑 `01-inspect.sql` 可留一份执行前基线（不改任何东西，纯 SELECT）。

## 跑完怎么验（不需要登录，本机一条命令）

```bash
curl -s "https://paldurlnhwdxtmbzlffo.supabase.co/rest/v1/blog_profiles?select=*&limit=5" \
  -H "apikey: <anon>" -H "Authorization: Bearer <anon>"
```
应返回 username/bio/avatar_url/role，且**没有 email 字段**。

```bash
curl -s "https://paldurlnhwdxtmbzlffo.supabase.co/rest/v1/blog_posts?select=id&limit=1" \
  -H "apikey: <service>" -H "Authorization: Bearer <service>"
```
应从 `42501` 变成 `200`（grant 补上了）。

## 回滚

```sql
begin;
drop trigger if exists trg_blog_profiles_write on public.blog_profiles;
drop view  if exists public.blog_profiles;
alter table public.blog_profiles_legacy rename to blog_profiles;
-- 外键按 _ddl_backup / 原 pg_get_constraintdef 手动改回（脚本执行时的 notice 里有原名）
commit;
```
函数原文在 `public._ddl_backup` 里，`k` 形如 `fn:blog.ensure_profile()`，`v` 是完整 `CREATE OR REPLACE FUNCTION ...`，直接执行即可还原。

## 已知风险

- `blog.ensure_profile()` 用的是 `auth.uid()`，函数体里若写了 `insert into blog_profiles ... on conflict`，脚本第 7 步会把目标改写成 `public.profiles`（真表支持 upsert）。若改写后仍报错，看 `_ddl_backup` 里的原文手工调整。
- `profiles` 原有的 RLS 策略**不动**。安全投影视图走 definer 权限、只出安全列，不因为合表而放开敏感列。


---

## 顺带第 3 步：勾选记录的整理层（`03-live-picks-organize.sql`）

用户表合一之后，同一个 SQL Editor 里把 `03-live-picks-organize.sql` 也跑一遍（幂等）：

- `live_picks` 加两个索引：按条目反查「谁记了」、按设备取「我记了什么」（后者决定清单页快慢）。
- 建 `live_my_picks_full(p_device)`：只返回**这一台设备**的清单，join 上 `live_items` 的内容。
  不动 `live_picks` 的 RLS —— anon 仍然读不到全表，只能通过这个函数看自己的。
- 建 `v_live_picks_by_src` / `v_live_picks_daily` 两个聚合视图，看「哪些源真的被用」「哪些日子断了」。

跑完之后，`/ref/live/picks.html` 不必等下一次构建就能即时读出自己记的条目。
**没跑也不影响**：那一页会自动退回「构建时生成的静态版本」，不报错、不装死。

## 三步跑的顺序

1. `01-inspect.sql` —— 只读体检，先看清现状，不改任何东西。
2. `02-merge-users.sql` —— 用户表合一 + 补 service_role 权限。
3. `03-live-picks-organize.sql` —— 勾选记录的整理层。

三个文件都能重复跑（幂等），但**必须按顺序**：第 2 步之前先把第 1 步的 report 看一眼，尤其是
「blog_profiles 与 profiles 的 id 有交集」那几行，交集如果是 0，说明两套账号根本没共用人，合一就是纯并表。
