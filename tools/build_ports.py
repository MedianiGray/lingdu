# -*- coding: utf-8 -*-
"""构建「接口台」子站 /ports/（2026-12-26）。

作用：把站上对外的三类东西摆在一条可点的地址上，并把此前没在界面露面的东西标出来：
  ① 页面入口  — 每个能点开的门；状态按「首页是否有一条链」判定（orphan = 首页点不到）
  ② 数据契约  — 别的对话/脚本往里投东西要照的格式与地址规则，附它落到的数据目录
  ③ 资料存档  — 支撑上面这些的原始文件，按目录归属挂回入口；hidden = 站内源码没引用

口径（同一套，可复跑）：
  · 入口可达：docs/index.html 里有没有指向它的 href
  · 资料被引用：site/*.js、site/*.html、site/**/*.html、docs/index.html 与各入口页正文里，
    是否出现该文件名，或它所在父目录名
  · 只统计已发布的 docs/data（线上真能点到的），另报 data/ 里没发布的数量

跑法：python -X utf8 tools/build_ports.py
产物：docs/ports/index.html（页面本体在 site/ports/index.html，数据以 JSON 注入）
"""
import io
import json
import os
import re
import subprocess
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "site", "ports", "index.html")
DOCS = os.path.join(ROOT, "docs")
OUT = os.path.join(DOCS, "ports", "index.html")
DATA_PUB = os.path.join(DOCS, "data")
DATA_SRC = os.path.join(ROOT, "data")

# ---------------------------------------------------------------- 入口清单
# (名称, docs 内路径, 从 /ports/ 出发的 href, 挂载的 data 子目录, 手工说明)
PAGES = [
    ("平台概览", "m/plat/index.html", "../m/plat/", [], "站点定位、能力与六个题库的分布"),
    ("题库", "b/index.html", "../b/", ["banks", "sets"], "逐库入口，每库一页；按题型抽卷、分段刷题"),
    ("题库 · 一题一址", "q/", "../q/", [], "每题一条稳定地址，能直接收藏分享"),
    ("网安", "s/index.html", "../s/", ["security"], "网安大纲，一模块一址"),
    ("知识卷", "p/index.html", "../p/", ["passage"], "分型收纳、逐条记忆，一节一址"),
    ("篇式练习", "m/passage/index.html", "../m/passage/", ["passage"], "整篇材料按段练"),
    ("复习卷 · 史纲与毛选", "m/volumes/index.html", "../m/volumes/", ["passage"], "条目卷逐条、长文卷逐段，都可被检索"),
    ("网安大纲（详情）", "m/security/index.html", "../m/security/", ["security"], "116KB 大纲按需拉，不拖首页"),
    ("虚练台", "l/index.html", "../l/", [], "32 关，一关一址，进度只存本机"),
    ("整卷模拟考", "exam/index.html", "../exam/", ["sets"], "一卷一址，按真实卷面计时"),
    ("记录", "m/notes/index.html", "../m/notes/", ["notes"], "做题记录与小测，数据在本机 localStorage"),
    ("期末冲刺", "m/final/index.html", "../m/final/", ["final.json", "final-quiz.json"],
     "Linux / Python / 华为路由与交换三科冲刺"),
    ("教学大纲", "m/syllabus/index.html", "../m/syllabus/", ["syllabus-ict.json", "syllabus-aisec.json", "syllabus-hcip.json"],
     "课程大纲与考点映射"),
    ("资料库", "m/resources/index.html", "../m/resources/", ["resources"], "类型筛选取用，桌面两列手机单列"),
    ("云盘资料", "m/cloud/index.html", "../m/cloud/", ["cloud", "cloud-space.json", "cloud-space-src.json"], "云盘抓下来的资料与出处"),
    ("云库（班级）", "m/wps/index.html", "../m/wps/", ["wps", "wps2"], "班级云库共享学习空间索引 + WPS 二级 16 套"),
    ("机构资料", "m/vendors/index.html", "../m/vendors/", ["vendors"], "3 家机构、一页一址的原文存档"),
    ("背题法", "m/method/index.html", "../m/method/", [], "怎么背、背什么、错题怎么回锅"),
    ("导入", "m/import/index.html", "../m/import/", [], "站内导入与同步的入口"),
    ("声明", "m/legal/index.html", "../m/legal/", [], "资料来源与使用范围"),
    ("全部页面", "m/index.html", "../m/", [], "模块、子模式、每一卷的目录"),
    ("云盘 · 一包一址", "x/", "../x/", [], "每个资料包一条地址"),
    ("机构 · 一页一址", "v/", "../v/", [], "每家机构每条资料一条地址"),
    ("网络 · 路由与交换", "net.html", "../net.html", ["net-topo.json"], "拓扑、命令、排错一页装"),
    ("Linux", "linux.html", "../linux.html", [], "命令速查 / 6 章 26 考点 / 8 关"),
    ("Python", "python.html", "../python.html", [], "语法速查 / 9 章 36 考点 / 26 题"),
    ("3+1 专题", "ai31.html", "../ai31.html", [], "四科合页的专题整理"),
    ("台账", "ledger.html", "../ledger.html", [], "构建与题库的账，可核对"),
    ("依赖清单", "deps.html", "../deps.html", ["deps.json"], "站内用到的外部依赖与版本"),
    ("参考库 · 动效", "ref/index.html", "../ref/", [], "10 种网站特效逐条评估 + 4 个零依赖 demo"),
    ("云赛道 · 区赛冲刺表", "sprint.html", "../sprint.html", [], "12-05 广西区赛四天冲刺表（历史留档）"),
    ("投稿接口 · 三步走", "inbox/index.html", "../inbox/", ["_inbox"], "给别的对话看的投递契约：出 JSON → 跑两条命令 → 并入站内"),
]

