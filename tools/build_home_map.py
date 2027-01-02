#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""一屏地图：把首页写成「00 / PLATFORM」，而不是一整座站的目录。

为什么要有这个脚本（README 自己的规矩，被反过来做了）：
  README 写死过：「首页最上面那张 00 / PLATFORM 就是这张地图：谁在主位、
  谁在建、各有多少东西，一眼看得到，点进去就是那个模块」「一屏一模块……
  首页只留英雄区 + 平台概览，不再把十个模块首尾相接堆成一长卷」「页面按例
  分组显示，首屏统计按例分行给，不合成一个『全库 N 题』」。
  实际首页却把十二个模块 + 做题/模考/知识卷全屏层全塞进一个 77 KB 的文件里，
  首屏统计还合成一个「7043 题」。这里把首页改回它原本该有的样子：
  英雄区 + 一张地图（题库按例分行 + 副驾一行一模块）+ 三个动作。

同时把刷题台从首页挪到 /app/：
  分段刷题、听题、模拟考、知识卷在站内读、虚练台这些是同一份 SPA，不删，
  挪到真地址 /app/（一行 <base href="/lingdu/"> 就把相对路径全接回去），
  首页只负责指路。旧书签里带 #模块 的，落地脚本会转到 /app/ 并接上原来的 hash。

数字只有一个来源：
  题库 —— docs/data/bank.js（按 case 分行，A–G；E 是「我的上传」，不是第几例）
  采集 —— data/live/feed.json
  其余 —— 现数 docs/<模块>/ 下的 .html 个数
  首页自己不许再出现写死的题量。

用法：
  python3 tools/build_home_map.py            # 写 docs/index.html
  python3 tools/build_home_map.py --check    # 只打印判据，不改文件
  python3 tools/build_home_map.py --app      # 只把 SPA 拆到 docs/app/
