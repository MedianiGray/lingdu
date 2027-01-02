#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""JetRover 78 集拆成一集一址。

源：data/resources/xpan-raw/07-videos.md（逐集正文、模块正文、集表）
产出：
  docs/x/07/videos/index.html          目录（按组/模块，78 集全列，每集一条真地址）
  docs/x/07/videos/e/<id>/index.html   单集页（正文原样、上下集、回目录、回资料包）
用法：
  python3 -X utf8 tools/build_jetrover_eps.py --dump   # 只打印解析统计
  python3 -X utf8 tools/build_jetrover_eps.py          # 生成
"""
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "data", "resources", "xpan-raw", "07-videos.md")
OUT = os.path.join(ROOT, "docs", "x", "07", "videos")

EP = re.compile(r"^(\d{1,2}-\d{1,2}(?:-\d{1,2})?)(?!\d)")


def clean(s):
    s = s.strip()
    s = re.sub(r"\*\*(.+?)\*\*", r"\1", s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = s.replace("→", "→")
    return s


def parse():
    lines = open(SRC, encoding="utf-8").read().split("\n")
    eps = {}          # id -> dict
    order = []
    group = ""
    module = ""
    module_intro = {}  # module -> [lines]
    cur = None        # 正在收集正文的集
    cur_key = None
    mode = None       # 'ep' / 'module' / None

    def new_ep(eid, title):
        if eid in eps and title and eps[eid]["title"] and title != eps[eid]["title"] \
                and not title.startswith(eps[eid]["title"]) and not eps[eid]["title"].startswith(title):
            eid = eid + "b"          # 同编号是两个不同视频：拆成 b 条
        if eid not in eps:
            eps[eid] = {"id": eid, "title": title, "body": [], "fields": [],
                        "group": group, "module": module}
            order.append(eid)
        else:
            if title and len(title) > len(eps[eid]["title"] or ""):
                eps[eid]["title"] = title
        return eps[eid]

    i = 0
    while i < len(lines):
        raw = lines[i]
        line = raw.rstrip()
        if line.startswith("## "):
            group = line[3:].strip()
            module = ""
            cur = None; mode = None
            i += 1
            continue
        if line.startswith("### "):
            head = line[4:].strip()
            m = EP.match(head)
            if m:
                eid = m.group(1)
                title = head[len(eid):].strip()
                e = new_ep(eid, title)
                cur = e; cur_key = eid; mode = "ep"
                i += 1
                continue
            if head.startswith("模块"):
                module = head
                module_intro.setdefault(module, [])
                cur = None; mode = "module"
                # 模块段的标签（如「模块 2：底盘运动控制（6 集）」）里的集数不算正文
                i += 1
                continue
            cur = None; mode = None
            i += 1
            continue
        if line.startswith("|"):
            # 表格行：首格是集号 → 记为字段
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if cells and EP.match(cells[0]) and not set(cells[0]) <= set("-: "):
                eid = EP.match(cells[0]).group(1)
                second = cells[1] if len(cells) > 1 else ""
                keep = eid in eps and eps[eid]["title"]
                title = "" if keep else ("" if re.match(r"^\d+:\d+$", second) else second)
                e = new_ep(eid, title)
                e["fields"].append([c for c in cells if c])
            i += 1
            continue
        # 行内集（**2-1 IMU 校准**：…）
        s = line.strip()
        m = re.match(r"^(?:[-*]\s*)?\*\*(\d{1,2}-\d{1,2}(?:-\d{1,2})?)\s*(.+?)\*\*[:：]?\s*(.*)$", s)
        if m:
            eid, title, rest = m.group(1), m.group(2), m.group(3)
            e = new_ep(eid, title)
            if rest.strip():
                e["body"].append(rest.strip())
            cur = e; cur_key = eid; mode = "ep"
            i += 1
            continue
        if mode == "ep" and cur is not None:
            if s and not s.startswith("---"):
                cur["body"].append(s)
        elif mode == "module" and module:
            if s and not s.startswith("---"):
                module_intro[module].append(s)
        if s.startswith("---"):
            mode = None
            cur = None
        i += 1

    for e in eps.values():
        e["body"] = [b for b in e["body"] if b.strip() and b.strip() != "---"]
    drop = [k for k in order if "缺号" in (eps[k]["title"] or "")
            or any("分享里没有这一集" in b for b in eps[k]["body"])]
    for k in drop:
        order.remove(k)
        eps.pop(k, None)
    eps["_drop"] = drop
    return eps, order, module_intro


def dump(eps, order, module_intro):
    have_body = [k for k in order if eps[k]["body"]]
    have_field = [k for k in order if eps[k]["fields"]]
    print("解析到集数：%d" % len(order))
    print("有逐集正文：%d" % len(have_body), sorted(have_body))
    print("有表格字段：%d" % len(have_field))
    print("模块段：%d 个" % len(module_intro))
    for k in order[:6]:
        e = eps[k]
        print("  %-6s %-22s body=%d fields=%d  module=%s" %
              (k, e["title"][:20], len(e["body"]), len(e["fields"]), e["module"][:16]))
    missing = [k for k in order if not eps[k]["body"] and not eps[k]["fields"]]
    print("完全没有内容的集：", missing)


# ---------------------------------------------------------------- 渲染
import build_read_pages as R  # 共用 inline()：转义 + `code` + **粗体**


def ii(s):
    return R.inline(s)


def short(s):
    """把「第二组：ROS2 课程（65 集…）」缩成「第二组 · ROS2 课程」。"""
    if not s:
        return ""
    head = s.split("（")[0]
    if "：" in head:
        a, b = head.split("：", 1)
        return "%s · %s" % (a.strip(), b.strip())
    return head.strip()


def render_lines(lines):
    """把 md 行渲染成 HTML：表格 / 有序列表 / 无序列表 / 段落。"""
    out = []
    buf_table = []
    buf_list = []

    def flush_table():
        nonlocal buf_table
        if not buf_table:
            return
        rows = [r for r in buf_table if r.strip().startswith("|")]
        buf_table = []
        if not rows:
            return
        head = [c.strip() for c in rows[0].strip().strip("|").split("|")]
        out.append("<table><thead><tr>" + "".join("<th>%s</th>" % ii(c) for c in head) + "</tr></thead><tbody>")
        for r in rows[1:]:
            if set(r.replace("|", "").strip()) <= set("-: "):
                continue
            cs = [c.strip() for c in r.strip().strip("|").split("|")]
            cs += [""] * (len(head) - len(cs))
            out.append("<tr>" + "".join("<td>%s</td>" % ii(c) for c in cs[:len(head)]) + "</tr>")
        out.append("</tbody></table>")

    def flush_list():
        nonlocal buf_list
        if not buf_list:
            return
        tag = buf_list[0][0]
        items = buf_list
        buf_list = []
        out.append("<%s class=\"ldl\">" % tag + "".join("<li>%s</li>" % ii(t) for _, t in items) + "</%s>" % tag)

    for raw in lines:
        line = raw.rstrip()
        if not line.strip():
            flush_table(); flush_list()
            continue
        if line.strip().startswith("|"):
            flush_list(); buf_table.append(line)
            continue
        if line.strip().startswith("---"):
            flush_table(); flush_list()
            continue
        m = re.match(r"^(#{1,4})\s+(.*)$", line.strip())
        if m:
            flush_table(); flush_list()
            lv = min(4, len(m.group(1)) + 2)
            out.append("<h%d>%s</h%d>" % (lv, ii(m.group(2)), lv))
            continue
        m = re.match(r"^\s*([-*])\s+(.*)$", line)
        if m:
            flush_table()
            if buf_list and buf_list[0][0] != "ul":
                flush_list()
            buf_list.append(("ul", m.group(2)))
            continue
        m = re.match(r"^\s*\d+\.\s+(.*)$", line)
        if m:
            flush_table()
            if buf_list and buf_list[0][0] != "ol":
                flush_list()
            buf_list.append(("ol", m.group(1)))
            continue
        flush_table(); flush_list()
        st = line.strip()
        if st.startswith(">"):
            st = st.lstrip(">").strip()
            out.append("<blockquote class=\"q\">%s</blockquote>" % ii(st))
            continue
        out.append("<p>%s</p>" % ii(st))
    flush_table(); flush_list()
    return "\n".join(out)


def sections():
    """按 '## ' 切段，返回 [(标题, 行列表)]。"""
    data = open(SRC, encoding="utf-8").read().split("\n")
    out = []
    cur = None
    for ln in data:
        if ln.startswith("## "):
            if cur:
                out.append(cur)
            cur = (ln[3:].strip(), [])
            continue
        if cur:
            cur[1].append(ln)
    if cur:
        out.append(cur)
    return out


EP_CSS = """<style id="epcss">
main{max-width:760px;margin:0 auto;padding:24px 16px 90px}
.crumb{font-size:12px;color:var(--dim);margin-bottom:14px}
.crumb a{color:var(--accent)}
.chips{display:flex;flex-wrap:wrap;gap:6px;margin:.6em 0 1em}
.chip{font-size:12px;padding:2px 9px;border:1px solid var(--line);border-radius:999px;color:var(--dim);background:var(--card)}
.chip b{color:var(--fg);font-weight:600}
.kv{display:flex;gap:10px;font-size:13px;color:var(--dim);margin:.4em 0}
.kv b{color:var(--fg)}
.note{border-left:3px solid var(--accent);background:color-mix(in srgb,var(--accent) 6%,transparent);
  padding:8px 12px;border-radius:0 8px 8px 0;font-size:.94em;margin:1em 0}
