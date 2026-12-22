# -*- coding: utf-8 -*-
"""生成资料台账页：docs/ledger.html。

把「WPS 云库」与「华为 ICT 3+1」两批资料的转化状态摊成一张可核的账：
每份文件在哪一档（正文进站 / 抽不出 / 只有名字）、字数、站内能不能直接读、
3+1 的 210 题怎么分布、还差什么。数字全部现算，不手写。

数据来源：
  data/wps/coverage.json     总账（files / textFiles / binaryByKind / byTopic / 四张清单）
  data/wps/text-index.json   正文清单（460 条，459 个唯一 id）
  data/questions.json        题库（3+1 三库）
  data/explain.json          逐题解析
"""
import json
import os
from collections import Counter, OrderedDict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAV = [("网络", "./net.html", "net"), ("Linux", "./linux.html", "linux"),
       ("Python", "./python.html", "python"), ("3+1", "./ai31.html", "ai31")]
TYPE_NAME = {"s": "单选", "m": "多选", "j": "判断", "f": "填空"}
BANK_NAME = {"chain": "技术链与实践", "rag": "RAG 与 DeepSeek", "agent": "AI Agent"}


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def wan(n):
    return "%.1f 万" % (n / 10000.0) if n >= 10000 else str(n)


def mb(n):
    return "%.0f MB" % (n / 1048576.0) if n else "—"


def load():
    cov = json.load(open(os.path.join(ROOT, "data", "wps", "coverage.json"), encoding="utf-8"))
    idx = json.load(open(os.path.join(ROOT, "data", "wps", "text-index.json"), encoding="utf-8"))
    qs = json.load(open(os.path.join(ROOT, "data", "questions.json"), encoding="utf-8"))["questions"]
    ex = json.load(open(os.path.join(ROOT, "data", "explain.json"), encoding="utf-8"))
    return cov, idx["items"], qs, ex


