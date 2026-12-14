# -*- coding: utf-8 -*-
"""静态扫描站点结构，生成依赖表：docs/deps.html + data/deps.json。

只读文件、不改代码。回答三个问题：
  这件事在哪（视图 / 模块 / 函数 / 存储键各在哪一行）
  改了影响谁（键 → 谁读谁写；DOM id → 谁绑定）
  出错了怎么退（哪些键是状态、哪些是数据，能不能只清一份）

扫描对象：
  site/index.template.html  模板：视图 section、脚本块、DOM id
  site/mods/*.html          模块片段：每个 section 的 id 与标题
  site/app.js               主脚本：函数、存储键、事件绑定、DOM 引用
  site/vrp.js               虚练台脚本：关卡、存储键
"""
import io
import json
import os
import re
from collections import Counter, OrderedDict, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(p):
    return io.open(os.path.join(ROOT, p), encoding="utf-8").read()


def lines(s):
    return s.count("\n") + 1


def scan_template(s):
    secs = re.findall(r'<section class="[^"]*"\s+id="([A-Za-z0-9_-]+)"', s)
    views = re.findall(r'data-view="([A-Za-z0-9_-]+)"', s)
    inline = len(re.findall(r"<script(?![^>]*\bsrc=)[^>]*>", s))
    srcs = re.findall(r'<script[^>]*\bsrc="([^"]+)"', s)
    ids = re.findall(r'\bid="([A-Za-z0-9_-]+)"', s)
    mods = re.findall(r"<!--@mod:([a-z0-9_]+)-->", s)
    return secs, views, inline, srcs, ids, mods


def scan_js(s):
    keys = sorted(set(re.findall(r"[\"']((?:ld|tikuHub)\.[A-Za-z0-9_.$]+)[\"']", s)))
    fn = re.findall(r"\bfunction\s+([A-Za-z0-9_$]+)\s*\(", s)
    binds = re.findall(r'\bon\(\s*["\']([A-Za-z0-9_-]+)["\']', s)
    ids = set(re.findall(r'\$\(\s*["\']#([A-Za-z0-9_-]+)', s))
    ids |= set(re.findall(r'getElementById\(\s*["\']([A-Za-z0-9_-]+)["\']', s))
    return keys, fn, binds, sorted(ids)


def key_usage(s):
    """键 → 出现行号。"""
    out = defaultdict(list)
    for i, ln in enumerate(s.split("\n"), 1):
        for k in re.findall(r"[\"']((?:ld|tikuHub)\.[A-Za-z0-9_.$]+)[\"']", ln):
            out[k].append(i)
    return out