# ---------------------------------------------------------------- 契约清单
# (名称, 从 /ports/ 出发的 href, 说明, 挂载目录, 额外文件名, 标签)
APIS = [
    ("题库投递契约", "../inbox/",
     "一份 JSON 丢进 inbox/，跑 ingest_inbox.py 再 build_site.py：库键即网址 /b/&lt;key&gt;/，每题自动生成 /q/&lt;id&gt;/。只给「题干/选项/答案」三件套也能进。",
     [], [], ["JSON", "库键=网址"]),
    ("整卷模拟考组卷", "../exam/",
     "同一份 JSON 用 meta.exam 声明卷面结构（code/duration/total/sections），每题用 paper · sec · score · group 归位，构建时自动多出一份整卷模拟考，题干上方显示「卷名 · 题型节 · 分值」。",
     ["sets"], [], ["exam", "一卷一址"]),
    ("题库数据面", "../b/",
     "九个库的 JSON 合成一份 docs/data/bank.js，首页与题库页只读它；解析按「库:题号」挂到题上（data/explain.json），题卡上出现「精讲」小标。",
     ["banks"], ["explain.json", "net-bank.json", "questions.json"], ["bank.js", "解析覆盖"]),
    ("云库 WPS 二级 16 套", "../m/wps/",
     "16 套真题，每套拆「参考答案 / 原始素材 / 作答文件」三个 kdocs 夹，共 62 个文件；答案的文字与表格已抽成站内正文，演示与素材里的图片音频仍是二进制原件，留在云库不搬。",
     ["wps2", "wps"], [], ["kdocs", "16 套"]),
    ("云库资料索引", "../m/wps/",
     "班级云库共享学习空间抓取结果整理成 library.json；班务、通知、名单、花名册、作业提交、私人权限夹一律不进索引。",
     ["wps"], [], ["资料索引", "口径过滤"]),
    ("网安大纲按需加载", "../m/security/",
     "大纲源文件 189KB（dagang.data.js）不随首页下发，进「网安大纲」时才拉 116KB 的正文。",
     ["security"], [], ["懒加载"]),
    ("答案校对链", "../ledger.html",
     "每条答案的来源与复核结果分开记：answer-source.json 记出处，answer-verify.json 记复核，answer-corrections.json 记改过的地方；台账页可对账。",
     [], ["answer-source.json", "answer-verify.json", "answer-corrections.json", "answer-verify.json"], ["可核对"]),
    ("本机进度（不出站）", "../m/notes/",
     "虚练、解析、背题三处进度只写本机 localStorage：tikuHub.lab.v1 / ld.vrp.v2 / ld.py.v1，不上传、不云同步。",
     [], [], ["localStorage", "无追踪"]),
    ("逐个地址预渲染", "../m/",
     "题库每题、大纲每模块、云盘每包、机构每页、虚练每关都预渲染成静态页，构建时自动补齐，地址稳定可分享。",
     [], [], ["静态预渲染", "可分享"]),
    ("参考库动效接入", "../ref/",
     "site/ref/motion-kit.js 零依赖：一效果一函数，reduced-motion 全降级；接入点写在各页的真实位置上，不只放在 demo 里。",
     [], [], ["零依赖", "可摘除"]),
    ("知识卷分型收纳", "../p/",
     "一份材料按题型（选择 / 填空 / 判断 / 简答 / 案例）拆成条目，一条一址；data/passage/ 下按型分文件，构建时生成段落页。",
     ["passage"], [], ["分型", "一节一址"]),
    ("期末冲刺三科", "../m/final/",
     "Linux · Python · 华为路由与交换三科的冲刺页读 final.json 与 final-quiz.json；题目与讲义分两份，页面只读不写。",
     ["final.json", "final-quiz.json"], [], ["三科合页"]),
    ("教学大纲考点映射", "../m/syllabus/",
     "三份大纲（ICT / AI 安全 / HCIP）各一个 JSON，章节 → 考点 → 站内条目三级对应；改大纲只换 JSON，不重排页面。",
     ["syllabus-ict.json", "syllabus-aisec.json", "syllabus-hcip.json"], [], ["章节→考点"]),
    ("云盘资料包", "../m/cloud/",
     "每个资料包一条元信息（来源、体积、抓取时刻），正文抽成站内页；一包一址，原始二进制不搬进站。",
     ["cloud", "cloud-space.json", "cloud-space-src.json"], [], ["一包一址"]),
    ("机构原文存档", "../m/vendors/",
     "3 家机构、每条资料一页；原文二进制留在 data/vendors/raw/，正文抽成文本进站，出处与抓取时刻一起记。",
     ["vendors"], [], ["原文存档", "出处可核"]),
]

