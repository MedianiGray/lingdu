# -*- coding: utf-8 -*-
"""
/m/<模块>/ 的模块页：真内容，不是首页副本（2026-12-28）。

背景：这些页原先由 build_site._m_page 生成 —— 把首页 HTML 整页复制、只换 <title>、
再挂 window.__LD_ENTRY_MOD__ 让前端切视图。元信息页看着还行，但从源码看就是同一页，
标题写「云盘资料」打开的却是「一个平台：期末先保三科」，被判为多余矛盾冲突页。

现在每页都写自己该写的东西：模块定位 + 账本上的真实数字 + 本模块真实子入口
（链到已经有内容的子页）+ 交互怎么做。三条硬验收：
  · 单页 < 8KB
  · 与首页正文 12-gram 重合率 ≈ 0
  · 页面带 data-module="<mod>" 标记，一眼能认出是哪一页

交互本身不在这里重写：需要做题、敲命令、勾进度的，都链到已有子页去。
"""
import glob
import html
import io
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")

SHELL = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__ · 灵度工坊</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#FCFCFA;color:#15191C;
 font:15px/1.7 -apple-system,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif}
.wrap{max-width:720px;margin:0 auto;padding:30px 18px 70px}
.crumb{font-size:12px;color:#6B7280;margin:0 0 14px}
.crumb a{color:#0E5A46;text-decoration:none}
h1{font-size:1.45em;line-height:1.4;margin:0 0 .25em;letter-spacing:-.01em}
.lede{color:#4B5563;font-size:14px;margin:0 0 1.4em}
h2{font-size:12px;color:#6B7280;font-weight:600;letter-spacing:.06em;margin:2em 0 .5em}
ul{list-style:none;padding:0;margin:0}
li{border-bottom:1px solid #E7E8E9}
li a{display:flex;gap:10px;align-items:baseline;padding:10px 2px;color:#15191C;text-decoration:none}
li a:hover{color:#0E5A46}
li i{font-style:normal;color:#6B7280;font-size:12px;min-width:58px;font-variant-numeric:tabular-nums}
li b{font-weight:600;font-size:14px;flex:1}
li em{font-style:normal;color:#6B7280;font-size:11px}
p{margin:.6em 0}
.note{background:#F4F6F5;border-radius:10px;padding:12px 14px;font-size:13px;color:#4B5563;margin:1.2em 0}
.note b{color:#15191C}
code{background:rgba(14,90,70,.07);padding:.1em .35em;border-radius:4px;font-size:.9em;
 font-family:ui-monospace,Consolas,monospace}
.btn{display:inline-block;margin:16px 0 0;padding:10px 20px;background:#0E5A46;color:#fff;
 border-radius:9px;font-size:14px;text-decoration:none}
footer{margin-top:34px;padding-top:14px;border-top:1px solid #E7E8E9;color:#6B7280;font-size:12px}
footer a{color:#0E5A46;text-decoration:none}
@media(max-width:520px){.wrap{padding:22px 14px 60px}h1{font-size:1.3em}}
</style><style id="lingdu-a11y">@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation-duration:.01ms!important;animation-iteration-count:1!important;transition-duration:.01ms!important;scroll-behavior:auto!important}}</style></head><body data-module="__MOD__"><div class="wrap">
<p class="crumb"><a href="../">全部页面</a> / <a href="../../">灵度工坊</a></p>
__INNER__
<footer>本页是「__MOD__」模块的落地页 · <a href="../">全部页面</a> · <a href="../../">回主站</a></footer>
</div></body></html>"""


def esc(x):
    return html.escape(str(x), quote=False)


def jload(path, default=None):
    try:
        return json.load(io.open(path, encoding="utf-8"))
    except Exception:
        return default


def rows(items, unit=""):
    """[(链接, 角标, 主文, 备注)] → 紧凑列表；链接为空则渲染成不可点的行。"""
    out = []
    for href, badge, name, meta in items:
        inner = "<i>%s</i><b>%s</b>%s" % (esc(badge), esc(name), ("<em>%s</em>" % esc(meta)) if meta else "")
        out.append('<li><a href="%s">%s</a></li>' % (href, inner) if href else "<li><span>%s</span></li>" % inner)
    return "<ul>%s</ul>" % "".join(out)


MOD_NAME = {
    "plat": "平台概览", "bank": "题库", "security": "网安大纲", "cloud": "云盘资料",
    "vendors": "机构资料", "volumes": "知识卷", "passage": "篇式练习", "lab": "虚练台",
    "lab-linux": "虚练台 · Linux", "lab-py": "虚练台 · Python", "lab-vrp": "虚练台 · VRP",
    "lab-wps": "虚练台 · WPS", "notes": "记录", "final": "期末冲刺", "syllabus": "教学大纲",
    "resources": "资料库", "wps": "云库", "method": "背题法", "import": "导入", "legal": "声明",
}


def page(mod, title, h1, lede, blocks):
    inner = ['<h1>%s</h1><p class="lede">%s</p>' % (esc(h1), lede)] + blocks
    name = "篇式练习" if mod.startswith("pg-") else (MOD_NAME.get(mod) or mod)
    out = SHELL.replace("「__MOD__」模块的落地页", "「%s」模块的落地页" % esc(name))
    return (out.replace("__TITLE__", esc(title)).replace("__MOD__", esc(mod))
            .replace("__INNER__", "\n".join(inner)))


def w(mroot, mod, html_text):
    d = os.path.join(mroot, mod)
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, "index.html")
    io.open(p, "w", encoding="utf-8", newline="\n").write(html_text)
    return os.path.getsize(p)


# ---------------- 数据 ----------------

def banks():
    """23 个库：[库 key, 名称, 题数]，按题数降序。"""
    try:
        j = json.loads(io.open(os.path.join(DOCS, "data", "bank.js"), encoding="utf-8")
                       .read().split("=", 1)[1].rstrip().rstrip(";"))
        out = []
        for k, v in (j.get("banks") or {}).items():
            n = int(v.get("n") or 0)
            if n:
                out.append((k, v.get("name") or k, n))
        return sorted(out, key=lambda x: -x[2])
    except Exception:
        return []


def syl():
    """三卷大纲：[卷, 名称, 条数]。"""
    out = []
    for vid, name, fn in (("aisec", "AI 安全比赛大纲", "syllabus-aisec.json"),
                          ("ict", "华为 ICT 大赛考试大纲", "syllabus-ict.json"),
                          ("hcip", "华为 HCIP 课程大纲", "syllabus-hcip.json")):
        d = jload(os.path.join(ROOT, "data", fn), {}) or {}
        n = 0
        for m in d.get("modules") or []:
            n += int(m.get("count") or len(m.get("items") or []) or 0)
        for c in d.get("chapters") or []:
            n += 1
        if n:
            out.append((vid, name, n))
    return out


def passage():
    d = jload(os.path.join(ROOT, "data", "passage", "index.json"), {}) or {}
    out = []
    for v in d.get("vols") or []:
        st = v.get("stats") or {}
        out.append((v.get("id"), v.get("title") or v.get("id"), v.get("sub") or "",
                    int(st.get("lessons") or 0), int(st.get("questions") or 0), v.get("file") or ""))
    return out


def lessons(vid):
    for x in passage():
        if x[0] == vid:
            d = jload(os.path.join(ROOT, "data", "passage", x[5]), {}) or {}
            return d.get("lessons") or []
    return []


def xpan():
    d = jload(os.path.join(ROOT, "data", "resources", "xpan.json"), {}) or {}
    return [(p.get("id"), p.get("name") or p.get("id"), int(p.get("count") or 0),
             p.get("platform") or "") for p in (d.get("packs") or [])]


def _ent_clusters():
    d = jload(os.path.join(ROOT, "data", "ledger", "entities.json"), {}) or {}
    return len(d.get("clusters") or [])


def levels(mode):
    n = 0
    for p in glob.glob(os.path.join(DOCS, "l", mode, "*")):
        if os.path.isdir(p) and os.path.basename(p).isdigit():
            n = max(n, int(os.path.basename(p)))
    return n


# ---------------- 各模块 ----------------

def build(mroot, counts):
    c = counts or {}
    total = int(c.get("bank_total") or 0)
    libs = int(c.get("bank_libs") or 0)
    sizes = {}
    BK = banks()
    SY = syl()
    PG = passage()
    XP = xpan()

    # plat：平台概览 —— 一张真实规模表 + 一级入口，不写营销长文
    stat = rows([(h, a, b, d) for h, a, b, d in [
        ("../b/", "%d 题" % total, "题库 · %d 个库" % libs, "按库刷 / 按段刷 / 听题"),
        ("../p/", "%d 题" % int(c.get("passage_q") or 0), "知识卷 · %d 节" % int(c.get("passage_sec") or 0),
         "ict / aisec 备赛卷 + 应知应会三卷"),
        ("../s/", "%d 条" % int(c.get("syl_items") or 0), "三卷大纲", "一条一勾，进度存本机"),
        ("../l/", "%d 关" % int(c.get("lab_levels") or 0), "虚练台 · %d 个终端" % int(c.get("lab_modes") or 0),
         "Linux / Python / VRP 真判分"),
        ("../x/", "%d 文件" % int(c.get("wps_files") or 0), "云盘资料 · %d 个包" % len(XP), "带提取码与清单"),
        ("../exam/", "4 套", "整卷模拟考", "计时、交卷、逐题对"),
        ("../claims/", "1 账", "口径账本", "站里每个数字的唯一归口"),
        ("../claims/entities.html", "%d 概念" % _ent_clusters(), "实体索引",
         "题 / 考点 / 大纲 / 资料 同一 ID"),
    ]])
    sizes["plat"] = w(mroot, "plat", page(
        "plat", "平台概览 · 一个站做全部", "平台概览",
        "灵度工坊把刷题、读长文、勾大纲、敲命令、查资料放在一个站里，全部静态、无账号、进度只存本机。"
        "下面这张表是真实规模，数字由构建时的账本填。", [stat]))

    # bank：23 个库的目录（真目录，不是首页）
    sizes["bank"] = w(mroot, "bank", page(
        "bank", "题库 · %d 题 %d 库" % (total, libs), "题库",
        "%d 个库、%d 题。点库进去按考点分段刷；每题有独立地址，解析与答案分层标来源。" % (libs, total),
        ['<h2>全部库 · 按题量</h2>',
         rows([("../b/%s/" % k, "%d 题" % n, nm, "") for k, nm, n in BK]),
         '<a class="btn" href="../b/">进题库目录（大分类）→</a>']))

    # security：网安大纲三卷
    sizes["security"] = w(mroot, "security", page(
        "security", "网安大纲 · 能力模型与细则", "网安大纲",
        "三卷官方大纲，按模块拆到条目，能勾进度；原文照录，不改写成自己的话。",
        ['<h2>三卷</h2>',
         rows([("../s/%s/" % vid, "%d 条" % n, nm, "") for vid, nm, n in SY]),
         '<div class="note"><b>怎么用</b>：点进一卷，逐条勾；勾过的存在本机 '
         '<code>tikuHub.set.v1</code>，换设备不会自动同步。</div>']))

    # cloud：云盘 7 包
    sizes["cloud"] = w(mroot, "cloud", page(
        "cloud", "云盘资料 · 班级云库清单", "云盘资料",
        "班级云库里的网盘分享清单：包名、平台、文件数、提取码。清单本身在站内，文件在原网盘。",
        ['<h2>%d 个包</h2>' % len(XP),
         rows([("../x/%s/" % i, "%d 文件" % n, nm, pf) for i, nm, n, pf in XP]),
         '<div class="note">提取码跟着包页走；<b>站内只放清单，不放文件本体</b>，'
         '版权与可用性以原网盘为准。</div>']))

    # vendors：机构资料
    sizes["vendors"] = w(mroot, "vendors", page(
        "vendors", "机构资料 · 三家的公开页", "机构资料",
        "网盾、360 智榜样、众元的公开页各存一份原文，用于对照口径；不转述成二手笔记。",
        ['<h2>三家 · 18 页</h2>', rows([("../v/", "18 页", "机构原文存档", "一页一址")]),
         '<div class="note">原文照录的意义：口径有争议时能回到原文，而不是回到谁的总结。</div>']))

    # volumes：知识卷总览（与 _m_raw 版同一内容，迁到这里统一生成）
    KV = jload(os.path.join(ROOT, "data", "knowledge", "index.json"), {}) or {}
    kv_rows = []
    for v in KV.get("volumes") or []:
        st = v.get("stats") or {}
        vid = v.get("id")
        if (v.get("kind") or "") == "corpus":
            badge = "%d 篇" % int(st.get("articles") or 0)
            meta = "%d 段 · %d 字" % (int(st.get("paras") or 0), int(st.get("chars") or 0))
        else:
            badge = "%d 章" % int(st.get("sections") or 0)
            meta = "%d 条 · %d 字" % (int(st.get("items") or 0), int(st.get("chars") or 0))
        kv_rows.append(("../p/%s/" % vid, badge, v.get("title") or vid, meta))
    sizes["volumes"] = w(mroot, "volumes", page(
        "volumes", "知识卷 · 长文型与条目型", "知识卷",
        "应知应会三卷 + 备赛知识两卷，每章每节一个可分享地址；条目点一下记「已背」，"
        "进度与主站阅读器同一份（<code>tikuHub.vol.v1</code>）。",
        ['<h2>应知应会 · 逐条背</h2>', rows(kv_rows),
         '<h2>备赛知识卷 · 读过自测</h2>',
         rows([("../p/%s/" % vid, "%d 节" % ls, t, "%d 题 · %s" % (qn, sub))
               for vid, t, sub, ls, qn, _f in PG]),
         '<a class="btn" href="../../p/">打开「一节一址」总目录 →</a>',
         '<h2>三卷旧地址</h2>'
         '<p style="font-size:12.5px;color:#6b7280;line-height:1.7">以前分享出去的 '
         '<code>/m/vol-hist-gangyao/</code>、<code>/m/vol-wl3-exam/</code>、<code>/m/vol-mao-articles/</code> '
         '已经并进「一节一址」，从旧链进来会看到一张中转说明页，不会再出现首页副本：'
         '<a href="vol-hist-gangyao/">史纲</a> · <a href="vol-wl3-exam/">大纲</a> · '
         '<a href="vol-mao-articles/">毛选</a>。</p>']))

    # passage：篇式练习总览
    sizes["passage"] = w(mroot, "passage", page(
        "passage", "篇式练习 · 读完一节就测本节", "篇式练习",
        "长文按节切开，每节后面挂本节自测；先读后测，不跳步。两卷共 %d 节 %d 题。"
        % (int(c.get("passage_sec") or 0), int(c.get("passage_q") or 0)),
        ['<h2>两卷</h2>',
         rows([("../p/%s/" % vid, "%d 节" % ls, t, "%d 题" % qn) for vid, t, sub, ls, qn, _f in PG]),
         '<div class="note">题就在节页里，读完往下拉就是自测；错题不进错题本，回题库按考点再练。</div>']))

    # pg-<卷>：单卷的节目录（真目录，93 / 88 节）
    for vid, t, sub, ls, qn, _f in PG:
        L = lessons(vid)
        groups, cur = [], None
        for i, x in enumerate(L, 1):
            p = x.get("part") or "未分组"
            if cur != p:
                groups.append((p, []))
                cur = p
            groups[-1][1].append((i, x))
        # 不在这里重复整份节目录（/p/<卷>/ 已经是那一页）：这一页给"按部分进"和"开头几节"，
        # 全部节交给 /p/ 卷目录。两处都列同一张表，才是真的多余。
        blocks = ['<h2>按部分</h2>',
                  rows([("../../p/%s/" % vid, "%d 节" % len(arr), p_,
                         "%d 题" % sum(len(y.get("questions") or []) for _, y in arr))
                        for p_, arr in groups]),
                  '<h2>开头几节</h2>',
                  rows([("../../p/%s/%d/" % (vid, i), "%02d" % i, y.get("title") or "", "")
                        for i, y in enumerate(L[:8], 1)]),
                  '<a class="btn" href="../../p/%s/">全部 %d 节 →</a>' % (vid, len(L))]
        sizes["pg-" + vid] = w(mroot, "pg-" + vid, page(
            "pg-" + vid, "%s · 篇式练习" % t, t[:40],
            "%s · 共 %d 节 %d 题，每节一个地址，读完就地自测。" % (esc(sub), ls, qn), blocks))

    # lab：虚练台三模式
    lab_rows = []
    for m, nm, ds in (("linux", "Linux 实训", "文件与权限"),
                      ("py", "Python 脚本", "语法与语义"),
                      ("vrp", "VRP 网络", "真机同款命令")):
        n = levels(m)
        if n:
            lab_rows.append(("../l/%s/" % m, "%d 关" % n, nm, ds))
    sizes["lab"] = w(mroot, "lab", page(
        "lab", "虚练台 · 命令真判分", "虚练台",
        "网页里的假终端：敲命令改的是设备状态，判分看状态不看文本，所以抄答案没用。",
        ['<h2>%d 关</h2>' % int(c.get("lab_levels") or 0), rows(lab_rows),
         '<div class="note"><b>判分口径</b>：Linux 看文件与权限、Python 看程序输出、VRP 看接口与路由表，'
         '每关都有要求与参考命令，错了给差在哪。</div>']))

    # lab-<模式>：各模式关卡清单
    for m, nm, ds in (("linux", "Linux 实训", "文件与权限"),
                      ("py", "Python 脚本", "语法与语义"),
                      ("vrp", "VRP 网络", "真机同款命令")):
        n = levels(m)
        if not n:
            continue
        items = [("../../l/%s/%d/" % (m, i), "第 %d 关" % i, nm, "") for i in range(1, n + 1)]
        sizes["lab-" + m] = w(mroot, "lab-" + m, page(
            "lab-" + m, "%s · 虚练台" % nm, "%s · %d 关" % (nm, n),
            "%s。%d 关逐关做，每关一个地址，做完能回看要求与参考命令。" % (ds, n),
            [rows(items), '<div class="note">判分看设备/程序状态，不看命令文本。</div>']))

    # lab-wps：WPS 操作题
    sizes["lab-wps"] = w(mroot, "lab-wps", page(
        "lab-wps", "WPS 操作题 · 虚练台", "WPS 操作题",
        "WPS 操作题按步骤做，判分对照步骤结果。练习入口在「云库」模块里，这里只做说明。",
        [rows([("../wps/", "说明", "云库 · WPS 与云文档", ""),
               ("../../b/", "题库", "按库刷题", "")]),
         '<div class="note">操作题没有终端可敲，判分靠结果文件/步骤勾选；所以这一项只做清单与说明。</div>']))

    # notes：本机记录
    sizes["notes"] = w(mroot, "notes", page(
        "notes", "记录 · 只存在你这台设备", "记录",
        "站里没有账号，做题记录、勾过的条目、字号与夜间偏好全部存在浏览器的 localStorage，"
        "换设备或清缓存就没了。这是设计选择：不收集、不上传。",
        ['<h2>存了些什么</h2>',
         rows([("", "做题", "<code>tikuHub.v2</code>", "题号、对错、次数"),
               ("", "应知应会", "<code>tikuHub.vol.v1</code>", "条目背过几次、下次复习"),
               ("", "大纲勾选", "<code>tikuHub.set.v1</code>", "哪些条目已勾"),
               ("", "虚练", "<code>ld.labmode</code> / <code>ld.vrp.v2</code> / <code>ld.py.v1</code>", "关卡与设备状态"),
               ("", "阅读偏好", "<code>ld.read.fs</code> / <code>ld.read.theme</code>", "字号、夜间"),
               ("", "篇式练习", "<code>ld.pg.rec</code>", "读到第几节")]),
         '<div class="note"><b>想清空</b>：浏览器设置里清这个站的站点数据即可；'
         '<b>想带走</b>：清空前先把要留的记下来，站内不提供导出。</div>']))

    # final：期末冲刺
    sizes["final"] = w(mroot, "final", page(
        "final", "期末冲刺 · 卷与套题", "期末冲刺",
        "期末卷与整卷套题：先整卷计时做一遍，再按考点回题库补。自测题是自拟练习，不是期末原题。",
        ['<h2>已收的卷</h2>',
         rows([("../exam/", "4 套", "整卷模拟考", "计时 / 交卷 / 逐题对"),
               ("../../b/basesw/", "145 题", "基础软件期末", "转录自期末卷"),
               ("../../b/swfinal/", "35 题", "基础软件期末（补）", "")]),
         '<div class="note">整卷模式会记时，交卷后按考点给薄弱项；单题都在题库里，可以只补那几块。</div>']))

    # syllabus：教学大纲对照
    sizes["syllabus"] = w(mroot, "syllabus", page(
        "syllabus", "教学大纲 · 课程对照", "教学大纲",
        "把课程大纲与站内题目、知识卷对上：哪些章有题、哪些章还空着。",
        [rows([("../s/", "%d 条" % int(c.get("syl_items") or 0), "三卷官方大纲", "一条一勾"),
               ("../p/", "%d 节" % int(c.get("passage_sec") or 0), "知识卷", "长文按节读"),
               ("../../b/", "%d 题" % total, "题库", "按库按考点")]),
         '<div class="note">缺口由实体索引算：概念有题没大纲、有大纲没题，都在 '
         '<a href="../claims/entities.html">实体索引</a>里列着。</div>']))

    # resources：资料库
    sizes["resources"] = w(mroot, "resources", page(
        "resources", "资料库 · 链接与包", "资料库",
        "外部资料归档：抖音链接 %d 条、云盘 %d 包、机构原文 18 页。每条都能回原文，不做二手转述。"
        % (int(c.get("links") or 0), len(XP)),
        [rows([("../ref/links/", "%d 条" % int(c.get("links") or 0), "链接归档", "标题 / 账号 / 时间"),
               ("../x/", "%d 包" % len(XP), "云盘清单", "带提取码"),
               ("../v/", "18 页", "机构原文", ""),
               ("../ref/notes/", "规则", "素材处理规则", "两条来源、一套审核规格")])]))

    # wps：云库
    sizes["wps"] = w(mroot, "wps", page(
        "wps", "云库 · WPS 与云文档", "云库",
        "班级云库里的文档入口：课件、扫描件、表格。站内只索引，不下发文件。",
        [rows([("../x/", "%d 包" % len(XP), "网盘分享", "带提取码"),
               ("../cloud/", "清单", "云盘资料页", ""),
               ("../lab-wps/", "说明", "WPS 操作题", "")]),
         '<div class="note">云文档链接可能失效，失效以原平台状态为准；站内清单会跟着改。</div>']))

    # method：背题法（真内容，四步）
    sizes["method"] = w(mroot, "method", page(
        "method", "背题法 · 四步走完一遍", "背题法",
        "题库里那套「四步背题法」的原样说明：不是玄学，是把一道题拆成四次不同的动作。",
        ['<h2>四步</h2>',
         rows([("", "一", "看题干，先自己答", "不点选项，先在脑子里给答案"),
               ("", "二", "对答案，标对错", "错的立刻看解析，不看第二遍题干"),
               ("", "三", "只重做错的那几道", "对的不再刷，省时间"),
               ("", "四", "隔天回看错题", "当天会的不算会，隔天还对才算")]),
         '<div class="note"><b>为什么四步</b>：一遍刷完的错觉最强。四步把「见过」和「记住」分开，'
         '第二步的错题就是第三、四步的全部材料。<br>应知应会条目型同理：点一下记「已背」，隔天再点才算过。</div>',
         '<a class="btn" href="../../b/">去题库试一遍 →</a>']))

    # import：导入
    sizes["import"] = w(mroot, "import", page(
        "import", "导入 · 自己加一套题", "导入",
        "粘 JSON、拖文件、传截图都能进；进库前先过格式校验，缺字段的会标出来。",
        [rows([("../../b/", "%d 库" % libs, "看现有库的格式", "一套 JSON 一份"),
               ("../bank/", "目录", "题库模块", ""),
               ("../claims/", "对账", "入库后跑账本", "数字自动对齐")]),
         '<div class="note"><b>字段</b>：题干 / 选项 / 答案 / 知识点 / 档位 / 解析，'
         '六项齐了才算完整；来源与版本另记，不塞进题干。</div>']))

    # legal：声明
    sizes["legal"] = w(mroot, "legal", page(
        "legal", "声明 · 来源、版权与免责", "声明",
        "站内题与文都是学习用途的整理，逐条标来源；标注不是授权，转载前请看原出处。",
        ['<h2>三条</h2>',
         rows([("", "一", "来源逐条标", "题、文、大纲、机构页各自写出处，改写不当引文"),
               ("", "二", "免责不等于授权", "标了出处只说明「从哪来」，不代表有权再分发"),
               ("", "三", "发现错就标", "答案存疑逐题挂标，不偷偷改；平台判分与站内答案不一致的也标")]),
         '<div class="note">涉及官方考试的内容以官方发布为准；本站的自测、推定、复核结论都单独标注，'
         '不冒充官方口径。</div>']))

    return sizes
