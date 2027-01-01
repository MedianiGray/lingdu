# -*- coding: utf-8 -*-
"""
一条内容一条地址（2026-12-22）。

用户要求"其他所有页面都是同样的要求"：不只是模块和卷，每一条内容都能单独打开、
单独分享、能上一条下一条。主站是单页应用，hash 分不出这种地址，所以这里把每类
实体预渲染成静态页：

  docs/q/<库>/              这一库的全部题目（按主题分组，题号成链）
  docs/q/<库>/<n>/          第 n 题一页：题干、选项、答案、解析、上一题/下一题
  docs/s/<考试>/            大纲一卷的知识点目录
  docs/s/<考试>/<模块>/      一个模块一页（含它下面全部知识点与要求）
  docs/x/<包>/              网盘每一包一页（文件清单、提取码、原分享）
  docs/v/<机构>/            一家机构一页（它名下所有公开页面）
  docs/v/<机构>/<n>/        机构的一个页面一页（正文存站内，另给原站）
  docs/l/<子模式>/          虚练一个子模式的关卡目录
  docs/l/<子模式>/<n>/      一关一页（目标、要求、提示、参考命令）

共用 docs/q/ld.css 与 docs/q/ld.js（字号、夜间、左右键翻条）。
"""
import html
import io
import json
import os
import re
import shutil

import build_read_pages as R

ROOT = R.ROOT
DOCS = os.path.join(ROOT, "docs")
DATA = os.path.join(ROOT, "data")

CASE_TXT = {"A": "第一例 · HCIA-AI", "B": "第二例 · 云赛道", "C": "第三例 · 基础软件",
            "D": "第四例 · 网络赛道", "E": "我的上传", "F": "第五例 · 入党积极分子",
            "G": "第六例 · 计算机二级"}
KIND = {"j": "判断", "s": "单选", "m": "多选", "f": "填空"}

EXTRA_CSS = """
.opts{list-style:none;padding:0;margin:1em 0}
.opts li{border:1px solid var(--line);border-radius:10px;padding:9px 12px;margin:6px 0;background:var(--card);font-size:.98em}
.opts li.ok{border-color:var(--accent);box-shadow:inset 3px 0 0 var(--accent)}
.opts li i{font-style:normal;color:var(--dim);margin-right:6px;font-family:ui-monospace,Consolas,monospace}
.opts li.ok i{color:var(--accent);font-weight:600}
.ansbox{display:flex;align-items:baseline;gap:10px;margin:1.2em 0 .2em;padding:12px 14px;border-radius:12px;
        background:rgba(14,90,70,.06);border:1px solid var(--line)}
html[data-theme="dark"] .ansbox{background:rgba(127,205,180,.08)}
.ansbox .lb{font-size:12px;color:var(--dim)}
.ansbox .av{font-size:1.1em;font-weight:600;color:var(--accent);letter-spacing:.05em}
.meta{margin:2em 0 0;padding-top:14px;border-top:1px dashed var(--line);font-size:12px;color:var(--dim);line-height:1.8}
.meta b{font-weight:600;color:var(--fg)}
.chips{display:flex;flex-wrap:wrap;gap:6px;margin:14px 0 0}
.chips a{font:inherit;font-size:12px;padding:4px 9px;border:1px solid var(--line);border-radius:999px;
         color:var(--dim);background:var(--card);font-family:ui-monospace,Consolas,monospace}
.chips a:hover{color:var(--accent);border-color:var(--accent)}
.files{list-style:none;padding:0;margin:.6em 0}
.files li{padding:7px 2px;border-bottom:1px solid var(--line);font-size:.94em;display:flex;gap:10px}
.files li span{margin-left:auto;color:var(--dim);font-size:11px;white-space:nowrap}
.files li b{font-weight:500}
.tag{display:inline-block;font-size:11px;padding:1px 7px;border-radius:999px;border:1px solid var(--line);
     color:var(--dim);margin-left:6px}
.raw{white-space:pre-wrap;font-size:.94em;line-height:1.85}
.kv{display:flex;gap:10px;font-size:13px;color:var(--dim);margin:.5em 0}
.kv b{color:var(--fg);font-weight:600}
"""


def esc(s):
    return R.esc(s)


def inline(s):
    return R.inline(s)


def write(path, content):
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)


def page(up, title, inner, desc=""):
    return """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>%s</title><meta name="description" content="%s">
<link rel="stylesheet" href="%sq/ld.css"><style id="ent-table">table td:first-child,table th:first-child{white-space:nowrap}table td:first-child{color:var(--dim)}code{overflow-wrap:anywhere}</style></head><body>%s
<script src="%sq/ld.js"></script></body></html>""" % (esc(title), esc(desc), up, inner, up)


def top(up, back_href, back_txt, title, pos):
    return ('<div class="top"><div class="top-in">'
            '<a class="back" href="%s">%s</a>'
            '<div class="vt">%s<small>%s</small></div>'
            '<div class="tools"><button data-fs="-">A-</button><button data-fs="+">A+</button>'
            '<button data-theme-toggle>夜间</button></div></div></div>'
            % (back_href, back_txt, esc(title), esc(pos)))


