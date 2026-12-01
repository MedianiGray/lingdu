# 云同步服务

给 `tiku-hub` 这个纯静态站补一条**跨设备的路**。站点本身仍然托管在 GitHub Pages，不依赖这个服务；服务不在线时，本机记录照常存在 `localStorage`，只是不能跨设备。

一个文件、零第三方依赖（Python 标准库 `sqlite3` + `http.server`），数据就一个 SQLite 表。

## 解决了什么

| 之前 | 现在 |
|---|---|
| 做题进度、错题、自建卷、卷内记忆点只在这台机器的浏览器里 | 一键上传到自己的服务器，换设备/换浏览器「从云恢复」 |
| 清缓存等于清零 | 云端有版本号，旧设备晚到的上传会被 409 挡住，不会静默覆盖新记录 |
| 只能本地学 | 一套可搬到华为云 ECS 的最小云上部署实践 |

## 接口

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/health` | 存活检查，返回服务名、键数、最近更新时间；不需要口令 |
| GET | `/api/state/<key>` | 取一个键的 `payload` 与 `ver` |
| PUT | `/api/state/<key>` | 写入，body `{"payload": {...}, "base_ver": n}`；`base_ver` 为 `null` 表示强制覆盖 |
| DELETE | `/api/state/<key>` | 删除该键 |

鉴权头 `X-Sync-Token`，与环境变量 `SYNC_TOKEN` 比对；未设 `SYNC_TOKEN` 时服务直接以 503 拒绝启动请求（不会变成无口令的裸库）。
`PUT` 返回 409 时带当前 `ver`，前端据此显示「强制覆盖云端」。

## 本机跑（验证用）

```bash
cd cloud
SYNC_TOKEN=dev-token DB_PATH=/tmp/sync.db PORT=8787 python3 server.py
```

打开站点 → 知识卷页脚「云同步」→ 地址填 `http://127.0.0.1:8787`、口令 `dev-token` → 测试连接 / 上传 / 从云恢复。

curl 快速自检：

```bash
curl -s localhost:8787/api/health
curl -s -H 'X-Sync-Token: dev-token' localhost:8787/api/state/tiku-hub-main
curl -s -X PUT -H 'X-Sync-Token: dev-token' -H 'Content-Type: application/json' \
  -d '{"base_ver":0,"payload":{"hello":"world"}}' localhost:8787/api/state/tiku-hub-main
```

## Docker 跑

```bash
cd cloud
echo "SYNC_TOKEN=$(head -c 24 /dev/urandom | base64 | tr -d '/+=')" > .env
docker compose up -d --build
docker compose logs -f        # 看到 ready 即可
```

数据落在 `cloud/data/sync.db`，容器重建不丢。

## 搬到华为云 ECS

1. 买一台最低配 ECS（1 核 2G 够），系统选 Ubuntu 22.04 / EulerOS。
2. 安全组：**只放 22 和 443**；8787 不对外开放，留给本机 Nginx 反代。
3. 装 Docker，按上面 `docker compose` 起服务，`ports` 改成 `127.0.0.1:8787:8787`。
4. `apt install nginx`，把 `nginx.conf` 里的域名与证书路径换成自己的，放 `/etc/nginx/conf.d/tiku-sync.conf`，`nginx -t && systemctl reload nginx`。
5. 证书用 certbot 签（`certbot --nginx -d sync.example.com`）。**HTTP 明文不要用**——口令和数据都在 body 里。
6. 站点里填 `https://sync.example.com`，口令为 `.env` 里的 `SYNC_TOKEN`。

### 备份到 OBS

```bash
# 每天 03:00 把库文件推到对象存储（rclone 已配好 OBS 远端）
crontab -e
0 3 * * * sqlite3 /root/tiku-hub/cloud/data/sync.db ".backup '/tmp/sync.db'" \
  && rclone copy /tmp/sync.db obs:tiku-sync-backup/$(date +\%F)/ && rm -f /tmp/sync.db
```

## 边界与注意

- **单口令、非多用户**：换成 `SYNC_TOKEN` 一个值，等于所有设备共用一把钥匙。够个人自用；要区分人就得加账号表，目前没做。
- **口令明文存在浏览器 localStorage**（面板上已注明）。共用电脑建议用完清掉，或每次手输。
- **CORS 全开**：任何网页都能读到 health，写入仍需口令。若只服务自己站点，改 `server.py` 的 `Access-Control-Allow-Origin` 为站点域名。
- **不是实时同步**：上传/恢复都是手动按钮，没有冲突自动合并。两次都改过且都没传，后传的会被 409 请你确认。
- **容量**：默认单次 body 上限 16MB，题目+卷记录实测不到 1MB，够用很久。

## 不联外网先跑通：本地 mock

没有 GitHub token 也能把站点的 Gist 后端跑一遍逻辑：

```bash
python3 cloud/mock_gist.py            # 监听 127.0.0.1:8899，任意 Bearer token 都认
```

站点里打开「云同步」→ 存哪选 GitHub Gist → token 随便填 → 先执行一次
`localStorage.setItem('tikuHub.sync.v1', JSON.stringify({token:'mock', kind:'gist', gistBase:'http://127.0.0.1:8899'}))` 再刷新，
点测试连接 / 上传 / 从云恢复。走通的链路与真实 GitHub 一致（GET /user、POST /gists、PATCH /gists/{id}、GET /gists/{id}）。

`gistBase` 也可指 GitHub 企业版实例；默认不填就是 `https://api.github.com`。