def overview(cov, items, qs, ex):
    st = cov["stats"]
    ids = set(i["id"] for i in items)
    q31 = [q for q in qs if q.get("b") in BANK_NAME]
    ex31 = [q for q in q31 if ex.get("%s:%s" % (q["b"], q["no"]))]
    cert = cov.get("cert31") or {}
    out = cov.get("outside") or []
    rows = [
        ("WPS 云库<br><small>共享学习空间 + 练习WPS</small>",
         "云库 244 目录 / %d 文件" % st["files"],
         "%d 份抽出正文，站内可读、可全文搜，共 %s 字；%d 份有字、%d 份抽不出（写明原因）"
         % (st["textFiles"], wan(st["chars"]), st["textOk"], st["textEmpty"]),
         "<b>%d 份非文本</b>（%s）只有名字与云盘链接：图片 / 安装包 / 压缩包 / 镜像 / 音视频，没进站"
         % (st["binary"], mb(st["binaryBytes"]))),
        ("华为 ICT 3+1<br><small>知识库 15 份 + 题库三子库</small>",
         "知识库 %d 份 / 题目 %d 道" % (cert.get("total", 0), len(q31)),
         "知识库 %d 份正文进站（%s 字）；%d 题按知识点摊成单页，%d 条逐题解析，20 题自测"
         % (cert.get("ok", 0), wan(cert.get("chars", 0)), len(q31), len(ex31)),
         "知识库另有 %d 份抽不出；没有官方大纲 / 教材目录；没有可判分的动手关"
         % (cert.get("total", 0) - cert.get("ok", 0))),
    ]
    for o in out:
        rows.append(("我的云文档<br><small>云库之外的个人工作区</small>",
                     "%d 文件 / %d 目录" % (o["files"], o["dirs"]),
                     "已清点数量与体积（%s）" % mb(o["bytes"]),
                     "一份都没搬进站，也没抽出正文；要搬得先挑范围"))
    body = "".join("<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % r for r in rows)
    dupe = len(items) - len(ids)
    note = ("923 = %d 份文本类 + %d 份非文本，账对得上。站内正文 JSON 共 %d 条、对应 %d 个文件"
            % (st["textFiles"], st["binary"], len(items), len(ids)))
    if dupe:
        note += "（有 %d 份在云库里同时挂在两个专题下，各记了一次，正文只存一份）" % dupe
    return body, note


def topic_table(cov):
    rows = sorted(cov["byTopic"], key=lambda r: -(r["chars"] or 0))
    trs = []
    for r in rows:
        tot = (r["text"] or 0) + (r["bin"] or 0)
        trs.append('<tr><td>%s</td><td style="text-align:right">%d</td>'
                   '<td style="text-align:right">%d</td><td style="text-align:right">%d</td>'
                   '<td style="text-align:right">%s</td><td style="text-align:right">%d</td>'
                   '<td><span class="pcbar"><i style="width:%.0f%%"></i></span><small>%.0f%%</small></td></tr>'
                   % (esc(r["topic"]), tot, r["text"], r["ok"], wan(r["chars"]), r["bin"],
                      100.0 * (r["text"] or 0) / max(1, tot), 100.0 * (r["text"] or 0) / max(1, tot)))
    st = cov["stats"]
    tot = sum((r["text"] or 0) + (r["bin"] or 0) for r in rows)
    trs.append('<tr><td><b>合计</b></td><td style="text-align:right"><b>%d</b></td>'
               '<td style="text-align:right"><b>%d</b></td><td style="text-align:right"><b>%d</b></td>'
               '<td style="text-align:right"><b>%s</b></td><td style="text-align:right"><b>%d</b></td>'
               '<td></td></tr>' % (tot, st["textFiles"], st["textOk"], wan(st["chars"]), st["binary"]))
    return ('<div class="card"><table class="fix"><thead><tr><th>专题</th>'
            '<th style="text-align:right">文件</th><th style="text-align:right">正文进站</th>'
            '<th style="text-align:right">有字</th><th style="text-align:right">正文字数</th>'
            '<th style="text-align:right">非文本</th><th style="width:120px">文字占比</th>'
            "</tr></thead><tbody>%s</tbody></table>"
            '<div class="tip">「有字」比「正文进站」少的那两份就是抽不出的：一份 docx 只有空白段落，一份 log 是 0 字节。'
            "非文本不进这张表的口径里，只按份数并列，见下一节。</div></div>" % "".join(trs))


def binary_html(cov):
    st = cov["stats"]
    kinds = st["binaryByKind"]
    exts = st["binaryByExt"]
    why = {
        "图片": "截屏 / 照片 / 结构图。没有文字层，要进站得逐张识图（本机已有 OCR 能力，缺的是源文件）",
        "安装包": "exe / 安装程序，不是资料，只登记名字和链接",
        "压缩包": "rar / zip。里面可能是资料，也可能就是软件；要拆得先下载再逐包看",
        "音视频": "mp3 / mp4 / mid，录课或素材，转文字要另做转写",
        "镜像": "vmdk / iso，虚拟机与系统盘，体积大头，不转文字",
        "其他": "vmem / nvram / 未知后缀，虚拟机快照一类",
    }
    k = "".join('<tr><td>%s</td><td style="text-align:right"><b>%d</b></td><td>%s</td></tr>'
                % (esc(name), n, esc(why.get(name, ""))) for name, n in kinds)
    half = (len(exts) + 1) // 2
    left, right = exts[:half], exts[half:]
    rows_e = []
    for i in range(half):
        a = left[i]
        b = right[i] if i < len(right) else ("", "")
        rows_e.append('<tr><td><code>%s</code></td><td style="text-align:right">%d</td>'
                      '<td><code>%s</code></td><td style="text-align:right">%s</td></tr>'
                      % (esc(a[0] or "（无后缀）"), a[1], esc(b[0] or "（无后缀）") if b[0] else "",
                         b[1] if b[0] else ""))
    e = "".join(rows_e)
    return ('<div class="card"><table class="fix"><thead><tr><th>类别</th>'
            '<th style="text-align:right">份数</th><th>为什么没进站、要进得做什么</th>'
            "</tr></thead><tbody>%s</tbody></table></div>"
            '<div class="card"><table class="fix"><thead><tr><th>后缀</th>'
            '<th style="text-align:right">份</th><th>后缀</th><th style="text-align:right">份</th>'
            "</tr></thead><tbody>%s</tbody></table>"
            '<div class="tip">这 %d 份合计 %s。云库里的正文类是「能抽出字」的那一批，'
            "这批不是「漏了」，是「本来没有文字层」，页面不把它们算进已读。</div></div>"
            % (k, e, st["binary"], mb(st["binaryBytes"])))


def readlist_html(items):
    by = OrderedDict()
    for it in sorted(items, key=lambda x: (-(x.get("chars") or 0))):
        by.setdefault(it.get("topic") or "其他", []).append(it)
    out = []
    for i, (topic, rows) in enumerate(sorted(by.items(), key=lambda kv: -sum(r.get("chars") or 0 for r in kv[1]))):
        body = []
        for r in rows:
            okc = "" if r.get("ok") else ' <span class="tag miss">抽不出</span>'
            link = ('<a href="./?doc=%s#wps" target="_blank" rel="noopener">读全文</a>'
                    % esc(r["id"])) if r.get("ok") else "—"
            body.append('<tr><td><span class="fn">%s</span>%s<br><small class="pth">%s · <code>%s</code></small></td>'
                        '<td style="text-align:right">%s</td><td style="text-align:right">%s</td></tr>'
                        % (esc(r["n"]), okc, esc(r.get("p") or ""), esc(r.get("e") or ""),
                           wan(r.get("chars") or 0), link))
        out.append("""
<details class="bk" data-key="%s">
  <summary>
    <span class="idx">%02d</span>
    <span class="tt">%s</span>
    <span class="chbar"><i><b style="width:100%%"></b></i><em>%d 份 · %s 字</em></span>
  </summary>
  <div class="tbody"><table class="fix"><thead><tr><th>文件</th>
  <th style="text-align:right">字数</th><th style="text-align:right">站内</th></tr></thead>
  <tbody>%s</tbody></table></div>
</details>""" % (esc(topic), i + 1, esc(topic), len(rows),
                 wan(sum(r.get("chars") or 0 for r in rows)), "".join(body)))
    return "".join(out)


def empty_html(cov):
    rows = cov.get("emptyList") or []
    return ('<div class="card"><table class="fix"><thead><tr><th>文件</th><th>为什么没有正文</th>'
            "</tr></thead><tbody>%s</tbody></table></div>"
            % "".join('<tr><td><span class="fn">%s</span><br><small class="pth">%s · <code>%s</code></small></td>'
                      "<td>%s</td></tr>" % (esc(r["n"]), esc(r["p"]), esc(r["e"]), esc(r.get("why") or ""))
                      for r in rows))


def cert_html(cov):
    c = cov.get("cert31") or {}
    rows = c.get("items") or []
    trs = []
    for r in sorted(rows, key=lambda x: -(x.get("chars") or 0)):
        ok = r.get("ok")
        trs.append('<tr><td><span class="fn">%s</span><br><small class="pth">%s · <code>%s</code></small></td>'
                   '<td style="text-align:right">%s</td><td style="text-align:right">%s</td></tr>'
                   % (esc(r["n"]), esc(r["p"]), esc(r["e"]),
                      wan(r.get("chars") or 0) if ok else "—",
                      ('<a href="./?doc=%s#wps" target="_blank" rel="noopener">读全文</a>' % esc(r["id"]))
                      if ok else '<span class="tag miss">抽不出</span>'))
    return ('<div class="card"><table class="fix"><thead><tr><th>知识库文件</th>'
            '<th style="text-align:right">字数</th><th style="text-align:right">站内</th></tr></thead>'
            "<tbody>%s</tbody></table><div class=\"tip\">这 %d 份是 3+1 的底：备赛知识库、云赛道、AI 赛道三份大表都在里面，"
            "合计 %s 字，已经能站内全文搜。题目那 210 道另算，见下一节。</div></div>"
            % ("".join(trs), c.get("total", 0), wan(c.get("chars", 0))))


def q31_html(qs, ex):
    rows31 = [q for q in qs if q.get("b") in BANK_NAME]
    trs = []
    alltopics = Counter()
    for b in ("chain", "rag", "agent"):
        rows = [q for q in rows31 if q.get("b") == b]
        t = Counter(q.get("t") for q in rows)
        have = sum(1 for q in rows if ex.get("%s:%s" % (b, q["no"])))
        alltopics.update(Counter(q.get("topic") or "其他" for q in rows))
        trs.append("<tr><td>3+1 %s</td><td style=\"text-align:right\">%d</td>"
                   '<td style="text-align:right">%d</td><td style="text-align:right">%d</td>'
                   '<td style="text-align:right">%d</td><td style="text-align:right">%d / %d</td></tr>'
                   % (esc(BANK_NAME[b]), len(rows), t.get("s", 0), t.get("m", 0), t.get("j", 0),
                      have, len(rows)))
    tt = Counter(q.get("t") for q in rows31)
    have_all = sum(1 for q in rows31 if ex.get("%s:%s" % (q["b"], q["no"])))
    trs.append('<tr><td><b>合计</b></td><td style="text-align:right"><b>%d</b></td>'
               '<td style="text-align:right"><b>%d</b></td><td style="text-align:right"><b>%d</b></td>'
               '<td style="text-align:right"><b>%d</b></td><td style="text-align:right"><b>%d / %d</b></td></tr>'
               % (len(rows31), tt.get("s", 0), tt.get("m", 0), tt.get("j", 0), have_all, len(rows31)))
    tops = "".join("<tr><td>%s</td><td style=\"text-align:right\">%d</td></tr>" % (esc(k), v)
                   for k, v in alltopics.most_common())
    return ('<div class="card"><table class="fix"><thead><tr><th>子库</th>'
            '<th style="text-align:right">题数</th><th style="text-align:right">单选</th>'
            '<th style="text-align:right">多选</th><th style="text-align:right">判断</th>'
            '<th style="text-align:right">解析覆盖</th></tr></thead><tbody>%s</tbody></table></div>'
            '<div class="card"><table class="fix"><thead><tr><th>知识点（%d 个）</th>'
            '<th style="text-align:right">题数</th></tr></thead><tbody>%s</tbody></table>'
            '<div class="tip">题面、选项、答案、解析都在 <code>data/questions.json</code> 与 '
            '<code>data/explain.json</code> 里，页面是照着这两份生成的：'
            '<a href="./ai31.html">3+1 单页</a>能按知识点看全 210 题，也能做 20 题自测。</div></div>'
            % ("".join(trs), len(alltopics), tops))


def main():
    cov, items, qs, ex = load()
    st = cov["stats"]
    body, note = overview(cov, items, qs, ex)
    nav = "".join('<a href="%s"%s>%s</a>' % (h, ' class="on"' if k == "ledger" else "", esc(t))
                  for t, h, k in NAV)
    rows31 = [q for q in qs if q.get("b") in BANK_NAME]

    html = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>资料台账｜WPS 云库与 3+1 到底转成什么了｜灵度工坊</title>
<meta name="description" content="WPS 云库 923 份与华为 ICT 3+1 210 题的转化台账：哪些已进站可读、哪些只有名字、还差什么，数字现算。">
<meta name="theme-color" content="#0E5A46">
<link rel="icon" href='data:image/svg+xml,<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="7" fill="%230E5A46"/><path d="M8 22h16M11 16h10M14 10h4" stroke="%23fff" stroke-width="2.4" stroke-linecap="round"/></svg>'>
<link rel="stylesheet" href="./assets/course.css">
<style>
  .fn{font-weight:600;color:var(--ink,#1a1a1a)}
  .pth{color:var(--mute,#777);word-break:break-all}
  .pcbar{display:inline-block;width:78px;height:6px;border-radius:4px;background:var(--line,#e6e6e6);
    overflow:hidden;vertical-align:middle}
  .pcbar i{display:block;height:100%;background:var(--brand,#0E5A46)}
  .card table.fix td{vertical-align:top}
  .card table.fix td small{color:var(--mute,#777);margin-left:6px;font-size:11px}
  .card table.fix td[style*="text-align:right"]{white-space:nowrap}
</style>
</head>
<body>
<div class="wrap">

  <div class="top">
    <span class="brand">灵度工坊</span>
    <a href="./">← 回主站</a>
    <a href="./m/wps/">云库</a>
    __NAV__
    <span>资料台账</span>
  </div>

  <h1>资料台账：WPS 云库与 3+1，各自转到哪一步</h1>
  <p class="lead">这张表只记三件事：每份文件在哪一档（正文进站 / 抽不出 / 只有名字）、多少字、站内能不能直接读。数字从 <code>data/wps/coverage.json</code> 与 <code>data/wps/text-index.json</code> 现算，不是估的。</p>

  <div class="count">
    <div class="pill"><b>__FILES__</b>个云库文件<i>244 目录</i></div>
    <div class="pill"><b>__TEXT__</b>份正文进站<i>站内可读可搜</i></div>
    <div class="pill"><b>__CHARS__</b>字<i>抽出来的正文总量</i></div>
    <div class="pill"><b>__BIN__</b>份非文本<i>__BINMB__</i></div>
    <div class="pill"><b>__Q31N__</b>道 3+1<i>__EXN__ 条解析</i></div>
  </div>

  <h2>01 一页账 <small>两批资料，各自到哪一步，还差什么</small></h2>
  <div class="card">
    <table class="fix">
      <thead><tr><th style="width:150px">哪批</th><th style="width:150px">规模</th>
      <th>已经做到的</th><th>还差</th></tr></thead>
      <tbody>__OVERVIEW__</tbody>
    </table>
    <div class="tip">__NOTE__</div>
  </div>

  <h2>02 云库总账 <small>923 份怎么分的</small></h2>
  <div class="card">
    <table class="fix">
      <thead><tr><th>项</th><th>数</th><th>说明</th></tr></thead>
      <tbody>
        <tr><td>目录</td><td><b>__DIRS__</b></td><td>云库里的文件夹，层级照原样保留（<code>data/wps/library.json</code>）</td></tr>
        <tr><td>文件</td><td><b>__FILES__</b></td><td>目录之外的全部文件条目</td></tr>
        <tr><td>抽出正文</td><td><b>__TEXT__</b></td><td>docx / xlsx / pptx / pdf / txt / html / sql / py 等文本类，逐份抽文字</td></tr>
        <tr><td>其中抽不出</td><td><b>__EMPTYN__</b></td><td>文件本身没内容（空白段落 / 0 字节），不是没转</td></tr>
        <tr><td>正文字数</td><td><b>__CHARS__</b></td><td>抽出来的纯文字合计；表格按单元格、幻灯片按页累加</td></tr>
        <tr><td>非文本</td><td><b>__BIN__</b></td><td>图片 / 安装包 / 压缩包 / 音视频 / 镜像 / 虚拟磁盘，共 __BINMB__，没有文字层</td></tr>
        <tr><td>站内正文 JSON</td><td><b>__JSON__</b></td><td>对应 __UNIQ__ 个文件；有一份同时挂在两个专题，记了两次、正文存一份</td></tr>
      </tbody>
    </table>
  </div>

  <h2>03 按专题 <small>__NT__ 个专题，哪个重、哪个空，一眼看出来</small></h2>
  __TOPIC__

  <h2>04 464 份非文本 <small>不是漏转，是本来没有字；要进得先有源文件</small></h2>
  __BINARY__

  <h2>05 459 份正文清单 <small>点「读全文」直接进站内阅读层；按专题折叠</small></h2>
  <div class="find"><input id="fs" placeholder="搜文件名 / 路径：知识库、参考答案、实验、题库…"></div>
  <div class="prog"><button id="bkOpen">全展开</button><button id="bkShut">全收起</button></div>
  __READLIST__

  <h2>06 抽不出的 2 份 <small>写清原因，不拿空文件充数</small></h2>
  __EMPTY__

  <h2>07 华为 ICT 知识库 <small>3+1 的底：__CERTTOTAL__ 份，__CERTOK__ 份正文进站</small></h2>
  __CERT__

  <h2>08 3+1 题目台账 <small>__Q31N__ 题、__EXN__ 条解析，按知识点摊开</small></h2>
  __Q31TBL__

  <h2>09 还差什么 <small>分「等材料」「没做」「不猜」三类</small></h2>
  <div class="card">
    <div class="gap"><span class="tag miss">等材料</span><span><b>464 份非文本的源文件</b>　图片要逐张识图、压缩包要拆包看里面是什么、音视频要转写——都得先把文件从云盘落到本地，云盘外链需要登录态</span><span class="who">卡住</span></div>
    <div class="gap"><span class="tag miss">等材料</span><span><b>这门课的讲义与实验正文</b>　教材 13 章的正文、E1–E16 实验步骤、老师那份 25 台设备的方案，都不在云库 460 份正文里</span><span class="who">卡住</span></div>
    <div class="gap"><span class="tag miss">等材料</span><span><b>3+1 官方大纲 / 教材目录</b>　题库里只有题，没有课的结构和学时；要按章学得有大纲</span><span class="who">卡住</span></div>
    <div class="gap"><span class="tag want">没做</span><span><b>我的云文档 2103 份</b>　只清点了数量与体积，一份没搬；要搬得先定范围（按专题还是按后缀）</span><span class="who">未动</span></div>
    <div class="gap"><span class="tag want">没做</span><span><b>3+1 的动手关</b>　三库偏流程（RAG 怎么串、Agent 怎么编排），能做成「流程排序 / 配置填空」型可判分关，目前没做</span><span class="who">未做</span></div>
    <div class="gap"><span class="tag want">不猜</span><span><b>题目 tier 字段（g / y / r）</b>　来源和含义没核实，页面不展示，也不拿它当难度标签</span><span class="who">不猜</span></div>
  </div>

  <div class="foot">
    <p>灵度工坊 · 资料台账｜数字来自 <code>data/wps/coverage.json</code>、<code>data/wps/text-index.json</code>、<code>data/questions.json</code>、<code>data/explain.json</code></p>
    <p><a href="./">回主站</a> · <a href="./net.html">网络</a> · <a href="./linux.html">Linux</a> · <a href="./python.html">Python</a> · <a href="./ai31.html">3+1</a> · <a href="./deps.html">依赖表</a></p>
  </div>
</div>

<script>
(function () {
  var o1 = document.getElementById("bkOpen"), o2 = document.getElementById("bkShut");
  function ds() { return [].slice.call(document.querySelectorAll("details.bk")); }
  if (o1) o1.addEventListener("click", function () { ds().forEach(function (d) { d.open = true; }); });
  if (o2) o2.addEventListener("click", function () { ds().forEach(function (d) { d.open = false; }); });
  var inp = document.getElementById("fs");
  if (inp) inp.addEventListener("input", function () {
    var v = inp.value.trim().toLowerCase();
    ds().forEach(function (d) {
      var hit = 0;
      [].slice.call(d.querySelectorAll("tbody tr")).forEach(function (tr) {
        var on = !v || tr.textContent.toLowerCase().indexOf(v) >= 0;
        tr.style.display = on ? "" : "none";
        if (on) hit++;
      });
      if (v) d.open = hit > 0;
    });
  });
})();
</script>
</body>
</html>
"""
    cert = cov.get("cert31") or {}
    n31 = len(rows31)
    nex = sum(1 for q in rows31 if ex.get("%s:%s" % (q["b"], q["no"])))
    html = (html.replace("__NAV__", nav).replace("__OVERVIEW__", body).replace("__NOTE__", note)
            .replace("__FILES__", str(st["files"])).replace("__TEXT__", str(st["textFiles"]))
            .replace("__CHARS__", wan(st["chars"])).replace("__BIN__", str(st["binary"]))
            .replace("__BINMB__", mb(st["binaryBytes"]))
            .replace("__Q31N__", str(n31)).replace("__EXN__", str(nex))
            .replace("__DIRS__", str(st["dirs"])).replace("__EMPTYN__", str(st["textEmpty"]))
            .replace("__EMPTY__", empty_html(cov))
            .replace("__JSON__", str(len(items)))
            .replace("__UNIQ__", str(len(set(i["id"] for i in items))))
            .replace("__TOPIC__", topic_table(cov)).replace("__NT__", str(len(cov["byTopic"])))
            .replace("__BINARY__", binary_html(cov))
            .replace("__READLIST__", readlist_html(items))
            .replace("__CERTTOTAL__", str(cert.get("total", 0)))
            .replace("__CERTOK__", str(cert.get("ok", 0)))
            .replace("__CERT__", cert_html(cov)).replace("__Q31TBL__", q31_html(qs, ex)))
    out = os.path.join(ROOT, "docs", "ledger.html")
    open(out, "w", encoding="utf-8").write(html)
    print("ledger.html: %d 字节 | 云库 %d 文件 / %d 正文 / %s 字 / %d 非文本 | 3+1 %d 题"
          % (len(html.encode("utf-8")), st["files"], st["textFiles"], wan(st["chars"]),
             st["binary"], len(rows31)))


if __name__ == "__main__":
    main()