# 这些放在 /ports/ 里展示、需要说明「为什么不落文件」
NO_FILE = {
    "题库 · 一题一址": "题面已随 bank.js 预渲染进 docs/q/，不额外存文件。",
    "云盘 · 一包一址": "每包的元信息在 docs/data 里，地址由构建时生成。",
    "机构 · 一页一址": "原文在 data/vendors/raw/，见「资料存档」里的 vendors 一行。",
    "本机进度（不出站）": "只写你自己这台机器的浏览器存储，站上没有文件。",
    "逐个地址预渲染": "产物是 docs/ 下成批的静态页，不在这里重复列。",
}

TITLE_RE = re.compile(r"<title>(.*?)</title>", re.S | re.I)
DESC_RE = re.compile(r'<meta\s+name="description"\s+content="(.*?)"', re.S | re.I)


def read(p, enc="utf-8"):
    try:
        return io.open(p, encoding=enc, errors="replace").read()
    except Exception:
        return ""


def page_meta(docpath):
    """读一个入口页的标题与一行说明（都来自页面自身，不猜）。"""
    p = os.path.join(DOCS, docpath.replace("/", os.sep))
    if os.path.isdir(p):
        p = os.path.join(p, "index.html")
    s = read(p)
    if not s:
        return "", ""
    t = TITLE_RE.search(s)
    title = (t.group(1) if t else "").strip()
    title = re.sub(r"\s*·\s*灵度工坊\s*$", "", title).strip()
    d = DESC_RE.search(s)
    desc = re.sub(r"\s+", " ", (d.group(1) if d else "")).strip()
    if len(desc) > 64:
        desc = desc[:62].rstrip("，。、 ") + "…"
    return title, desc