def setup_assets():
    """共用样式与脚本：所有实体页只引这两份，不各带一套。"""
    css = R.CSS + EXTRA_CSS
    write(os.path.join(DOCS, "q", "ld.css"), css)
    write(os.path.join(DOCS, "q", "ld.js"), R.JS)


# ---------------------------------------------------------------- 题库：一题一址
def q_answer(q):
    t = q.get("t")
    a = q.get("a") or []
    if t == "j":
        return "正确" if (a and str(a[0]).upper().startswith("J")) else "错误"
    if t == "f":
        if a:
            return " / ".join(str(x) for x in a)
        # 填空题有一部分原始答案没单列成 a，但解析开头就是「答案 X。」，从那里取
        ex = q.get("ex") or {}
        w = ex.get("w") if isinstance(ex, dict) else ""
        m = re.search(r"答案\s*([^\s。，；、]+)", w or "")
        if m:
            return m.group(1)
        return "答案未收录（可看下面解析）"
    return "".join(str(x) for x in a) or "答案未收录"


def q_explain(q):
    ex = q.get("ex") or {}
    out = []
    if isinstance(ex, dict):
        if ex.get("w"):
            out.append(("为什么", ex["w"]))
        d = (ex.get("d") or "").strip()
        # d 有不少是「逐题解析」这类占位词，没有信息量就不摆出来
        if len(d) >= 12 and d not in ("逐题解析", "暂无", "略"):
            out.append(("干扰项", d))
        # s 基本都是题库来源名，页脚 meta 里已经有来源，不再重复摆一段

    if isinstance(ex, str) and ex:
        out.append(("解析", ex))
    for f, lb in (("tip", "提示"), ("answerNote", "答案说明")):
        if q.get(f):
            out.append((lb, q[f]))
    return out


def q_body(q, lib_name, case, i, total, prev_no, next_no, lib_key):
    t = q.get("t")
    opts = q.get("o") or []
    ans = q_answer(q)
    letters = "ABCDEFGH"
    right = set()
    if t in ("s", "m"):
        right = set(str(x).upper() for x in (q.get("a") or []))
    h = [top("../../", "../../", "题库", lib_name, "%s · 第 %d / %d 题 · %s" % (
        CASE_TXT.get(case, "题库"), i, total, KIND.get(t, "题"))),
         '<main><h1>%s</h1>' % inline(q.get("q", ""))]
    if opts:
        h.append('<ul class="opts">')
        for k, o in enumerate(opts):
            L = letters[k] if k < len(letters) else "?"
            ok = " ok" if L in right else ""
            h.append('<li class="%s"><i>%s</i>%s</li>' % (ok.strip(), L, inline(o)))
        h.append("</ul>")
    h.append('<div class="ansbox"><span class="lb">答案</span><span class="av">%s</span></div>' % esc(ans))
    exs = q_explain(q)
    for lb, tx in exs:
        h.append("<h3>%s</h3><p>%s</p>" % (esc(lb), inline(tx)))
    if not exs:
        h.append('<p style="color:var(--dim);font-size:.92em;margin-top:1.2em">这道题暂时没有逐题解析。</p>')
    meta = ["库 <b>%s</b>" % esc(lib_name),
            "原卷题号 <b>%s</b>" % esc(q.get("no", i))]
    if q.get("topic"):
        meta.append("主题 <b>%s</b>" % esc(q["topic"]))
    if q.get("af"):
        meta.append("来源标记 <b>%s</b>" % esc(q["af"]))
    h.append('<div class="meta">%s</div>' % " · ".join(meta))
    # 上一条 / 下一条
    prev_a = ('<a rel="prev" href="../%d/">← 上一题</a>' % prev_no) if prev_no else '<span class="off" aria-disabled="true">← 上一题</span>'
    next_a = ('<a rel="next" href="../%d/">下一题 →</a>' % next_no) if next_no else '<span class="off" aria-disabled="true">下一题 →</span>'
    h.append('<div class="nav">%s<span class="mid">%d / %d</span>%s</div>' % (prev_a, i, total, next_a))
    if next_no:
        h.append('<a class="next-big" rel="next" href="../%d/">下一题 →</a>' % next_no)
    h.append('<div class="chips">'
             '<a href="../">这一库全部题目</a>'
             '<a href="../../../b/%s/">回站内刷这一库</a>'
             '<a href="../../">所有题库</a></div>' % lib_key)
    h.append('<footer><a href="../../">← 回《%s》题目目录</a> · <a href="../../../">回灵度工坊</a></footer></main>'
             % esc(lib_name))
    return "".join(h)