"""
import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")
HOME = os.path.join(DOCS, "index.html")
APP = os.path.join(DOCS, "app", "index.html")
BANKJS = os.path.join(DOCS, "data", "bank.js")
FEED = os.path.join(ROOT, "data", "live", "feed.json")

# 例的规范叫法：与 /b/、build_site.py、build_entity_pages.py 同一套字，不许自创。
#   A–D、F、G 是「第一例…第六例」；E 是「我的上传」，不算第几例——
#   所以首页写「六例 + 我的上传」，而不是把它数成第七例。
CASE_TXT = {
    "A": "第一例 · HCIA-AI",
    "B": "第二例 · 云赛道",
    "C": "第三例 · 基础软件",
    "D": "第四例 · 网络赛道",
    "E": "我的上传",
    "F": "第五例 · 入党积极分子",
    "G": "第六例 · 计算机二级",
    "H": "第七例 · 大学英语",
    "I": "第八例 · 中国近现代史纲要",
}
ORDER = ["A", "B", "C", "D", "E", "F", "G", "H", "I"]

# 副驾：一模块一行，每行只给一个入口（1 跳）
SIDE_BY_KEY = {}
GROUPS = []

SIDE = [
    ("/app/", "刷题台", "分段刷题、听题、模拟考、知识卷站内读、虚练台，同一份台子", None),
    ("/p/", "知识卷", "一节一址，读完一节就地自测", None),
    ("/s/", "网安大纲", "一模块一址，对着大纲查覆盖", None),
    ("/l/", "虚练台", "一关一址，浏览器里敲命令", None),
    ("/exam/", "整卷模拟考", "按原卷时长与分值整卷做", None),
    ("/ref/", "参考库", "素材与动效，含抖音链接归档与解析审核台", None),
    ("/live/", "实时采集台", "11 个源自动抓，一条一址；只收不判，判定在审核台", "live"),
    ("/m/", "记录", "做完什么、改了什么，都留在这里", None),
    ("/x/", "云盘资料", "一包一址", None),
    ("/v/", "机构资料", "一页一址", None),
]
SIDE_BY_KEY = {p.strip("/"): (p, t, dd, k) for p, t, dd, k in SIDE}
# 同类收成一行：先学习，再信息，再资料；不再一行一个模块地摊（占地方）
GROUPS = [
    ("学习台", "刷题、听题、知识卷、大纲、虚练、模考，一个台子", ["app", "p", "s", "l", "exam"]),
    ("信息台", "参考库、实时采集台、记录，收进来再判", ["ref", "live", "m"]),
    ("资料库", "云盘与机构资料，一包/一页一址", ["x", "v"]),
]


def _banks():
    s = open(BANKJS, encoding="utf-8").read().split("=", 1)[1].rstrip().rstrip(";")
    return json.loads(s)


def _pages(mod):
    d = os.path.join(DOCS, mod)
    if not os.path.isdir(d):
        return 0
    n = 0
    for root, _dirs, files in os.walk(d):
        n += sum(1 for f in files if f.endswith(".html"))
    return n


def _live_count():
    try:
        d = json.load(open(FEED, encoding="utf-8"))
        return len(d.get("items") or d)
    except Exception:
        return 0


def gather():
    """算出首页要用的全部数字。返回 dict，不再有第二个数字来源。"""
    bj = _banks()
    banks = bj.get("banks", {})
    ex = {c: {"n": 0, "k": 0, "names": []} for c in ORDER}
    chips = []
    for k, v in banks.items():
        c = (v.get("case") or "E").upper()[:1]
        if c not in ex:
            c = "E"
        n = int(v.get("n") or 0)
        ex[c]["n"] += n
        ex[c]["k"] += 1
        nm = v.get("name") or k
        ex[c]["names"].append(nm)
        chips.append((k, nm, n))
    total = int(bj.get("count") or sum(x["n"] for x in ex.values()))
    six = sum(ex[c]["n"] for c in ORDER if c != "E")
    # 键必须是「去斜杠的模块名」：渲染时按 path.strip("/") 取，别再犯键写全路径的错。
    mods = {m.strip("/"): _pages(m.strip("/")) for m, _t, _d, _k in SIDE}
    mods["b"] = _pages("b")
    mods["q"] = _pages("q")
    mods["data"] = _pages("data")
    return {
        "ex": ex, "chips": chips, "total": total, "six": six, "upload": ex["E"]["n"],
        "nbanks": len(banks), "mods": mods, "live": _live_count(),
    }


def split_off_app(spa_path=None):
    """把首页那份 SPA 复制成 /app/index.html，并把它里面的相对路径接回站点根。

    SPA 里是 src="assets/app.js"、href="./b/" 这种相对写法；挪深一层就会全部指向
    /app/xxx。加一行 <base href="/lingdu/"> 就都回到站点根，比逐个改写可靠——
    也就不用去追 app.js 自己拼出来的动态路径。
    """
    src = spa_path or HOME
    if not os.path.exists(src):
        return None
    s = open(src, encoding="utf-8").read()
    if 'name="ld-app"' in s:
        return src  # 已经是地图，不重复拆
    base = '<base href="/lingdu/">'
    if "<base " not in s:
        s = s.replace("<head>", "<head>\n" + base, 1)
    os.makedirs(os.path.dirname(APP), exist_ok=True)
    open(APP, "w", encoding="utf-8", newline="\n").write(s)
    return APP


CSS = """
/* 空间结构：一屏三段（标题条 / 三个动作 / 主驾+副驾两栏），间距只用 4/8/12/16/24 五档，
   行一律「名称左、数字右」两端对齐，芯片走网格不铺药丸流。宽度 1040 起，桌面两栏。 */
:root{--bg:#FCFCFA;--fg:#15191C;--dim:#6B7280;--line:#E5E7E8;--acc:#0E5A46;--card:#fff;--mint:#F1F8F4;
 --s1:4px;--s2:8px;--s3:12px;--s4:16px;--s5:24px}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.6 -apple-system,"PingFang SC","Microsoft YaHei",sans-serif}