def html_pages(rel):
    """一个目录下有多少个 html（一址一页类入口要用）。"""
    p = os.path.join(DOCS, rel.replace("/", os.sep))
    if not os.path.isdir(p):
        return 0
    return sum(1 for _dp, _dn, fs in os.walk(p) for f in fs if f.endswith(".html"))


def fsize(p):
    """文件的「内容字节数」：把 CRLF 归一成 LF 再算。

    为什么不用 getsize：同一份源码在 Windows 上检出/写盘是 CRLF，在 Linux 上是 LF，
    一起算进体积就会差出「行数」那么多字节，页面上的 MB 数跟着平台漂，
    构建也就不收敛（只是差得小，容易被当成没事）。归一之后两边数字一致。
    """
    b = open(p, "rb").read()
    return len(b) - b.count(b"\r\n")


def dir_stat(docpath):
    """一道门背后实际发布了什么：多少页、多大、按一级子目录拆开。

    量的是 docs/ 里真能点到的 html，不猜、不按仓库源算。
    单页入口（net.html 这种）就是它自己那一页。
    """
    p = os.path.join(DOCS, docpath.replace("/", os.sep))
    base = os.path.dirname(p) if docpath.endswith("index.html") else p
    if not os.path.isdir(base):
        if os.path.isfile(p):
            return {"pages": 1, "kb": round(fsize(p) / 1024.0, 1), "top": []}
        return {"pages": 0, "kb": 0, "top": []}
    pages = 0
    size = 0
    sub = {}
    for dp, _dn, fs in os.walk(base):
        for f in fs:
            if not f.endswith(".html"):
                continue
            ap = os.path.join(dp, f)
            pages += 1
            size += fsize(ap)
            rel = os.path.relpath(ap, base).replace(os.sep, "/")
            key = rel.split("/")[0] if "/" in rel else "(本级)"
            sub[key] = sub.get(key, 0) + 1
    top = sorted(sub.items(), key=lambda kv: (-kv[1], kv[0]))
    return {"pages": pages, "kb": round(size / 1024.0, 1),
            "top": [{"n": k, "p": v} for k, v in top[:5]]}


def wps_labels():
    """云库节点 id → 真实资料名 + 云库原文地址（读仓库里的 library.json，只作标注用）。"""
    p = os.path.join(DATA_SRC, "wps", "library.json")
    out = {}
    try:
        d = json.loads(read(p))
    except Exception:
        return out
    for it in d.get("items") or []:
        i = str(it.get("id") or "")
        if not i:
            continue
        nm = (it.get("n") or "").strip()
        par = (it.get("p") or "").split("/")[-1].strip()
        if par in ("共享学习空间", "专业学习资料", "其他资料", "WPScopy", ""):
            par = ""
        out[i] = {"label": (par + " / " + nm) if par and nm else nm, "k": it.get("u") or ""}
    return out


def build_file_index():
    """已发布的 docs/data 文件：名称、大小、目录、是否被源码引用。"""
    surface = []
    for sub in ("site",):
        base = os.path.join(ROOT, sub)
        for dp, _dn, fs in os.walk(base):
            for f in fs:
                if f.endswith((".js", ".html", ".css")):
                    surface.append(read(os.path.join(dp, f)))
    # 首页与各入口页正文也算引用面
    for dp, _dn, fs in os.walk(DOCS):
        for f in fs:
            if not f.endswith(".html"):
                continue
            rel = os.path.relpath(os.path.join(dp, f), DOCS).replace(os.sep, "/")
            # 只取首页 + 一级目录的 index.html，别把七千个题页全塞进来
            if rel.count("/") == 0 or (rel.count("/") == 1 and rel.endswith("/index.html")):
                surface.append(read(os.path.join(dp, f)))
    surface = "\n".join(surface)

    files = []
    labels = wps_labels()
    for dp, _dn, fs in os.walk(DATA_PUB):
        for f in fs:
            ap = os.path.join(dp, f)
            rel = os.path.relpath(ap, DATA_PUB).replace(os.sep, "/")
            parts = rel.split("/")
            used = (f in surface)
            if not used and len(parts) > 1:
                # 目录级通配加载也算引用：wps/text/ 这种整目录取的
                used = ("/".join(parts[:-1]) in surface)
            rec = {
                "n": "data/" + rel,
                "s": os.path.getsize(ap),
                "dir": parts[0] if len(parts) > 1 else ".",
                "used": bool(used),
                "u": "../data/" + rel,
            }
            stem = f[:-5] if f.endswith(".json") else ""
            if parts[0] == "wps" and stem in labels:
                rec["label"] = labels[stem]["label"]
                if labels[stem]["k"]:
                    rec["k"] = labels[stem]["k"]
            files.append(rec)
    return files


