# AGENTS.md — lingdu 站

本文件是任何编码 agent（Codex / OpenCode / Cursor / Gemini CLI / Claude）在本仓库动手前必须读的项目规矩。
**跨仓通用的协作、入站、交付、命名规矩，单一事实源在 daometa 仓 `rules/INDEX.md`；本仓不复制正文，只放一份生成副本 `RULES_MIRROR.md`（只读、DO NOT EDIT、头带每册 sha256，手改会被 `check.py` 第 11 项抓出来）。读顺序：先 `RULES_MIRROR.md` 找规矩，再回本文件看灵度站专属约定。** 其余方言文件（CLAUDE.md 等）只写差异，不复制本文件。

## 这是什么

`lingdu` 是纯静态站，GitHub Pages 直接吃 `docs/`。
没有框架、没有构建依赖、没有 Node——只用 `python3` 标准库。

- `data/`：数据源（`ref/links.json`、`ref/review.json`、`data/bank.js`）
- `site/`：手写源码（模板、样式、notes 等）
- `tools/build_ref.py`：唯一构建脚本，17 个源文件 → 17 个页面
- `docs/`：**构建产物**，Pages 的根，线上就是它

## 铁律

1. **不手改 `docs/`**。它是产物，改了下一次 build 就被覆盖，且会让 diff 失真。
2. 改完必跑 `python3 tools/build_ref.py`，然后看 `git status --short`：
   应只出现 `data/ref/links.json`、`data/ref/review.json` 与 `docs/` 下对应页。
   **多出别的文件 = 误改了产物或误动了 site，停下查。**
3. **JSON 正文里不许用 ASCII 双引号包中文**——会把字符串截断。
   需要引号时用 unicode 拼：`q='\u300c'; w='\u300d'`（即「」）。
4. **并行推送必撞**。固定工序，一步不许省：
   `git pull -q --rebase origin main` → 写数据 → `build` → `commit`
   → `git fetch -q origin main` → `git rebase origin/main` → **再跑一次 build**
   → `git status --short` → `git push`
   提交身份：`-c user.name=MedianiGray -c user.email=medianigray@users.noreply.github.com`
5. **审核台 id 续号前先读现有最大号**再 +1。多个会话同时写 `review.json` 时撞号会静默产生重复条目。
6. **GitHub Pages 有部署延迟**。push 后立刻 curl 常为 0 命中，等数十秒到数分钟再验，不要据此判定推送失败。
7. **不动别人的文件**。用户手写的、其他会话提交的，只读不改；要改先说清原因。

## 数据约定

- `links.json`：数组，字段 `d/t/a/u/s/c/w/k`。`c` 只取六值——
  `建站与前端`、`效率工具`、`AI 与大模型`、`剪辑素材 / 创意 / Linux`、`带货口播 / 舞台剧`、`思想与心性`。
  `s` 只有 `我发的` / `我找的`。
- `review.json`：**对象**，键 `updated` / `rule` / `tiers` / `items`。
  `items` 每条字段 `id/src/page/tier/text/basis/st`。
  `tier` 三档：**事实**（能指到来源）／**推论**（往前推一步）／**判断**（值不值得做，只能本人定）。
  `st` 为 `ok` 或 `pending`；`pending` 表示等本人拍板，agent 不得自行改成 `ok`。

## 内容纪律

- 引用须核原文；改写不得当引文。
- 可核事实、推论、价值判断三档分开标注，不混用；解释不冒充事实。
- 找不到出处就写"未找到出处"，不编造来源、不编造数字、不编造链接。
- 正式材料用规范表述，站位与党和国家一致。

## 不要做

- 不引入 CMS、包管理器、前端框架、TypeScript 构建链。
- 不把个人技术教程 / 作品 / 折腾产物塞进本仓库（班级门户与个人侧分开）。
- 不主动给门户加"空壳模块"——没有真实条目的模块不建。