def build_questions(bybank, banks):
    """bybank: {库key: [题...]}（构建时的内存对象，含解析）；banks: payload['banks']"""
    out_root = os.path.join(DOCS, "q")
    if os.path.isdir(out_root):
        shutil.rmtree(out_root)
    os.makedirs(out_root)
    setup_assets()

    libs = []
    total_pages = 0
    for k, arr in bybank.items():
        if not arr:
            continue
        bn = (arr[0].get("bn") or banks.get(k, {}).get("name") or k)
        case = banks.get(k, {}).get("case") or "A"
        libs.append((k, bn, case, len(arr)))

        # 库目录：按主题分组，题号成链
        groups = []
        for idx, q in enumerate(arr):
            g = q.get("topic") or "未分组"
            if not groups or groups[-1][0] != g:
                groups.append((g, []))
            groups[-1][1].append((idx + 1, q))
        # 主题可能散着出现，合并同名
        merged, order = {}, []
        for g, items in groups:
            if g not in merged:
                merged[g] = []
                order.append(g)
            merged[g].extend(items)

        h = [top("../", "../", "题库", bn, "%d 题 · 每题一个地址" % len(arr)),
             '<main><div class="no">%s</div><h1>%s</h1>'
             % (esc(CASE_TXT.get(case, "题库")), esc(bn)),
             '<p style="color:var(--dim);font-size:13px;margin:.2em 0 1.4em">共 %d 题，按主题分组；'
             '点题号直接进那一题，每题都能单独分享。</p>' % len(arr)]
        for g in order:
            items = merged[g]
            h.append('<h3>%s <span class="tag">%d 题</span></h3><div class="chips">' % (esc(g), len(items)))
            for n, q in items:
                h.append('<a href="%d/" title="%s">%d</a>' % (n, esc((q.get("q") or "")[:40]), n))
            h.append("</div>")
        h.append('<div class="chips" style="margin-top:26px"><a href="../../">所有题库</a>'
                 '<a href="../../b/%s/">回站内刷这一库</a></div>' % k)
        h.append('<footer>每题一个地址：/q/%s/题号/ · <a href="../../">回灵度工坊</a></footer></main>' % k)
        write(os.path.join(out_root, k, "index.html"),
              page("../../", "%s · 全部 %d 题 · 灵度工坊" % (bn, len(arr)), "".join(h)))

        # 单题页
        total = len(arr)
        for idx, q in enumerate(arr):
            n = idx + 1
            body = q_body(q, bn, case, n, total, n - 1 if n > 1 else None,
                          n + 1 if n < total else None, k)
            write(os.path.join(out_root, k, str(n), "index.html"),
                  page("../../../", "%s · %s题 · 灵度工坊" % ((q.get("q") or "")[:30], KIND.get(q.get("t"), "")),
                       body, (q.get("q") or "")[:120]))
            total_pages += 1

    # /q/ 总目录
    libs.sort(key=lambda r: -r[3])
    rows = "".join('<li><a href="%s/"><b>%s</b><span>%s · %d 题</span></a></li>'
                   % (k, esc(bn), esc(CASE_TXT.get(c, "题库")), n) for k, bn, c, n in libs)
    idx_page = """<div class="top"><div class="top-in"><a class="back" href="../">主站</a>
<div class="vt">题库 · 一题一址<small>%d 库 · %d 题</small></div>
<div class="tools"><button data-fs="-">A-</button><button data-fs="+">A+</button><button data-theme-toggle>夜间</button></div></div></div>
<main class="toc"><h1>题库</h1><p class="sub">%d 个库、%d 道题，每题一条地址。点库进目录，点题号直接到题。</p>
<ul>%s</ul></main><footer>共 %d 页题目。站内刷题仍在 <a href="../b/">主站题库</a>，这里适合单题背、单题分享。</footer>""" % (
        len(libs), total_pages, len(libs), total_pages, rows, total_pages)
    write(os.path.join(out_root, "index.html"), page("../", "题库 · 一题一址 · 灵度工坊", idx_page))
    print("entity: 题库 %d 库 · %d 题页面 -> docs/q/" % (len(libs), total_pages))


