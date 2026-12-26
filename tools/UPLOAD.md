# 怎么把改动传上去（两条通道 + 三条纪律）

站上的 `docs/**` 全是构建产物，真正要保管的是 `site/**`、`data/**`、`tools/**`。
改动上传到 GitHub 有两条通道，判据很简单：**git 能握手就走 git，不能就走 API。**

| | 通道 A：git push | 通道 B：GitHub API 直写 |
|---|---|---|
| 依赖 | 本机到 github.com 的 SSH/443 | 只要能 HTTPS 到 api.github.com |
| 本机现状 | **可用**（SSH key 已配，`ssh -T git@github.com` 回 `Hi MedianiGray!`） | **缺 token**（环境里的 `GITHUB_TOKEN` 返回 401） |
| 是否搬 .git 对象 | 搬，本地与远端历史一致 | 不搬，服务端生成 commit，本地需另行对齐 |
| 适合 | 日常 | clone/fetch 卡在 TLS 握手、或不想在本地留仓库 |
| 脚本 | `git` | `tools/gh_api_push.py` |

## 通道 A：git push

```bash
cd /home/user/work/tiku-hub
python3 -X utf8 tools/build_verify.py        # 先验产物（见下）
git add -A
git commit -m "参考库：…"
git push origin main
```

被拒（`! [rejected] ... fetch first`）说明另一个会话刚推过，按这个顺序处理：

```bash
git fetch origin
git log --oneline HEAD..origin/main          # 看清对方加了什么
git pull --rebase
# 冲突只会在 docs/** 产物上：取对方的（--theirs），别手改
python3 -X utf8 tools/build_*.py             # 用本地源码重建，覆盖冲突产物
git add -A && git rebase --continue
git push origin main
```

要点：**冲突永远在产物上解决，靠重跑构建，不靠合并 HTML。**

## 通道 B：GitHub 内容/树接口直写

```bash
export GITHUB_TOKEN=ghp_xxx                  # 需要 repo 写权限
python3 tools/gh_api_push.py --dry-run       # 只看会动哪些文件
python3 tools/gh_api_push.py -m "参考库：006 条 + R27"
git fetch origin && git reset --hard origin/main   # API 不搬 .git，本地要手动对齐
```

它按 blob → tree → commit → 更新 ref 的顺序走，**任意多个文件合成一条提交**。
逐文件调 contents 接口会产生一串碎片提交（上一轮就吃过这个：五个提交讲一件事，事后自己都读不懂）。

脚本内置乐观锁：写之前重新取一次 ref 的 sha，远端在这期间被推过就中止。这是并发场景的必备动作 ——
两个会话同时在改同一仓库时，不重取 sha 就等于盲写。

## 三条纪律（两条通道都要守）

**1. 不手改 `docs/`。** 手改能立刻上线，但下一轮重建就被冲掉，而且此后没人分得清哪些差异是构建漂移。
要改页面就改 `site/` 或 `tools/build_*.py`，然后重建。

**2. 一次提交讲完一件事。** 源码 + 数据 + 产物一起提。拆成五条只是把复杂度留给读历史的人。

**3. 提交前先证明「产物出自源码」。** 跑：

```bash
python3 tools/build_verify.py          # 验 /ref/ 与 /ports/（快）
python3 tools/build_verify.py --site all   # 连主站一起验（慢）
```

它拿当前 commit 里的产物当基准，重跑仓库自带构建脚本，然后逐字节比，输出三类：
完全一致 / 仅「构建于 <时刻>」这行不同 / 内容真的不同。最后一级就是漂移，先查再提。

这条做法的价值不在「验一遍」，在于**一致性本身是证据**：六个产物五个逐字节全同、
只有审核台差 1359 字节，而那 1359 字节正好是新增的一条 R9 —— 差异能被解释，才敢说产物可信。

## 这轮的实测记录（2026-12-26）

第一次跑 `build_verify.py` 的结果：

```
[ref]   逐字节一致 17 个文件，差异 0 个
[ports] 逐字节一致 0 个文件，差异 1 个
        改动 +0 B  docs/ports/index.html
```

`+0 B 却内容不同` —— 查下去是 `tools/build_ports.py` 的 `boot_time()` 用了本地时钟，
页面里那行「构建于 2026-12-26 17:23」每次构建都变。这不是手改产物，是**构建不可复现**。

两处处置：

- `boot_time()` 改成可钉住：优先 `LINGDU_BOOT` 环境变量，其次当前 commit 的提交时刻，最后才用本地时钟。
  修完连跑两次构建，字节完全一致。
- `build_verify.py` 加了元数据归一：比对前把 `YYYY-MM-DD HH:MM` 这类似是而非的时刻抹成占位符再比。
  否则这行时间会让每次验证都报差异，真正的内容漂移就被噪音淹掉。

同理，`build_site.py` 里的 `__BUILD_DATE__` 是日期级（同日内重建稳定），暂未改动；
要严格可复现时用 `LINGDU_BOOT=2026-12-26 python3 tools/build_verify.py --site all` 钉住。

第二次跑，`docs/ports/index.html` 仍差一行，但内容差异只剩 `只在仓库里 … 44.2 MB` → `44.1 MB`。
查下来不是构建问题：那 0.1 MB 是上一轮提交时**本地未提交的数据文件**留在产物里的痕迹，
仓库里并不存在这些文件。重建得到 44.1 才是仓库的真实状态 —— 也就是说，
逐字节比对除了防手改，还会顺手暴露「产物里写了仓库里没有的东西」。

还有一次是自己踩的：早期版本的回滚写成了 `git checkout -- .`，跑一次验证就把同时在改的
`tools/` 源码一起抹了（`boot_time` 的修改就是这么丢的，回头还以为是没生效）。
现在回滚范围限定为 `git checkout -- docs`，只动产物区。

## 现状

- 通道 A：可用，本轮全部提交走的是它（`e34f46fe..a367dcab`）。
- 通道 B：脚本流程**已用本地 mock 验过**（`python3 tools/selftest_gh_api.py` 与 `--race`）：
  正常路径依次走通 blob（base64）→ tree（`base_tree` + 改动项）→ commit（parent 指 base）→ 更新 ref；
  抢写路径在「写前重取 ref 发现变了」时中止，不建 commit、不动 ref。真仓库还没跑过，
  差一个 `repo` 写权限的 PAT（`ghp_` 或 `github_pat_` 开头）。拿到后 `export GITHUB_TOKEN=...`
  再 `--dry-run` 一遍即可。
- `gh` 已装但未登录；`~/.netrc`、`~/.git-credentials`、`~/.config/gh/hosts.yml` 均不存在。
- 环境里的 `GITHUB_TOKEN` 是坏的（401 `Bad credentials`），脚本遇到 401 会直接说明而不是重试。