a{color:inherit;text-decoration:none}
.wrap{max-width:1040px;margin:0 auto;padding:var(--s4) var(--s4) var(--s5)}
.top{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.brand{font-weight:700;letter-spacing:.5px;font-size:17px}
.brand i{color:var(--acc);font-style:normal}
.kicker{color:var(--dim);font-size:12px;letter-spacing:2px}
.url{margin-left:auto;font-family:ui-monospace,Consolas,monospace;font-size:12.5px;color:var(--acc);
  border:1px solid var(--line);border-radius:999px;padding:3px 10px;background:var(--card)}
.url:hover{border-color:var(--acc);background:var(--mint)}
.acts{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:var(--s2);margin:var(--s3) 0 var(--s4)}
.act{position:relative;display:flex;flex-direction:column;justify-content:space-between;min-height:66px;
  padding:var(--s2) var(--s3);border:1px solid var(--line);border-radius:10px;background:var(--card);
  transition:border-color .16s,background .16s}
.act .no{position:absolute;right:var(--s2);top:var(--s1);font:600 11px/1 ui-monospace,Consolas,monospace;color:#C6CFC9}
.act b{display:block;font-size:15px;color:var(--acc);padding-right:28px}
.act span{color:var(--dim);font-size:12px}
.act:hover{border-color:var(--acc);background:var(--mint)}
.map{display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,1fr);gap:var(--s3);align-items:start}
@media(max-width:820px){.map{grid-template-columns:minmax(0,1fr)}}
.card{border:1px solid var(--line);border-radius:12px;background:var(--card);padding:12px 14px}
.hd{display:flex;align-items:baseline;justify-content:space-between;gap:8px;margin-bottom:8px}
.hd b{font-size:14px}
.hd span{color:var(--dim);font-size:12px}
.row{display:grid;grid-template-columns:minmax(0,1fr) 64px 44px;align-items:center;gap:var(--s2);
  min-height:34px;padding:var(--s1) 0;border-top:1px solid var(--line)}
.row:first-of-type{border-top:0}
.row:hover{background:var(--mint);border-radius:6px}
.row .n{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:14px}
.row .v{color:var(--acc);font-variant-numeric:tabular-nums;font-size:13px;text-align:right}
.row .s{color:var(--dim);font-size:12px;text-align:right;font-variant-numeric:tabular-nums}
.subs{display:flex;flex-wrap:wrap;gap:var(--s2);margin:0 0 var(--s2)}
.subs a{flex:none;font-size:12px;color:var(--acc);border:1px solid var(--line);border-radius:999px;
  padding:2px var(--s2);background:var(--card);transition:border-color .16s,background .16s;white-space:nowrap}
.subs a:hover{border-color:var(--acc);background:var(--mint)}
.subs a em{font-style:normal;color:var(--dim);margin-left:4px}
.chips{display:grid;grid-template-columns:repeat(auto-fill,minmax(158px,1fr));gap:var(--s1);margin-top:var(--s2)}
.chip{display:flex;align-items:baseline;justify-content:space-between;gap:var(--s2);
  border:1px solid var(--line);border-radius:8px;padding:3px var(--s2);font-size:12px;color:var(--dim);
  background:var(--card);min-width:0}
.chip span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.chip b{font-weight:600;color:var(--acc);font-variant-numeric:tabular-nums;flex:none}
.chip:hover{color:var(--acc);border-color:var(--acc);background:var(--mint)}
details.more{margin-top:var(--s2)}
details.more summary{cursor:pointer;font-size:12px;color:var(--dim);list-style:none;padding:2px 0}
details.more summary::-webkit-details-marker{display:none}
details.more summary::before{content:"＋ "}
details.more[open] summary::before{content:"－ "}
.sum{margin-top:8px;color:var(--dim);font-size:12px}
.foot{margin-top:18px;color:var(--dim);font-size:12px;display:flex;gap:14px;flex-wrap:wrap}

/* 手机：动作卡三列挤成一坨，改成三条紧凑横条（一行一个，说明靠右） */
@media(max-width:640px){
  .acts{display:flex;flex-direction:column;gap:6px}
  .act{flex:0 0 auto;flex-direction:row;align-items:center;gap:var(--s2);min-height:0;padding:var(--s2) var(--s3)}
  .act b{padding-right:0;font-size:14px;flex:none}
  .act span{flex:1;min-width:0;text-align:right;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
  .act .no{display:none}
}
"""


def render(d):
    ex, chips = d["ex"], d["chips"]
    rows = []
    for c in ORDER:
        v = ex[c]
        if not v["k"]:
            continue
        rows.append(
            '<div class="row"><a class="n" href="./b/">%s</a>'
            '<span class="v">%d 题</span><span class="s">%d 库</span></div>'
            % (CASE_TXT[c], v["n"], v["k"]))
    # 库名直连 /q/<库>/ ——那是「本库全部题号」页，点题号就进单题。
    # 这样首页到任意一题正好两跳（首页 → 库内题号 → 题），不必先绕题库目录。
    def _chip(k, nm, n):
        return ('<a class="chip" href="./q/%s/" title="%s"><span>%s</span><b>%d</b></a>'
                % (k, nm, nm if len(nm) <= 16 else nm[:15] + "…", n))
    head_chips = "".join(_chip(*c) for c in chips[:8])
    rest = chips[8:]
    chip_html = '<div class="chips">%s</div>' % head_chips
    if rest:
        # 25 个库全铺出来是两屏药丸流；默认只给前 8，其余折进一行，要用再点开
        chip_html += ('<details class="more"><summary>其余 %d 个库</summary><div class="chips">%s</div></details>'
                      % (len(rest), "".join(_chip(*c) for c in rest)))
    side = []
    for gname, gdesc, keys in GROUPS:
        pages = 0
        subs = []
        first = None
        for k in keys:
            path, title, desc, kind = SIDE_BY_KEY[k]
            num = d["live"] if kind == "live" else d["mods"].get(k, 0)
            unit = "条" if kind == "live" else "页"
            pages += num
            first = first or path
            subs.append('<a href=".%s">%s<em>%s %s</em></a>'
                        % (path, title, format(num, ","), unit))
            if k == "x":  # 课程单独给一颗芯片：入口别让人翻 87 包去找
                ep = len(os.listdir(os.path.join(DOCS, "x/07/videos/e"))) \
                    if os.path.isdir(os.path.join(DOCS, "x/07/videos/e")) else 0
                if ep:
                    subs.append('<a href="./x/07/videos/"><b>JetRover 课程</b><em>%d 集</em></a>' % ep)
        side.append(
            '<div class="row"><a class="n" href=".%s" title="%s">%s</a>'
            '<span class="v">%s 页</span></div>'
            % (first, gdesc, gname, format(pages, ","))
            + '<div class="subs">' + "".join(subs) + "</div>")
    return """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>灵度工坊 · 一屏看清这座站在哪</title>
<meta name="description" content="灵度工坊入口地图：题库为主驾，%(ncases)d 例 %(six)d 题加我的上传 %(upload)d 题共 %(total)d 题、%(nbanks)d 库，按例分行给；副驾是刷题台、知识卷、大纲、虚练台、模考、参考库、实时采集台、记录。一屏读完，点进去就是那个模块。">
<meta name="theme-color" content="#FCFCFA">
<link rel="icon" href="./icon.svg">
<style>%(css)s</style>
<script>
/* 旧书签里带 #模块 的，转到刷题台并接上原来的 hash：首页现在只负责指路 */
if(location.hash && location.hash.length>1){location.replace('./app/'+location.hash);}
</script>
</head>
<body>
<div class="wrap">
  <div class="top"><span class="brand">灵<i>度</i>工坊</span><span class="kicker">00 / PLATFORM</span><a class="url" href="https://medianigray.github.io/lingdu/" title="本站线上地址">本站地址 · medianigray.github.io/lingdu</a></div>

  <div class="acts">
    <a class="act" href="./b/"><i class="no">01</i><b>找一道题</b><span>按例按库进，题都各自有地址</span></a>
    <a class="act" href="./live/"><i class="no">02</i><b>看采集</b><span>%(live)s 条 · 未读／已选／存疑</span></a>
    <a class="act" href="./app/"><i class="no">03</i><b>继续上次</b><span>上次刷到哪，进度在本机</span></a>
  </div>

  <div class="map">
    <div class="card">
      <div class="hd"><b>主驾 · 题库</b><span>%(total)d 题 · %(nbanks)d 库</span></div>
      %(rows)s
      <div class="sum">%(ncases)d 例 %(six)d 题 ＋ 我的上传 %(upload)d 题 ＝ %(total)d 题</div>
      %(chips)s
    </div>
    <div class="card">
      <div class="hd"><b>副驾 · 其余模块</b><span>同类合并成一行，芯片直达</span></div>
      %(side)s
    </div>
  </div>

  <div class="foot">
    <a href="./m/">全部模块与记录 →</a>
    <a href="https://github.com/MedianiGray/lingdu">仓库</a>
    <a href="./legal/">声明</a>
  </div>
</div>
<script defer src="assets/motion.js"></script>
<script defer src="assets/corner.js"></script>
</body>
</html>
""" % {"css": CSS, "rows": "\n      ".join(rows), "chips": chip_html,
       "side": "\n      ".join(side), "six": d["six"], "upload": d["upload"],
        "ncases": len([c for c in ORDER if c != "E"]),
       "total": d["total"], "nbanks": d["nbanks"], "live": format(d["live"], ",")}


def build():
    d = gather()
    open(HOME, "w", encoding="utf-8", newline="\n").write(render(d))
    return d


if __name__ == "__main__":
    if "--app" in sys.argv:
        p = split_off_app()
        print("SPA 已拆到 %s（%s 字节）" % (p, os.path.getsize(p) if p else 0))
        sys.exit(0)
    if "--check" in sys.argv:
        d = gather()
        print("题库：%d 例 %d ＋ 我的上传 %d ＝ %d 题 / %d 库" % (len([c for c in ORDER if c != "E"]), d["six"], d["upload"], d["total"], d["nbanks"]))
        print("模块页数：", d["mods"])
        print("采集台：%d 条" % d["live"])
        print("首页现有：%s 字节" % (os.path.getsize(HOME) if os.path.exists(HOME) else "无"))
        sys.exit(0)
    d = build()
    print("首页地图已写：%d 字节（%d 例 %d + 我的上传 %d = %d 题 / %d 库）"
          % (os.path.getsize(HOME), len([c for c in ORDER if c != "E"]), d["six"], d["upload"], d["total"], d["nbanks"]))