# ---------------------------------------------------------------- 大纲：一模块一址
def build_syllabus():
    out_root = os.path.join(DOCS, "s")
    if os.path.isdir(out_root):
        shutil.rmtree(out_root)
    os.makedirs(out_root)
    exams = []
    for fn, key in (("syllabus-ict.json", "ict"), ("syllabus-aisec.json", "aisec"),
                    ("syllabus-hcip.json", "hcip")):
        p = os.path.join(DATA, fn)
        if not os.path.exists(p):
            continue
        exams.append((key, json.load(open(p, encoding="utf-8"))))

    cards, mod_total, item_total = [], 0, 0
    for key, d in exams:
        meta = d.get("meta") or {}
        name = meta.get("name") or key
        mods = d.get("modules") or []
        # 卷目录
        rows = []
        for m in mods:
            nitems = sum(len(c.get("items") or []) for c in (m.get("cats") or []))
            rows.append('<li><a href="%s/"><i>%s</i>%s<em>%d 点 · %d 项</em></a></li>'
                        % (m.get("key"), esc(m.get("weight") or ""), esc(m.get("name") or ""),
                           len(m.get("cats") or []), nitems))
        n_items = sum(len(c.get("items") or []) for m in mods for c in (m.get("cats") or []))
        if not mods:
            # 扫描件（无文字层）这类卷拆不出模块，别摆一个空目录装样子，直接讲清楚
            head_meta = "原件为扫描件，模块未拆分"
            empty_note = ('<div class="chips"><a href="../../m/wps/">回站内云库看原件</a></div>'
                          '<p class="sub" style="margin-top:14px">这一份的来源是站内云库里的扫描件 PDF，'
                          '没有文字层，读不出模块与知识点，所以这里只留出处，不造假目录。</p>')
        else:
            head_meta = "%d 个模块 · %d 项知识点" % (len(mods), n_items)
            empty_note = ""
        sub_line = ("每个模块一条地址，方便单模块过一遍、单独发人。" if mods
                    else "原件是扫描件，没有文字层，模块拆不出来。")
        body = (top("../../", "../", "大纲", name, head_meta) +
                '<main class="toc"><h1>%s</h1><p class="sub">%s · %s</p>'
                '<ul>%s</ul>%s</main><footer>来源：%s</footer>'
                % (esc(name), esc(meta.get("source") or ""), sub_line, "".join(rows), empty_note, esc(meta.get("source") or "")))
        write(os.path.join(out_root, key, "index.html"), page("../../", "%s · 大纲 · 灵度工坊" % name, body))
        cards.append((key, name, len(mods), meta.get("total") or 0))
        mod_total += len(mods)

        # 模块页
        for m in mods:
            h = [top("../../../", "../", "模块目录", name, "%s · 占分 %s" % (m.get("name") or "", m.get("weight") or "")),
                 '<main><div class="no">%s · 占分 %s · %d 个知识点</div><h1>%s</h1>'
                 % (esc(name), esc(m.get("weight") or ""), m.get("count") or 0, esc(m.get("name") or ""))]
            for c in (m.get("cats") or []):
                h.append("<h3>%s</h3>" % esc(c.get("name") or ""))
                items = c.get("items") or []
                if items:
                    h.append("<ul>")
                    for it in items:
                        h.append("<li><b>%s</b>%s</li>" % (
                            esc(it.get("n") or ""),
                            ("：" + inline(it.get("d"))) if it.get("d") else ""))
                    h.append("</ul>")
                else:
                    h.append('<p style="color:var(--dim);font-size:.9em">这一项暂无细分条目。</p>')
                item_total += len(items)
            h.append('<div class="chips"><a href="../">这一卷其他模块</a>'
                     '<a href="../../../m/security/">回站内勾进度</a></div>')
            h.append('<footer><a href="../">← 回《%s》模块目录</a> · <a href="../../../">回灵度工坊</a></footer></main>'
                     % esc(name))
            write(os.path.join(out_root, key, m.get("key") or "m", "index.html"),
                  page("../../../", "%s · %s · 灵度工坊" % (m.get("name") or "", name), "".join(h)))

    rows = "".join('<li><a href="%s/"><b>%s</b><span>%s</span></a></li>'
                   % (k, esc(n), ("%d 个模块 · %d 项" % (c, t)) if c else "扫描件未拆分 · 点开看出处") for k, n, c, t in cards)
    write(os.path.join(out_root, "index.html"),
          page("../", "大纲 · 一模块一址 · 灵度工坊",
               '<div class="top"><div class="top-in"><a class="back" href="../">主站</a>'
               '<div class="vt">大纲 · 一模块一址<small>%d 卷 · %d 个模块</small></div>'
               '<div class="tools"><button data-fs="-">A-</button><button data-fs="+">A+</button>'
               '<button data-theme-toggle>夜间</button></div></div></div>'
               '<main class="toc"><h1>赛项大纲</h1><p class="sub">每个模块一条地址，方便单模块过一遍、单独发人。</p>'
               '<ul>%s</ul></main><footer>共 %d 个模块页。</footer>' % (len(cards), mod_total, rows, mod_total)))
    print("entity: 大纲 %d 卷 · %d 模块页 -> docs/s/" % (len(exams), mod_total))


