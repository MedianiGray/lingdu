# tools/q —— 川序

**众流可并，川唯一序；号不自取，账必经闸。**

三个脚本，零依赖：

| 脚本 | 是什么 | 一句话 |
|---|---|---|
| `q_post.py` | **川**（投递口） | 任意会话写自己的投递文件，不碰账本 |
| `q_pub.py` | **序**（发号人） | 唯一写账者：flock 单写者 → 重读最大值 → 连续发号 → 落账 → 回执 |
| `q_status.py` | **看账** | 待发几条、最近回执、账本边界 |

## 它是 AGENTS.md 第 4 条那套手工工序的脚本化

`AGENTS.md` 铁律第 4 条写的是人的动作：

> `git pull --rebase` → 写数据 → build → commit → `git fetch` → `git rebase` → **再跑一次 build** → `git status` → `push`

川序没发明新规矩，只是把这段"人按顺序做"改成"机器按顺序做，且不许两只手同时做"。
唯一的差别是：**重建只需一次**（号在 fetch 之后才发，落账即终态，不必 build 两遍）。

## 为什么要有它

多会话同时往 `data/ref/links.json` / `review.json` 追加，会连撞三种：号被插队、产物互盖、工作副本被换。
根因是**账本是一个共享可写的单文件，而写它的手有很多只**。所以：投递分开写、发号只有一个人、构建只走闸。

## 用法

```bash
# 1) 会话侧：投递（可并发，互不影响）
python3 tools/q/q_post.py --session vm-m0cw --file payload.json

# 2) 看川里有什么
python3 tools/q/q_status.py

# 3) 发号人发车（--dry 先看号）
python3 tools/q/q_pub.py --dry
python3 tools/q/q_pub.py --build --push
```

`payload.json`：

```json
{"code":"Ne2Hj69hb5s",
 "link":{"d":"2027-01-01","aid":"...","t":"标题","a":"作者","u":"https://v.douyin.com/Ne2Hj69hb5s/","c":"AI 与大模型","k":"用途","w":"正文","n":0},
 "review":[{"src":"...","page":"...","tier":"事实","text":"...","basis":"...","st":"ok","triage":{"g":"A","name":"审核","by":"助手自判 2027-01-01"}}]}
```

`n` 与 `id` 不用自己填，发号人会覆盖。**号不自取。**

## 四条验收判据

1. 并发投递不丢条；2. 同一 code 不重复入（`skip`）；3. 两个 `q_pub` 同时启动只有一个能写（flock）；4. `inbox/done/` 每条一张回执，含 `n` 与 `r_ids`。