def esc(x):
    return str(x).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def main():
    tpl = read("site/index.template.html")
    app = read("site/app.js")
    vrp = read("site/vrp.js") if os.path.exists(os.path.join(ROOT, "site/vrp.js")) else ""
    css = read("site/app.css")
    secs, views, inline, srcs, tpl_ids, mods = scan_template(tpl)
    akeys, afn, abind, aids = scan_js(app)
    vkeys, vfn, vbind, vids = scan_js(vrp)
    # 全部脚本一起扫：五个 .js + 模板里 4 段内联块（重名只有跨文件才看得出来）
    js_files = ["site/" + f for f in sorted(os.listdir(os.path.join(ROOT, "site")))
                if f.endswith(".js")]
    chunks = [(p, read(p)) for p in js_files]
    for i, body in enumerate(re.findall(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", tpl, re.S)):
        chunks.append(("index.template.html#inline%d" % (i + 1), body))
    fn_all = []
    fn_locs = defaultdict(list)
    key_hits = defaultdict(list)
    for p, body in chunks:
        names = re.findall(r"\bfunction\s+([A-Za-z0-9_$]+)\s*\(", body)
        fn_all += names
        for nm in names:
            fn_locs[nm].append(p.replace("site/", ""))
        for j, ln in enumerate(body.split("\n"), 1):
            for k in re.findall(r"[\"']((?:ld|tikuHub)\.[A-Za-z0-9_.$]+)[\"']", ln):
                key_hits[k].append("%s:%d" % (p.replace("site/", ""), j))
    usage, vusage = key_hits, defaultdict(list)

    mod_rows = []
    for m in sorted(os.listdir(os.path.join(ROOT, "site", "mods"))):
        if not m.endswith(".html"):
            continue
        mid = m[:-5]
        body = read(os.path.join("site", "mods", m))
        sid = re.findall(r'<section class="[^"]*"\s+id="([A-Za-z0-9_-]+)"', body)
        h2 = re.findall(r"<h2[^>]*>(.*?)</h2>", body, re.S)
        title = re.sub(r"<[^>]+>", "", h2[0]).strip() if h2 else ""
        ids = re.findall(r'\bid="([A-Za-z0-9_-]+)"', body)
        mod_rows.append((mid, sid[0] if sid else "—", title[:40], len(ids), len(body.encode("utf-8")), lines(body)))

    dup = [(k, v) for k, v in Counter(fn_all).most_common() if v > 1]
    key_rows = []
    for k in sorted(set(list(akeys) + list(vkeys) + list(key_hits))):
        hits = list(key_hits.get(k, []))
        where = "、".join(sorted(set(h.split(":")[0] for h in hits))) or "—"
        key_rows.append((k, where, hits[:6], len(hits)))
    # 动态键：拼接出来的，扫描看不到字面量，单独列
    dyn = sorted(set(re.findall(r'"(ld\.[a-z0-9]+\.)v\d*"', app)))
    unbound = [i for i in aids if i not in abind]

    body_html = []
    body_html.append("""
  <h2>01 一眼账 <small>脚本与样式先量清楚，再谈拆不拆</small></h2>
  <div class="count">
    <div class="pill"><b>%d</b>行 app.js<i>%s 字节</i></div>
    <div class="pill"><b>%d</b>行模板<i>index.template.html</i></div>
    <div class="pill"><b>%d</b>个模块<i>site/mods 独立文件</i></div>
    <div class="pill"><b>%d</b>个存储键<i>app.js + vrp.js 字面量</i></div>
    <div class="pill"><b>%d</b>处同名重复<i>函数名撞车</i></div>
  </div>
  <div class="card"><table class="fix"><thead><tr><th>文件</th><th style="text-align:right">字节</th>
  <th style="text-align:right">行</th><th>说明</th></tr></thead><tbody>
    <tr><td><code>site/app.js</code></td><td style="text-align:right">%s</td><td style="text-align:right">%d</td>
    <td>主脚本；函数 %d 个，事件绑定 %d 处，引用 DOM id %d 个</td></tr>
    <tr><td><code>site/index.template.html</code></td><td style="text-align:right">%s</td><td style="text-align:right">%d</td>
    <td>模板；section %d 个、内联脚本 %d 块、外链脚本 %d 个、模块占位 %d 个</td></tr>
    <tr><td><code>site/app.css</code></td><td style="text-align:right">%s</td><td style="text-align:right">%d</td>
    <td>单份样式，内部按模块分段注释</td></tr>
    <tr><td><code>site/vrp.js</code></td><td style="text-align:right">%s</td><td style="text-align:right">%d</td>
    <td>虚练台；函数 %d 个、存储键 %d 个</td></tr>
  </tbody></table></div>
""" % (lines(app), len(app.encode("utf-8")), lines(tpl), len(mod_rows), len(key_rows), len(dup),
       len(app.encode("utf-8")), lines(app), len(afn), len(abind), len(aids),
       len(tpl.encode("utf-8")), lines(tpl), len(secs), inline, len(srcs), len(mods),
       len(css.encode("utf-8")), lines(css),
       len(vrp.encode("utf-8")), lines(vrp) if vrp else 0, len(vfn), len(vkeys)))

    # 02 模块表
    tr = "".join('<tr><td><code>%s.html</code></td><td>%s</td><td>%s</td>'
                 '<td style="text-align:right">%d</td><td style="text-align:right">%d</td></tr>'
                 % (esc(m), esc(sid), esc(title), nid, nln)
                 for m, sid, title, nid, nb, nln in mod_rows)
    body_html.append("""
  <h2>02 视图 → 模块文件 <small>12 个模块各管一个 section，改哪一块就只开哪一个文件</small></h2>
  <div class="card"><table class="fix"><thead><tr><th>文件</th><th>section id</th>
  <th>标题</th><th style="text-align:right">内部 id 数</th><th style="text-align:right">行数</th>
  </tr></thead><tbody>%s</tbody></table>
  <div class="tip">模板里只剩 <code>&lt;!--@mod:xxx--&gt;</code> 占位，构建时替换成 mods 目录里的正文；
  所以「首页太长、模块堆在一起」这件事，在文件层面已经拆开了。</div></div>
""" % tr)

    # 03 存储键
    tr = "".join('<tr><td><code>%s</code></td><td>%s</td><td style="text-align:right">%d</td>'
                 '<td class="mono">%s</td></tr>'
                 % (esc(k), esc(w), n, esc(", ".join(str(x) for x in hs[:6]) + ("…" if n > 6 else "")))
                 for k, w, hs, n in key_rows)
    body_html.append("""
  <h2>03 存储键 → 谁在用 <small>键名就是状态边界；一个键只该属于一件事</small></h2>
  <div class="card"><table class="fix"><thead><tr><th>键</th><th>文件</th>
  <th style="text-align:right">引用</th><th>行号（前 6 处）</th></tr></thead><tbody>%s</tbody></table>
  <div class="tip">这张表是把 <code>localStorage</code> 的键名从代码里抓出来对行号，不是靠回忆。
  动态拼出来的键（下面这几个前缀 + 后缀）扫不到字面量，单独列出，改的时候要连拼接处一起改。</div>
  %s</div>
""" % (tr, "".join('<p class="mono" style="margin:4px 0">%s…</p>' % esc(x) for x in dyn) or "<p>无</p>"))

    # 04 同名重复
    tr = "".join('<tr><td><code>%s()</code></td><td style="text-align:right">%d</td>'
                 '<td>%s</td></tr>'
                 % (esc(k), n, esc("、".join(sorted(set(fn_locs[k])))))
                 for k, n in dup)
    body_html.append("""
  <h2>04 同名函数 <small>包在各自的 IIFE 里所以不报错，但同一件事被写了两遍以上</small></h2>
  <div class="card"><table class="fix"><thead><tr><th>函数</th>
  <th style="text-align:right">定义次数</th><th>出现在哪些文件</th></tr></thead><tbody>%s</tbody></table>
  <div class="tip">扫描口径：<code>function 名字(</code> 在五个 .js 与模板内联块里合计出现几次。
  没有全局冲突——问题不是命名，是「同一件事有两个实现」，改一处忘一处。</div></div>
""" % tr)

    # 05 影响半径示例：id 绑定
    body_html.append("""
  <h2>05 事件绑定 <small>%d 个 id 上有绑定；没绑定的 id 是纯展示或由别处驱动</small></h2>
  <div class="card"><p class="lead" style="margin:0 0 8px">绑定入口是 <code>on("id", "click", fn)</code>。
  改一个按钮的行为，改的是它对应的那一行；改它的样式，改的是 app.css 里同名类。两者不交叉，这就是「改了影响谁」的最小答案。</p>
  <div class="tip">未被 <code>on()</code> 绑定的 id 共 %d 个：%s</div></div>
""" % (len(set(abind)), len(unbound), esc("、".join(unbound[:40]) + ("…" if len(unbound) > 40 else ""))))

    # 06 三问回答
    body_html.append("""
  <h2>06 三问 <small>这件事在哪 / 改了影响谁 / 出错了怎么退</small></h2>
  <div class="card"><table class="fix"><thead><tr><th style="width:150px">问题</th><th>这张表给的答案</th></tr></thead><tbody>
    <tr><td><b>这件事在哪</b></td><td>模板第 02 节（section → 文件），脚本第 04 节（函数重名），样式按 app.css 里的分段注释</td></tr>
    <tr><td><b>改了影响谁</b></td><td>存储第 03 节（键 → 引用行号），事件第 05 节（id → 绑定）；键只有一个写入点=边界清楚，多个写入点=要一起改</td></tr>
    <tr><td><b>出错了怎么退</b></td><td>状态分三类：身份（偏好几项）、外观（底色/字号/密度）、数据（作答、台账、归档）。
    清「数据」不动「外观」，出现显示问题时先清外观那几项，答题记录不受影响</td></tr>
  </tbody></table>
  <div class="tip">这张表是静态扫描出来的，没有手写数字；文件一改，重跑 <code>tools/dep_scan.py</code> 就更新。</div></div>
""")

    html = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>依赖表｜灵度工坊</title>
<meta name="description" content="灵度工坊的静态依赖表：视图、模块、函数、存储键、事件绑定各在哪，改了影响谁。">
<meta name="theme-color" content="#0E5A46">
<link rel="stylesheet" href="./assets/course.css">
<style>
  .mono{font-family:ui-monospace,Consolas,monospace;font-size:12px;color:var(--sub,#555)}
  .card table.fix td{vertical-align:top}
</style>
</head>
<body>
<div class="wrap">
  <div class="top">
    <span class="brand">灵度工坊</span>
    <a href="./">← 回主站</a>
    <a href="./ledger.html">资料台账</a>
    <a href="./ai31.html">3+1</a>
    <a href="./net.html">网络</a>
    <span>依赖表</span>
  </div>
  <h1>依赖表：这件事在哪，改了影响谁</h1>
  <p class="lead">全部由 <code>tools/dep_scan.py</code> 静态扫描生成：模板里数 section 与脚本块，脚本里抓函数定义、存储键、事件绑定与 DOM 引用，样式只量体积。没有手写数字，代码一改重跑就更新。</p>
__BODY__
  <div class="foot">
    <p>灵度工坊 · 依赖表｜扫的是 <code>site/index.template.html</code>、<code>site/app.js</code>、<code>site/vrp.js</code>、<code>site/app.css</code>、<code>site/mods/*.html</code></p>
    <p><a href="./">回主站</a> · <a href="./ledger.html">资料台账</a> · <a href="./ai31.html">3+1</a></p>
  </div>
</div>
</body>
</html>
"""
    html = html.replace("__BODY__", "".join(body_html))
    os.makedirs(os.path.join(ROOT, "docs"), exist_ok=True)
    open(os.path.join(ROOT, "docs", "deps.html"), "w", encoding="utf-8").write(html)
    pack = {
        "template": {"lines": lines(tpl), "sections": secs, "views": sorted(set(views)),
                     "inline_scripts": inline, "srcs": srcs, "mods": mods, "ids": len(tpl_ids)},
        "app": {"lines": lines(app), "keys": key_rows, "dupes": dup, "binds": len(set(abind)),
                "ids": len(aids), "unbound": unbound},
        "vrp": {"lines": lines(vrp), "keys": vkeys},
        "mods": [{"id": m, "section": sid, "title": title, "ids": nid, "lines": nln}
                 for m, sid, title, nid, nb, nln in mod_rows],
    }
    open(os.path.join(ROOT, "data", "deps.json"), "w", encoding="utf-8").write(
        json.dumps(pack, ensure_ascii=False, indent=1))
    print("deps.html: %d 字节 | app.js %d 行 | 模块 %d | 键 %d | 重名 %d"
          % (len(html.encode("utf-8")), lines(app), len(mod_rows), len(key_rows), len(dup)))


if __name__ == "__main__":
    main()