# ---------------------------------------------------------------- 云盘：一包一址
def md2html(md):
    """把一份 md 落成页内 HTML：只认这份文档里实际用到的语法。

    认：# 标题、| 表格、- 列表、> 引注、--- 分隔、空行分段；行内交给 inline()
    （它处理 `code` 与 **粗体**）。不做嵌套，够用就行。
    """
    out, inul, i = [], False, 0
    lines = md.split("\n")
    while i < len(lines):
        s = lines[i].strip()
        if not s:
            if inul:
                out.append("</ul>")
                inul = False
            i += 1
            continue
        if s.startswith("|"):
            if inul:
                out.append("</ul>")
                inul = False
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            body = [r for r in rows if not all(re.fullmatch(r":?-{2,}:?", c) for c in r)]
            if body:
                t = ["<table>"]
                for k, r in enumerate(body):
                    tag = "th" if k == 0 else "td"
                    t.append("<tr>%s</tr>" % "".join("<%s>%s</%s>" % (tag, inline(c), tag) for c in r))
                t.append("</table>")
                out.append("".join(t))
            continue
        if s == "---":
            if inul:
                out.append("</ul>")
                inul = False
            out.append('<hr style="border:none;border-top:1px dashed var(--line);margin:2em 0">')
            i += 1
            continue
        m = re.match(r"^(#{1,4})\s+(.*)$", s)
        if m:
            if inul:
                out.append("</ul>")
                inul = False
            lv = len(m.group(1))
            tag = "h3" if lv <= 2 else "h4"
            out.append("<%s>%s</%s>" % (tag, inline(m.group(2)), tag))
            i += 1
            continue
        if s.startswith("- "):
            if not inul:
                out.append('<ul style="line-height:1.9;font-size:.95em">')
                inul = True
            out.append("<li>%s</li>" % inline(s[2:]))
            i += 1
            continue
        if s.startswith(">"):
            if inul:
                out.append("</ul>")
                inul = False
            out.append('<p style="color:var(--dim);font-size:13px;line-height:1.8">%s</p>' % inline(s.lstrip("> ")))
            i += 1
            continue
        if inul:
            out.append("</ul>")
            inul = False
        out.append('<p style="line-height:1.9">%s</p>' % inline(s))
        i += 1
    if inul:
        out.append("</ul>")
    return "\n".join(out)


def build_packs():
    p = os.path.join(DATA, "resources", "xpan.json")
    if not os.path.exists(p):
        return
    d = json.load(open(p, encoding="utf-8"))
    packs = d.get("packs") or []
    out_root = os.path.join(DOCS, "x")
    if os.path.isdir(out_root):
        shutil.rmtree(out_root)
    os.makedirs(out_root)

    PLAT = {"baidu": "百度网盘", "quark": "夸克网盘", "kdocs": "金山文档"}
    rows = []
    for pk in packs:
        pid = str(pk.get("id"))
        files = pk.get("files") or []
        h = [top("../../", "../", "云盘", pk.get("name") or pid,
                 "%s · %d 项" % (PLAT.get(pk.get("platform"), pk.get("platform") or ""), len(files))),
             '<main><div class="no">%s · 分享人 %s</div><h1>%s</h1>'
             % (esc(PLAT.get(pk.get("platform"), pk.get("platform") or "")), esc(pk.get("share_by") or "—"),
                esc(pk.get("name") or pid))]
        if pk.get("note"):
            h.append('<p style="color:var(--dim);font-size:13px">%s</p>' % inline(pk["note"]))
        if pk.get("pwd"):
            h.append('<div class="ansbox"><span class="lb">提取码</span><span class="av">%s</span></div>' % esc(pk["pwd"]))
        if pk.get("url") and not pk.get("private"):
            h.append('<p><a href="%s" target="_blank" rel="noopener">打开这份分享 ↗</a></p>' % esc(pk["url"]))
        elif pk.get("private"):
            h.append('<p style="color:var(--dim);font-size:13px">这份分享的加入链接不公开（能直接拿到他人空间权限），要进就找分享人。</p>')
        if files:
            h.append('<h3>包里的 %d 项</h3><ul class="files">' % len(files))
            for f in files:
                h.append('<li><b>%s</b>%s<span>%s %s</span></li>' % (
                    esc(f.get("n") or ""), " 📁" if f.get("dir") else "",
                    esc(f.get("s") or ""), esc(f.get("t") or "")))
            h.append("</ul>")
        if pk.get("raw"):
            pass
        # 包里除了文件清单，还常常要交代"先看哪几份""跳转页要用哪个码"，
        # 这类成组的短表就放在 sections 里：{"h": 小标题, "rows": [[左, 右], ...]}
        for sec in pk.get("sections") or []:
            if not sec.get("rows"):
                continue
            h.append('<h3>%s</h3><ul class="files">' % inline(sec.get("h") or ""))
            for r in sec["rows"]:
                h.append('<li><b>%s</b><span>%s</span></li>' % (inline(str(r[0])), inline(str(r[1]))))
            h.append("</ul>")
        vm = pk.get("videos_md")
        if vm:
            h.append('<p class="sub" style="font-size:13px"><a href="videos/">→ 78 集视频逐集解析</a>'
                     '<span style="color:var(--dim)"> · 全片字幕逐集还原，不下载视频也能看每集讲什么</span></p>')
        h.append('<div class="chips"><a href="../">所有云盘分享</a><a href="../../m/cloud/">回站内看</a></div>')
        h.append('<footer><a href="../">← 回云盘分享清单</a> · <a href="../../">回灵度工坊</a></footer></main>')
        write(os.path.join(out_root, pid, "index.html"),
              page("../../", "%s · 云盘分享 · 灵度工坊" % (pk.get("name") or pid), "".join(h)))
        if vm:
            p2 = vm if os.path.isabs(vm) else os.path.join(ROOT, vm)
            if os.path.exists(p2):
                md = io.open(p2, encoding="utf-8", errors="replace").read()
                body = (top("../../../", "../", "云盘", "%s · 视频逐集解析" % (pk.get("name") or pid), "视频资料 · 78 集") +
                        '<main><div class="no">视频资料 · 逐集解析</div><h1>JetRover 78 集视频逐集解析</h1>'
                        + md2html(md) +
                        '<div class="chips"><a href="../">回这一包</a><a href="../../">所有云盘分享</a></div>'
                        '<footer><a href="../">← 回包页</a> · <a href="../../">回云盘分享清单</a></footer></main>')
                write(os.path.join(out_root, pid, "videos", "index.html"),
                      page("../../../", "78 集视频逐集解析 · %s · 灵度工坊" % (pk.get("name") or pid), body))
        rows.append((pid, pk.get("name") or pid, PLAT.get(pk.get("platform"), ""), len(files)))

    lst = "".join('<li><a href="%s/"><i>%d 项</i>%s<em>%s</em></a></li>' % (i, n, esc(nm), esc(pl))
                  for i, nm, pl, n in rows)
    write(os.path.join(out_root, "index.html"),
          page("../", "云盘分享 · 一包一址 · 灵度工坊",
               '<div class="top"><div class="top-in"><a class="back" href="../">主站</a>'
               '<div class="vt">云盘分享 · 一包一址<small>%d 包</small></div>'
               '<div class="tools"><button data-fs="-">A-</button><button data-fs="+">A+</button>'
               '<button data-theme-toggle>夜间</button></div></div></div>'
               '<main class="toc"><h1>网盘分享</h1><p class="sub">每包一条地址，提取码和包内清单都在里面。</p>'
               '<ul>%s</ul></main><footer>包里文件要下载得先登录对应网盘。</footer>' % (len(rows), lst)))
    print("entity: 云盘 %d 包页 -> docs/x/" % len(rows))