ul.ldl,ol.ldl{padding-left:1.25em;margin:.7em 0}
ul.ldl li,ol.ldl li{margin:.45em 0}
.pager{display:flex;gap:8px;margin:2.4em 0 0;padding-top:1em;border-top:1px solid var(--line)}
.pager a{flex:1;padding:10px 12px;border:1px solid var(--line);border-radius:10px;background:var(--card);
  font-size:13px;line-height:1.4;transition:transform .18s,border-color .18s,box-shadow .18s}
.pager a:hover{border-color:var(--accent);transform:translateY(-2px);box-shadow:0 6px 18px rgba(21,25,28,.08)}
.pager a small{display:block;color:var(--dim);font-size:11px}
.pager a.mid{flex:0 0 84px;text-align:center}
details.mod{margin:1.6em 0 0;border:1px solid var(--line);border-radius:10px;background:var(--card)}
details.mod summary{cursor:pointer;padding:10px 12px;font-size:13px;font-weight:600;color:var(--accent)}
details.mod .in{padding:0 12px 12px;font-size:.95em}
.toc-head{font-size:13px;color:var(--dim);margin:1.8em 0 .6em;padding-left:9px;border-left:3px solid var(--accent)}
.ep-row{display:flex;align-items:baseline;gap:9px;padding:9px 10px;border:1px solid var(--line);
  border-radius:9px;background:var(--card);margin:6px 0;transition:transform .16s,border-color .16s}
