#!/usr/bin/env bash
# 采集台一键 tick：抓取 → 入库 → （可选）重建页面并推送
# 用法：
#   bash tools/live_tick.sh          # 只抓取入库，快，无副作用
#   bash tools/live_tick.sh publish  # 再把页面重建并推到 GitHub
#
# 为什么要有这个：GitHub 免费计划的 schedule 会被成片跳过（实测大量整小时 0 条），
# 而各源 RSS 窗口只有 10–36 条、只覆盖 8–12 小时，一跳过半天那段就永久收不到。
# 所以采集由一个可以准时唤醒的调度者来驱动，这个脚本就是它的唯一入口。
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO"

ENVF="$HOME/Doubao/实时采集审核台/review.env"
if [ ! -f "$ENVF" ]; then
  echo "[tick] 缺密钥文件：$ENVF" >&2
  exit 2
fi
set -a; . "$ENVF"; set +a
if [ -z "${SUPABASE_URL:-}" ] || [ -z "${SUPABASE_SERVICE_KEY:-}" ]; then
  echo "[tick] review.env 里 SUPABASE_URL / SUPABASE_SERVICE_KEY 不全" >&2
  exit 2
fi

echo "[tick] $(date '+%F %T') 抓取"
python3 -X utf8 tools/live_collect.py

echo "[tick] 入库"
python3 -X utf8 tools/live_to_db.py --status data/live/db.json

if [ "${1:-}" = "publish" ]; then
  echo "[tick] 重建列表页"
  python3 -X utf8 tools/build_live.py
  echo "[tick] 重建详情页与归档"
  FORCE_TAXO=1 python3 -X utf8 tools/build_live_pages.py | grep -E "写好|分类|索引|sitemap" || true

  rm -f .git/index.lock
  git add data/live/feed.json data/live/run.json 2>/dev/null || true
  git add -A docs/live docs/sitemap.xml site/live 2>/dev/null || true
  if git diff --cached --quiet; then
    echo "[tick] 内容没变，不提交"
  else
    N=$(python3 -c "import json;print(len(json.load(open('data/live/feed.json'))['items']))" 2>/dev/null || echo "?")
    git -c user.name="MedianiGray" -c user.email="3534226279@qq.com" \
        commit -q -m "采集台定时补采（$N 条）"
    git pull --rebase -X theirs -q || true
    git push -q origin HEAD && echo "[tick] 已推送"
  fi
fi

echo "[tick] 完成"