# ---------------------------------------------------------------- 机构：一页一址
def build_vendors():
    p = os.path.join(DATA, "vendors", "vendors.json")
    if not os.path.exists(p):
        return
    d = json.load(open(p, encoding="utf-8"))
    vendors = d.get("vendors") or []
    out_root = os.path.join(DOCS, "v")
    if os.path.isdir(out_root):
        shutil.rmtree(out_root)
    os.makedirs(out_root)

    def raw_text(site):
        rp = site.get("raw") or ""
        if not rp:
            return ""
        cand = rp if os.path.isabs(rp) else os.path.join(ROOT, rp)
        for p2 in (cand, cand + ".txt", os.path.join(DATA, "vendors", "raw", os.path.basename(rp) + ".txt")):
            if os.path.exists(p2) and os.path.isfile(p2):
                try:
                    return io.open(p2, encoding="utf-8", errors="replace").read()
                except Exception:
                    return ""
        return ""

    cards, site_total = [], 0
    for v in vendors:
        key = v.get("key")
        sites = v.get("sites") or []
        # 机构页
        rows = []
        for i, s in enumerate(sites, 1):
            ok = "已存原文" if s.get("ok") else "未抓到"
            rows.append('<li><a href="%d/"><i>%s</i>%s<em>%s</em></a></li>'
                        % (i, ok, esc(s.get("name") or ""), esc(s.get("tag") or "")))
        body = (top("../../", "../", "机构", v.get("name") or key,
                    "%s · %d 个页面" % (v.get("kind") or "", len(sites))) +
                '<main><div class="no">%s</div><h1>%s</h1>' % (esc(v.get("kind") or ""), esc(v.get("name") or key)))
        if v.get("intro"):
            body += "<p>%s</p>" % inline(v["intro"])
        if v.get("home"):
            body += '<p><a href="%s" target="_blank" rel="noopener">原站 ↗</a></p>' % esc(v["home"])
        body += '<p class="sub" style="color:var(--dim);font-size:13px">%d 个页面，每页一条地址，正文都存了一份在站里。</p><ul class="toc" style="padding:0">%s</ul>' % (len(sites), "".join(rows))
        if v.get("todo"):
            body += '<p style="color:var(--dim);font-size:12.5px;margin-top:1.4em">%s</p>' % inline(v["todo"])
        body += '<div class="chips"><a href="../">三家机构</a><a href="../../m/vendors/">回站内看</a></div>'
        body += '<footer><a href="../">← 回机构清单</a> · <a href="../../">回灵度工坊</a></footer></main>'
        write(os.path.join(out_root, key, "index.html"),
              page("../../", "%s · 机构资料 · 灵度工坊" % (v.get("name") or key), body))
        cards.append((key, v.get("name") or key, len(sites), v.get("ok") or 0))

        # 每个页面一址
        for i, s in enumerate(sites, 1):
            tx = raw_text(s)
            h = [top("../../../", "../", "机构", v.get("name") or key, "%s · 第 %d / %d 页" % (s.get("name") or "", i, len(sites))),
                 '<main><div class="no">%s · %s</div><h1>%s</h1>'
                 % (esc(v.get("name") or ""), esc(s.get("tag") or ""), esc(s.get("name") or ""))]
            if s.get("url"):
                h.append('<p><a href="%s" target="_blank" rel="noopener">原站 ↗</a></p>' % esc(s["url"]))
            if s.get("brief"):
                h.append("<h3>这一页讲什么</h3><p>%s</p>" % inline(s["brief"]))
            if tx:
                # 原文按纯文本落页：引号一起转义，避免抓来的 <a href> 在页里被当链接解析
                h.append('<h3>站内原文</h3><div class="raw">%s</div>'
                         % html.escape(tx.strip()[:12000], quote=True))
            else:
                h.append('<p style="color:var(--dim);font-size:13px">这一页没抓到正文%s。</p>'
                         % (("：" + esc(s.get("reason"))) if s.get("reason") else ""))
            meta = []
            if s.get("fetched"):
                meta.append("抓取 <b>%s</b>" % esc(s["fetched"]))
            if s.get("bytes"):
                meta.append("原文 <b>%s</b> 字节" % esc(s["bytes"]))
            if meta:
                h.append('<div class="meta">%s</div>' % " · ".join(meta))
            prev_a = ('<a rel="prev" href="../%d/">← 上一页</a>' % (i - 1)) if i > 1 else '<span class="off" aria-disabled="true">← 上一页</span>'
            next_a = ('<a rel="next" href="../%d/">下一页 →</a>' % (i + 1)) if i < len(sites) else '<span class="off" aria-disabled="true">下一页 →</span>'
            h.append('<div class="nav">%s<span class="mid">%d / %d</span>%s</div>' % (prev_a, i, len(sites), next_a))
            h.append('<footer><a href="../">← 回《%s》全部页面</a> · <a href="../../../">回灵度工坊</a></footer></main>'
                     % esc(v.get("name") or ""))
            write(os.path.join(out_root, key, str(i), "index.html"),
                  page("../../../", "%s · %s · 灵度工坊" % (s.get("name") or "", v.get("name") or ""), "".join(h)))
            site_total += 1

    lst = "".join('<li><a href="%s/"><b>%s</b><span>%d 个页面 · 已存 %s 份</span></a></li>' % (k, esc(n), c, ok)
                  for k, n, c, ok in cards)
    write(os.path.join(out_root, "index.html"),
          page("../", "机构资料 · 一页一址 · 灵度工坊",
               '<div class="top"><div class="top-in"><a class="back" href="../">主站</a>'
               '<div class="vt">机构资料 · 一页一址<small>%d 家 · %d 页</small></div>'
               '<div class="tools"><button data-fs="-">A-</button><button data-fs="+">A+</button>'
               '<button data-theme-toggle>夜间</button></div></div></div>'
               '<main class="toc"><h1>机构公开资料</h1><p class="sub">每家机构一页，它名下每个页面也各一条地址；正文都存了站内一份，原站挂了也能看。</p>'
               '<ul>%s</ul></main><footer>共 %d 页原文。</footer>' % (len(cards), site_total, lst, site_total)))
    print("entity: 机构 %d 家 · %d 页原文 -> docs/v/" % (len(cards), site_total))


