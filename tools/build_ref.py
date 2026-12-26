# -*- coding: utf-8 -*-
"""构建「参考库」子站 /ref/（2026-12-26）。

作用：把 site/ref/ 下的源页面复制成 docs/ref/，并把页面里的 {{COUNT}} / {{BANKS}} / {{WL3}}
换成构建产物里的真实题量（读 docs/data/bank.js），避免页面上的数字跟站内对不上。

目录约定：
  site/ref/index.html            参考库首页（10 种特效清单 + 四条可玩 demo 入口）
  site/ref/motion/index.html     10 条特效逐条评估
  site/ref/demo/*.html           零依赖 demo：boom / accordion / parallax / compare

跑法：python3 -X utf8 tools/build_ref.py（build_site.py 末尾会自动调）
产物：docs/ref/**
"""
import json
import os
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "site", "ref")
DOCS = os.path.join(ROOT, "docs")
OUT = os.path.join(DOCS, "ref")


def _motion_count():
    """动效全景的条数：数 motion 页里带编号的行，不写死，免得改表忘了改数。"""
    p = os.path.join(SRC, "motion", "index.html")
    try:
        s = open(p, encoding="utf-8").read()
        return str(s.count('class="n"'))
    except Exception:
        return "—"


def _stats():
    """站内真实题量：总数、库数、三级小计。"""
    p = os.path.join(DOCS, "data", "bank.js")
    try:
        d = json.loads(open(p, encoding="utf-8").read().split("=", 1)[1].rstrip().rstrip(";"))
    except Exception:
        return {"COUNT": "—", "BANKS": "—", "WL3": "—", "MOTION_ALL": _motion_count()}
    banks = d.get("banks", {})
    # 三级网络技术 = 原有 wl3-* 库 + 另一会话推来的 ncre3net* 真题派生库
    wl3 = sum(int(v.get("n", 0)) for k, v in banks.items()
              if k.startswith("wl3") or k.startswith("ncre3net"))
    return {"COUNT": str(d.get("count", "—")), "BANKS": str(len(banks)), "WL3": str(wl3),
            "MOTION_ALL": _motion_count()}


def main():
    if not os.path.isdir(SRC):
        print("build_ref 跳过：没有 site/ref/")
        return
    st = _stats()
    n = 0
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    for dirpath, _dirs, files in os.walk(SRC):
        rel = os.path.relpath(dirpath, SRC)
        dst_dir = OUT if rel == "." else os.path.join(OUT, rel)
        os.makedirs(dst_dir, exist_ok=True)
        for fn in files:
            sp = os.path.join(dirpath, fn)
            dp = os.path.join(dst_dir, fn)
            if fn.endswith(".html"):
                s = open(sp, encoding="utf-8").read()
                for k, v in st.items():
                    s = s.replace("{{%s}}" % k, v)
                open(dp, "w", encoding="utf-8", newline="\n").write(s)
            else:
                shutil.copy2(sp, dp)
            n += 1
    pages = sum(1 for dp, _d, fs in os.walk(OUT) for f in fs if f.endswith(".html"))
    print("ref: %d 个文件 / %d 页（站内 %s 题 · %s 库 · 三级 %s 题）"
          % (n, pages, st["COUNT"], st["BANKS"], st["WL3"]))


if __name__ == "__main__":
    main()