.ep-row:hover{border-color:var(--accent);transform:translateX(2px)}
.ep-row .no2{font-family:ui-monospace,Consolas,monospace;font-size:12px;color:var(--accent);min-width:44px}
.ep-row .t{flex:1;min-width:0}
.ep-row .t b{font-weight:600;font-size:14px}
.ep-row .t span{display:block;font-size:12px;color:var(--dim);margin-top:1px;
  overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.ep-row .d{font-size:12px;color:var(--dim);font-variant-numeric:tabular-nums}
blockquote.q{margin:.7em 0;padding:2px 0 2px 12px;border-left:3px solid var(--line);color:var(--dim)}
pre.raw{white-space:pre-wrap;overflow-wrap:anywhere;font-size:12px;line-height:1.55;margin:0}
</style>"""


def head(title, desc, up):
    return ('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>%s</title><meta name="description" content="%s">'
            '<meta name="theme-color" content="#FCFCFA">'
            '<link rel="stylesheet" href="%sq/ld.css">' % (html.escape(title), html.escape(desc), up)
            + '<style id="ent-table">table td:first-child,table th:first-child{white-space:nowrap}'
              'table td:first-child{color:var(--dim)}code{overflow-wrap:anywhere}</style>'
            + EP_CSS + '</head><body>')


def tail(up):
    return ('<script src="%sq/ld.js"></script>'
            '<script defer src="%sassets/motion.js"></script>'
            '<script defer src="%sassets/corner.js"></script>'
            '</body></html>' % (up, up, up))


def write(path, s):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(s)


def build():
    eps, order, module_intro = parse()
    secs = sections()
    idx = order[:]
    n = len(idx)

    # 清掉已经不存在的集目录（重跑后不留孤儿）
    epdir = os.path.join(OUT, "e")
    if os.path.isdir(epdir):
        import shutil as _sh
        for d in sorted(os.listdir(epdir)):
            if d not in eps:
                _sh.rmtree(os.path.join(epdir, d), ignore_errors=True)
                print("清掉过期集目录", d)

    # ---- 单集页
    for k, eid in enumerate(idx):
        e = eps[eid]
        up = "../../../../../"
        title = "%s %s" % (eid, e["title"] or "（无标题）")
        desc = "%s · JetRover 78 集逐集解析" % title
        pos = "第 %d/%d 集" % (k + 1, n) + ((" · " + e["group"]) if e["group"] else "")
        parts = [head(title + " · JetRover 78 集 · 灵度工坊", desc, up)]
        parts.append('<div class="top"><div class="top-in"><a class="back" href="../../">目录</a>'
                     '<div class="vt">JetRover 78 集<small>%s</small></div>'
                     '<div class="tools"><button data-fs="-">A-</button><button data-fs="+">A+</button>'
                     '<button data-theme-toggle>夜间</button></div></div></div>' % html.escape(pos))
        parts.append("<main>")
        parts.append('<div class="crumb"><a href="../../../../../">灵度工坊</a> · '
                     '<a href="../../../../">云盘</a> · '
                     '<a href="../../../">JetRover</a> · <a href="../../">78 集</a> · %s</div>' % html.escape(eid))
        parts.append("<h1>%s</h1>" % ii(title))

        chips = ['<span class="chip"><b>%s</b></span>' % html.escape(eid)]
        if e["group"]:
            chips.append('<span class="chip">%s</span>' % ii(short(e["group"])))
        if e["module"]:
            chips.append('<span class="chip">%s</span>' % ii(short(e["module"])))
        fields = e["fields"][0] if e["fields"] else []
        seen_dur = 0
        for f in fields[1:]:
            if not f:
                continue
            if re.match(r"^\d+:\d+(\.\d+)?$", f):
                seen_dur += 1
                lab = "时长" if seen_dur == 1 else "字幕截至"
                chips.append('<span class="chip">%s <b>%s</b></span>' % (lab, html.escape(f)))
            else:
                chips.append('<span class="chip">%s</span>' % ii(f))
        parts.append('<div class="chips">' + "".join(chips) + "</div>")

        body_html = render_lines(e["body"])
        if not body_html.strip() and len(fields) >= 3:
            kv = "、".join("%s：%s" % (fields[1], f) for f in fields[2:] if f)
            body_html = "<p>%s。</p>" % ii(kv)
        if body_html.strip():
            parts.append(body_html)
        else:
            parts.append('<div class="note">这一集的字幕只有开场与收尾的客套话，讲师操作时没讲话；'
                         '能确定的只有集名与前后关系，具体拖拽/摆放细节要看画面。</div>')

        if e["module"] and module_intro.get(e["module"]):
            intro = [x for x in module_intro[e["module"]] if x.strip() and not x.strip().startswith("|")]
            if intro:
                parts.append('<details class="mod"><summary>这一模块在讲什么（%s）</summary><div class="in">%s</div></details>'
                             % (html.escape(short(e["module"])), render_lines(intro)))

        prev_id = idx[k - 1] if k > 0 else None
        next_id = idx[k + 1] if k + 1 < n else None
        pg = ['<div class="pager">']
        pg.append('<a href="../%s/">← 上一集<small>%s %s</small></a>' % (prev_id, prev_id, eps[prev_id]["title"])
                  if prev_id else '<a href="../../">← 回目录<small>%d 集全表</small></a>' % n)
        pg.append('<a class="mid" href="../../">目录<small>%d 集</small></a>' % n)
        pg.append('<a href="../%s/" style="text-align:right">下一集 →<small>%s %s</small></a>' % (next_id, next_id, eps[next_id]["title"])
                  if next_id else '<a class="mid" href="../../../" style="text-align:right">资料包</a>')
        pg.append("</div>")
        parts.append("".join(pg))
        parts.append("</main>")
        parts.append(tail(up))
        write(os.path.join(OUT, "e", eid, "index.html"), "\n".join(parts))

    # ---- 目录页
    up = "../../../"
    parts = [head("JetRover 78 集 · 一集一址 · 灵度工坊",
                  "JetRover 三合一 ROS 智能车（Orin Nano 2025）78 集逐集解析，每集一条独立地址。", up)]
    parts.append('<div class="top"><div class="top-in"><a class="back" href="../">资料包</a>'
                 '<div class="vt">JetRover 78 集<small>一集一址 · 快用指南 13 + ROS2 课程 65</small></div>'
                 '<div class="tools"><button data-fs="-">A-</button><button data-fs="+">A+</button>'
                 '<button data-theme-toggle>夜间</button></div></div></div>')
    parts.append("<main>")
    parts.append('<div class="crumb"><a href="../../../">灵度工坊</a> · <a href="../../">云盘</a> · '
                 '<a href="../">JetRover</a> · 78 集</div>')
    parts.append("<h1>JetRover 78 集 · 一集一址</h1>")
    parts.append('<p class="note">视频本体没落盘（3674.2 MB，0 集）；这里存的是每集的全片字幕解析。'
                 '点任意一集进独立页，可单独分享，页面底部有上一集/下一集。</p>')

    # 集列表在最前：先能点，再看口径（大表收进折叠，别挡路）
    cur_group = None
    for eid in idx:
        e = eps[eid]
        if e["group"] != cur_group:
            cur_group = e["group"]
            parts.append('<div class="toc-head">%s</div>' % ii(short(cur_group)))
        fields = e["fields"][0] if e["fields"] else []
        sub = ""
        dur = ""
        for f in fields[1:]:
            if re.match(r"^\d+:\d+(\.\d+)?$", f) and not dur:
                dur = f
            elif not sub:
                sub = f
        parts.append('<a class="ep-row" href="e/%s/"><span class="no2">%s</span>'
                     '<span class="t"><b>%s</b><span>%s</span></span><span class="d">%s</span></a>'
                     % (eid, html.escape(eid), ii(e["title"] or ""), ii(sub), html.escape(dur)))

    # 取材口径与全课程对照：原文照录，但收进折叠
    for h, lines in secs:
        if "处理事实" in h:
            parts.append('<details class="mod"><summary>处理事实：这一份解析是怎么来的（原文照录）</summary>'
                         '<div class="in">%s</div></details>' % render_lines(lines))
            break
    for h, lines in secs:
        if "全课程对照" in h:
            parts.append('<details class="mod"><summary>78 集怎么排成一条路（原文照录）</summary>'
                         '<div class="in">%s</div></details>' % render_lines(lines))
            break
    parts.append('<p class="note">分析原文整份也在站上：<a href="raw/">78 集解析原文（逐行照录，可下载 .md）</a>。</p>')
    parts.append("</main>")
    parts.append(tail(up))
    write(os.path.join(OUT, "index.html"), "\n".join(parts))
    # ---- 原文页（整份 md 照录 + 可下载）
    raw_lines = open(SRC, encoding="utf-8").read().split("\n")
    up = "../../../../"
    rp = [head("78 集解析原文 · 灵度工坊",
               "JetRover 78 集逐集解析的分析原文，逐行照录，未改写。", up)]
    rp.append('<div class="top"><div class="top-in"><a class="back" href="../">78 集</a>'
              '<div class="vt">分析原文<small>共 %d 行 · 逐行照录</small></div>'
              '<div class="tools"><button data-fs="-">A-</button><button data-fs="+">A+</button>'
              '<button data-theme-toggle>夜间</button></div></div></div>' % len(raw_lines))
    rp.append("<main>")
    rp.append('<div class="crumb"><a href="../../../../">灵度工坊</a> · <a href="../../../">云盘</a> · '
              '<a href="../../">JetRover</a> · <a href="../">78 集</a> · 原文</div>')
    rp.append("<h1>78 集解析原文</h1>")
    rp.append('<p class="note">这是整份分析原文，未删未改；下面按原文排版展开，'
              '需要原始文件可下载 <a href="07-videos.md" download>.md</a>。</p>')
    rp.append(render_lines(raw_lines))
    rp.append('<details class="mod"><summary>逐行原始文本（未排版，便于核对）</summary>'
              '<div class="in"><pre class="raw">%s</pre></div></details>'
              % html.escape(open(SRC, encoding="utf-8").read()))
    rp.append('<div class="pager"><a href="../">← 回 78 集目录<small>一集一址</small></a>'
              '<a class="mid" href="07-videos.md" download>下载 .md</a></div>')
    rp.append("</main>")
    rp.append(tail(up))
    write(os.path.join(OUT, "raw", "index.html"), "\n".join(rp))
    write(os.path.join(OUT, "raw", "07-videos.md"), open(SRC, encoding="utf-8").read())

    print("生成 %d 个单集页 + 目录页；每集正文：有正文 %d 集 / 只有集表 %d 集" %
          (n, len([1 for k in idx if eps[k]["body"]]), len([1 for k in idx if not eps[k]["body"]])))


if __name__ == "__main__":
    eps, order, module_intro = parse()
    if "--dump" in sys.argv:
        dump(eps, order, module_intro)
    else:
        build()