# ---------------------------------------------------------------- 虚练：一关一址
def _extract_tasks(path, varname="TASKS"):
    """从 site/*.js 里抠出 TASKS 数组的字面量字段（id/t/brief/hint/answer）。

    这些文件是浏览器脚本，函数体不能整体 eval；这里按对象边界切，只取四个字符串字段。
    """
    if not os.path.exists(path):
        return []
    s = io.open(path, encoding="utf-8", errors="replace").read()
    i = s.find("var %s = [" % varname)
    if i < 0:
        i = s.find("%s = [" % varname)
    if i < 0:
        return []
    j = s.find("[", i)
    depth, k, end = 0, j, -1
    while k < len(s):
        if s[k] == "[":
            depth += 1
        elif s[k] == "]":
            depth -= 1
            if depth == 0:
                end = k
                break
        k += 1
    if end < 0:
        return []
    body = s[j:end + 1]
    out = []
    # 按顶层对象切
    depth, start = 0, None
    chunks = []
    for idx, ch in enumerate(body):
        if ch == "{":
            if depth == 0:
                start = idx
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0 and start is not None:
                chunks.append(body[start:idx + 1])
                start = None
    for c in chunks:
        item = {}
        for f in ("id", "t", "brief", "hint", "answer"):
            m = re.search(r"""\b%s:\s*("(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*'|`(?:[^`\\]|\\.)*`)""" % f,
                          c, re.S)
            if m:
                raw = m.group(1)[1:-1]
                raw = (raw.replace("\\n", "\n").replace('\\"', '"')
                          .replace("\\'", "'").replace("\\`", "`"))
                item[f] = raw
        if item.get("t"):
            out.append(item)
    return out


LAB_SRC = [
    ("linux", "Linux 实训", "8 关文件与权限", "platform.js", "LAB_TASKS"),
    ("vrp", "VRP 网络", "16 关真机同款命令", "vrp.js", "TASKS"),
    ("py", "Python", "8 关脚本练习", "pylab.js", "TASKS"),
]