def boot_time():
    """页面上的「构建于」时刻。

    必须可复现：同一份源码重建出来的字节要一样，否则逐字节比对永远报差异，
    「产物出自源码」这句话就没法当证据。取法按优先级：
      1. 环境变量 LINGDU_BOOT（手动钉住，验构建时用）
      2. 当前 commit 的提交时刻（正常情况就是这个，跟 HEAD 里的产物自然对齐）
      3. 本地时钟（还没提交过、或不在 git 仓库里时的兜底）
    """
    env = os.environ.get("LINGDU_BOOT", "").strip()
    if env:
        return env
    try:
        r = subprocess.run(["git", "log", "-1", "--format=%cd", "--date=format:%Y-%m-%d %H:%M"],
                           cwd=ROOT, capture_output=True, text=True, timeout=5)
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout.strip()
    except Exception:
        pass
    return time.strftime("%Y-%m-%d %H:%M", time.localtime())


def main():
    files = build_file_index()
    by_dir = {}
    for f in files:
        by_dir.setdefault(f["dir"], []).append(f)
    by_name = {}
    for f in files:
        by_name.setdefault(f["n"].split("/")[-1], f)

    index_html = read(os.path.join(DOCS, "index.html"))

    def linked(docpath, href):
        cands = []
        if href.startswith("../"):
            cands.append("." + href[2:])          # ../b/ -> ./b/
            cands.append(href[3:])                # b/
        else:
            cands.append(href)
        return any(c in index_html for c in cands if c)

    items = []
    used_files = set()
    WAS_ORPHAN = {"sprint.html", "inbox/index.html"}

    for name, docpath, href, dirs, note in PAGES:
        title, desc = page_meta(docpath)
        attached = []
        for d in dirs:
            if d.endswith(".json"):
                f = by_name.get(d)
                if f:
                    attached.append(f)
                continue
            attached.extend(by_dir.get(d, []))
        # 目录挂载去重、按大小降序，最多挂 400 份，剩下的在抽屉里翻页
        seen = set()
        uniq = []
        for f in sorted(attached, key=lambda x: -x["s"]):
            if f["n"] in seen:
                continue
            seen.add(f["n"])
            uniq.append(f)
        for f in uniq:
            used_files.add(f["n"])
        pth = "/" + (docpath[: -len("index.html")] if docpath.endswith("index.html") else docpath)
        it = {
            "kind": "page",
            "name": name,
            "path": pth,
            "href": href,
            "note": note or desc,
            "state": "live" if linked(docpath, href) else "orphan",
            "files": uniq,
            "reads": list(dirs),          # 这道门读哪几个数据面，卡片上直接露出来
            "tags": ["首页可达" if linked(docpath, href) else "首页无链"],
        }
        if docpath in WAS_ORPHAN:
            it["tags"] = ["本轮补链", "原首页无链，只有仓库里知道它"]
            it["state"] = "orphan" if not linked(docpath, href) else "live"
        n = html_pages(docpath)
        if n:
            it["count"] = "%d 页" % n
            it["tags"].append("%d 页" % n)
        # 门背后的实际内容：页数、体积、一级子目录 —— 卡片上直接露出来，不用点开
        c = dir_stat(docpath)
        it["content"] = c
        if c["pages"] and not n:
            it["count"] = "%d 页" % c["pages"]
        if not uniq:
            it["noFiles"] = NO_FILE.get(name, "内容在别的页面里，这一条不单独存文件。")
        items.append(it)

    for name, href, note, dirs, extra, tags in APIS:
        attached = []
        for d in dirs:
            attached.extend(by_dir.get(d, []))
        for e in list(dict.fromkeys(extra)):
            f = by_name.get(e)
            if f:
                attached.append(f)
        seen = set()
        uniq = []
        for f in sorted(attached, key=lambda x: -x["s"]):
            if f["n"] in seen:
                continue
            seen.add(f["n"])
            uniq.append(f)
        for f in uniq:
            used_files.add(f["n"])
        items.append({
            "kind": "api",
            "name": name,
            "path": href.replace("../", "/"),
            "href": href,
            "note": "",
            "body": note,
            "state": "live",
            "files": uniq,
            "tags": tags,
            "noFiles": NO_FILE.get(name, "这条契约不落文件：它规定的是地址与格式。"),
        })

    # ---- 资料存档：按目录一条 + 未引用的大文件单独一条 ----
    for d in sorted(by_dir, key=lambda k: -sum(f["s"] for f in by_dir[k])):
        fs = sorted(by_dir[d], key=lambda x: -x["s"])
        hid = [f for f in fs if not f["used"]]
        items.append({
            "kind": "file",
            "name": "data/" + d if d != "." else "data/（根）",
            "path": "/data/" + ("" if d == "." else d + "/"),
            "href": "../data/" + ("" if d == "." else d + "/"),
            "note": "%d 份 · %.1f MB" % (len(fs), sum(f["s"] for f in fs) / 1048576.0)
                    + (" · 其中 %d 份源码里没点名" % len(hid) if hid else " · 全部在页面上被点名加载"),
            "state": "hidden" if hid and len(hid) == len(fs) else ("used" if not hid else "used"),
            "files": fs,
            "tags": (["未引用 %d 份" % len(hid)] if hid else ["全部已引用"]),
            "size": sum(f["s"] for f in fs),
            "noFiles": "空目录。",
        })
    big_hidden = [f for f in files if not f["used"] and f["s"] >= 60 * 1024]
    for f in sorted(big_hidden, key=lambda x: -x["s"])[:14]:
        items.append({
            "kind": "file",
            "name": f["n"].split("/")[-1],
            "path": "/" + f["n"] if f["n"].startswith("data/") else "/" + f["n"],
            "href": f["u"],
            "note": "%s · %.0f KB · 站内源码没引用到它" % (f["n"], f["s"] / 1024.0),
            "state": "hidden",
            "files": [f],
            "tags": ["没露过面"],
            "size": f["s"],
        })

    # 没被任何入口挂上的未引用文件，单独起一条，别让它们消失
    loose = [f for f in files if not f["used"] and f["n"] not in used_files]
    if loose:
        items.append({
            "kind": "file",
            "name": "其余没被引用的小文件",
            "path": "/data/",
            "href": "../data/",
            "note": "%d 份 · 合计 %.0f KB，散在各目录里" % (len(loose), sum(f["s"] for f in loose) / 1024.0),
            "state": "hidden",
            "files": sorted(loose, key=lambda x: -x["s"]),
            "tags": ["没露过面"],
            "size": sum(f["s"] for f in loose),
        })

    # 仓库里有、线上还没发的 data 文件：这是「资料连不上去」的另一半，单独列一条
    src_only = []
    for dp, _dn, fs in os.walk(DATA_SRC):
        for f in fs:
            ap = os.path.join(dp, f)
            rel = os.path.relpath(ap, DATA_SRC)
            if not os.path.exists(os.path.join(DATA_PUB, rel)):
                src_only.append({
                    "n": "data/" + rel.replace(os.sep, "/"),
                    "s": os.path.getsize(ap),
                    "dir": "未发布",
                    "used": False,
                })
    if src_only:
        items.append({
            "kind": "file",
            "name": "只在仓库里、还没发布",
            "path": "/data/",
            "href": "../data/",
            "note": "%d 份 · 合计 %.1f MB，只在仓库里：多为已内联进 bank.js / 页面 payload 的源文件，线上不给单独地址"
                    % (len(src_only), sum(f["s"] for f in src_only) / 1048576.0),
            "state": "hidden",
            "files": sorted(src_only, key=lambda x: -x["s"]),
            "tags": ["未发布"],
            "size": sum(f["s"] for f in src_only),
        })

    # ---- 统计 ----
    n_page = sum(1 for i in items if i["kind"] == "page")
    n_api = sum(1 for i in items if i["kind"] == "api")
    n_file_dir = sum(1 for i in items if i["kind"] == "file")
    n_orphan = sum(1 for i in items if i["kind"] == "page" and i["state"] == "orphan")
    n_hid_files = sum(1 for f in files if not f["used"])
    n_pub = len(files)
    n_src = sum(1 for _dp, _dn, fs in os.walk(DATA_SRC) for _f in fs)
    n_unpub = len(src_only)
    n_notyet = len(WAS_ORPHAN) + n_hid_files + n_unpub
    n_html = 0
    n_html_kb = 0
    for _dp, _dn, fs in os.walk(DOCS):
        for _f in fs:
            if not _f.endswith(".html"):
                continue
            _ap = os.path.join(_dp, _f)
            # 不把自己算进去：这页每改一次体积就变，统计里带上它会自己追自己，构建永远不收敛
            if os.path.abspath(_ap) == os.path.abspath(OUT):
                continue
            n_html += 1
            try:
                n_html_kb += fsize(_ap)
            except OSError:
                pass
    n_pub_kb = sum(f["s"] for f in files) / 1024.0

    payload = {
        "build": "",
        "stats": {"pages": n_page, "apis": n_api, "files": n_file_dir,
                  "hidden": n_unpub,
                  "pub": n_pub, "src": n_unpub, "html": n_html,
                  "htmlMB": round(n_html_kb / 1048576.0, 1),
                  "pubMB": round(n_pub_kb / 1024.0, 1)},
        "items": items,
    }
    payload["build"] = (
        "构建于 %s · 入口 %d（本轮补链 %d）· 契约 %d · 已发布资料 %d 份 · 只在仓库里 %d 份 %.1f MB · 源码没点名 %d"
        % (boot_time(), n_page, len(WAS_ORPHAN), n_api, n_pub, n_unpub,
           sum(f["s"] for f in src_only) / 1048576.0, n_hid_files))

    page = read(SRC)
    if not page:
        print("build_ports 跳过：没有 site/ports/index.html")
        return
    js = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    # 数据搬到 data.js，页面只负责渲染。
    # 原来整包 JSON（514 KB）内联在页里，单页 569 KB——一页摊开全站清单，与
    # README 的「一屏一模块、不堆长卷」正好相反。classic script 按出现顺序执行，
    # 所以 data.js 放 head，后面那句 window.__PORTS__ = ... 只做兜底，渲染逻辑一行没改。
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    datajs = os.path.join(os.path.dirname(OUT), "data.js")
    io.open(datajs, "w", encoding="utf-8", newline="\n").write(
        "window.__PORTS__=" + js + ";\n")
    out = page.replace("__PORTS_JSON__", "window.__PORTS__||{}")
    if "./data.js" not in out:
        out = out.replace("</head>", '<script src="./data.js"></script>\n</head>', 1)
    io.open(OUT, "w", encoding="utf-8", newline="\n").write(out)

    # ---- 导航补链：首页、模块页、专题页。接口台、投稿接口、区赛冲刺表都露出来 ----
    # 锚点跟着导航走：站内列以「声明」结尾，专题页列里有「台账」。
    A_STATION = '<a href="{p}m/legal/">声明</a>'
    A_TOPIC = '<a href="{p}ledger.html">台账</a>'
    patched = 0
    cands = [os.path.join(DOCS, "index.html")]
    mroot = os.path.join(DOCS, "m")
    if os.path.isdir(mroot):
        for d in sorted(os.listdir(mroot)):
            p = os.path.join(mroot, d, "index.html")
            if os.path.isfile(p):
                cands.append(p)
    for f in sorted(os.listdir(DOCS)):
        if f.endswith(".html") and f not in ("index.html", "404.html"):
            cands.append(os.path.join(DOCS, f))
    for p in cands:
        rel = os.path.relpath(p, DOCS).replace(os.sep, "/")
        depth = rel.count("/")
        pre = "./" if depth == 0 else "../" * depth
        s = read(p)
        if not s:
            continue
        # 幂等：已经补过就只做去重，不重复插
        already = ("接口台 · 入口与资料" in s) and ("云赛道冲刺表" in s)
        a1 = A_STATION.format(p=pre)
        a2 = A_TOPIC.format(p=pre)
        if not already and (a1 in s or a2 in s):
            if a1 in s:
                s = s.replace(a1,
                              '\n            <a href="%sports/">接口台 · 入口与资料</a>' % pre +
                              '\n            <a href="%sinbox/">投稿 · 题库接入</a>' % pre +
                              '\n            ' + a1, 1)
            if a2 in s:
                if a1 not in s and not already:
                    # 单页专题（net.html 这种）没有「声明」列，就把接口台挂在「台账」前
                    s = s.replace(a2,
                                  '<a href="%sports/">接口台 · 入口与资料</a>\n    ' % pre +
                                  '<a href="%sinbox/">投稿 · 题库接入</a>\n    ' % pre + a2, 1)
                s = s.replace(a2, a2 + '\n            <a href="%ssprint.html">云赛道冲刺表</a>' % pre, 1)
            patched += 1
        # 同一个文件里出现两条相同的「冲刺表」链就折叠成一条
        line = '<a href="%ssprint.html">云赛道冲刺表</a>' % pre
        if s.count(line) > 1:
            first = s.find(line)
            s = s[:first + len(line)] + s[first + len(line):].replace("\n            " + line, "").replace(line, "")
        io.open(p, "w", encoding="utf-8", newline="\n").write(s)

    # ---- 模板同改，免得下次构建又把它抹掉 ----
    tp = os.path.join(ROOT, "site", "index.template.html")
    t = read(tp)
    if t and "./ports/" not in t:
        a1 = A_STATION.format(p="./")
        a2 = A_TOPIC.format(p="./")
        if a1 in t:
            t = t.replace(a1,
                          '\n            <a href="./ports/">接口台 · 入口与资料</a>'
                          '\n            <a href="./inbox/">投稿 · 题库接入</a>'
                          '\n            ' + a1, 1)
        if a2 in t:
            t = t.replace(a2, a2 + '\n            <a href="./sprint.html">云赛道冲刺表</a>', 1)
        io.open(tp, "w", encoding="utf-8", newline="\n").write(t)
        print("模板导航: 已补（site/index.template.html）")

    print("ports: 入口 %d · 契约 %d · 资料行 %d · 未引用文件 %d / 已发布 %d（data/ 共 %d）"
          % (n_page, n_api, n_file_dir, n_hid_files, n_pub, n_src))
    print("ports: 首页点不到的入口 %d 个；产出 %s（%.1f KB）；导航补链 %d 页"
          % (n_orphan, os.path.relpath(OUT, ROOT), os.path.getsize(OUT) / 1024.0, patched))


if __name__ == "__main__":
    main()

# ---- 生成之后收尾：样式收敛 + 无障碍兜底（保证产物与源码同一条流水线）----
def _polish():
    try:
        import postbuild_polish as _pb
        _pb.polish(apply=True)
    except Exception as _e:
        print("postbuild_polish 跳过：", _e)


if __name__ == "__main__":
    _polish()