def build_labs():
    out_root = os.path.join(DOCS, "l")
    if os.path.isdir(out_root):
        shutil.rmtree(out_root)
    os.makedirs(out_root)
    cards, total = [], 0
    for key, name, sub, fn, varname in LAB_SRC:
        tasks = _extract_tasks(os.path.join(ROOT, "site", fn), varname)
        rows = []
        for i, t in enumerate(tasks, 1):
            rows.append('<li><a href="%d/"><i>%02d</i>%s<em>%s</em></a></li>'
                        % (i, i, esc(t.get("t") or ""), "有参考命令" if t.get("answer") else ""))
        body = (top("../../", "../", "虚练台", name, "%d 关 · 每关一个地址" % len(tasks)) +
                '<main class="toc"><h1>%s</h1><p class="sub">%s · 每关一条地址，可以先看要求再动手</p><ul>%s</ul></main>'
                '<footer><a href="../../m/lab-%s/">回站内练习</a></footer>' % (esc(name), esc(sub), "".join(rows), key))
        write(os.path.join(out_root, key, "index.html"), page("../../", "%s · 虚练台 · 灵度工坊" % name, body))
        cards.append((key, name, len(tasks)))
        for i, t in enumerate(tasks, 1):
            h = [top("../../../", "../", "虚练台", name, "%s · 第 %d / %d 关" % (t.get("t") or "", i, len(tasks))),
                 '<main><div class="no">%s · 第 %d / %d 关</div><h1>%s</h1>'
                 % (esc(name), i, len(tasks), esc(t.get("t") or ""))]
            if t.get("brief"):
                h.append("<h3>要做什么</h3><p>%s</p>" % inline(t["brief"]))
            if t.get("hint"):
                h.append("<h3>提示</h3><p>%s</p>" % inline(t["hint"]))
            if t.get("answer"):
                h.append('<details class="ans"><summary>参考命令</summary>'
                         '<div class="raw">%s</div></details>' % html.escape(t["answer"], quote=True))
            prev_a = ('<a rel="prev" href="../%d/">← 上一关</a>' % (i - 1)) if i > 1 else '<span class="off" aria-disabled="true">← 上一关</span>'
            next_a = ('<a rel="next" href="../%d/">下一关 →</a>' % (i + 1)) if i < len(tasks) else '<span class="off" aria-disabled="true">下一关 →</span>'
            h.append('<div class="nav">%s<span class="mid">%d / %d</span>%s</div>' % (prev_a, i, len(tasks), next_a))
            h.append('<div class="chips"><a href="../../../m/lab-%s/">进终端做这一关</a></div>' % key)
            h.append('<footer><a href="../">← 回%s关卡目录</a> · <a href="../../../">回灵度工坊</a></footer></main>' % esc(name))
            write(os.path.join(out_root, key, str(i), "index.html"),
                  page("../../../", "%s · %s · 灵度工坊" % (t.get("t") or "", name), "".join(h)))
            total += 1

    lst = "".join('<li><a href="%s/"><b>%s</b><span>%d 关</span></a></li>' % (k, esc(n), c) for k, n, c in cards)
    write(os.path.join(out_root, "index.html"),
          page("../", "虚练台 · 一关一址 · 灵度工坊",
               '<div class="top"><div class="top-in"><a class="back" href="../">主站</a>'
               '<div class="vt">虚练台 · 一关一址<small>%d 个子模式 · %d 关</small></div>'
               '<div class="tools"><button data-fs="-">A-</button><button data-fs="+">A+</button>'
               '<button data-theme-toggle>夜间</button></div></div></div>'
               '<pre id="asciiLab" style="margin:0;padding:12px 14px 2px;font:11px/1.04 ui-monospace,Menlo,monospace;'
               'color:#4FBF98;text-align:center;overflow:hidden;white-space:pre" aria-hidden="true"></pre>'
               '<main class="toc"><h1>虚练台</h1><p class="sub">每关一条地址，要求、提示、参考命令都在页里。</p>'
               '<ul>%s</ul></main><footer>共 %d 关。</footer>'
               '<script src="../ref/motion-kit.js"></script>'
               '<script>window.LDMotion&&LDMotion.ascii(document.getElementById("asciiLab"),{text:"VIRTUAL LAB",cols:30});</script>'
               % (len(cards), total, lst, total)))
    print("entity: 虚练 %d 个子模式 · %d 关页 -> docs/l/" % (len(cards), total))


def build_all(bybank=None, banks=None):
    setup_assets()
    if bybank is not None:
        build_questions(bybank, banks or {})
    build_syllabus()
    build_packs()
    build_vendors()
    build_labs()


if __name__ == "__main__":
    # 单独跑（不带题库）时，自己从构建产物里把题读回来
    bb = {}
    qdir = os.path.join(DOCS, "data", "q")
    if os.path.isdir(qdir):
        for fn in os.listdir(qdir):
            if not fn.endswith(".js"):
                continue
            s = io.open(os.path.join(qdir, fn), encoding="utf-8").read()
            i = s.find("=[")
            if i < 0:
                continue
            try:
                arr = json.loads(s[i + 1:].strip().rstrip(";"))
            except Exception:
                continue
            bb[fn[:-3]] = arr
    build_all(bb, {})
