# -*- coding: utf-8 -*-
"""生成 3+1 单页：docs/ai31.html。

3+1 在题库里是三个子库（技术链与实践 82 / RAG 与 DeepSeek 66 / AI Agent 62），
一直只能当选择题刷。这一页把 210 题按知识点摊开、逐题带解析，再抽 20 题做自测。

数据来源分三档：
  可核：题目原文、选项、答案、手写解析（data/questions.json + data/explain.json）、题库统计
  我的推论：知识点排序、自测抽样比例、每库“先看哪块”
  待补：3+1 的官方课程大纲 / 教材目录（题库里没有，只有题）
"""
import json
import os
from collections import Counter, OrderedDict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

BANK_ORDER = [
    ("chain", "3+1 技术链与实践", "从模型、算力到部署的那条链：概念、流程、工具怎么接起来"),
    ("rag", "3+1 RAG 与 DeepSeek", "检索增强怎么落地：库、切分、检索、生成、部署一条线"),
    ("agent", "3+1 AI Agent", "智能体怎么搭：角色、工具调用、规划、编排"),
]
NAV = [("网络", "./net.html", "net"), ("Linux", "./linux.html", "linux"),
       ("Python", "./python.html", "python"), ("3+1", "./ai31.html", "ai31"),
       ("资料台账", "./ledger.html", "ledger")]
TYPE_NAME = {"s": "单选", "m": "多选", "j": "判断", "f": "填空"}


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def ship_css():
    src = os.path.join(ROOT, "site", "course.css")
    dst = os.path.join(ROOT, "docs", "assets", "course.css")
    data = open(src, "rb").read()
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    open(dst, "wb").write(data)
    return len(data)


def load():
    qs = json.load(open(os.path.join(ROOT, "data", "questions.json"), encoding="utf-8"))["questions"]
    ex = json.load(open(os.path.join(ROOT, "data", "explain.json"), encoding="utf-8"))
    out = []
    for b, _n, _d in BANK_ORDER:
        rows = [q for q in qs if q.get("b") == b]
        rows.sort(key=lambda q: (q.get("topic") or "", q.get("no") or 0))
        for q in rows:
            e = ex.get("%s:%s" % (q["b"], q["no"])) or {}
            q["why"] = e.get("w", "")
        out.append((b, rows))
    return out


def matrix_html(banks):
    topics = Counter()
    per = {}
    for b, rows in banks:
        c = Counter(r.get("topic") or "其他" for r in rows)
        per[b] = c
        topics.update(c)
    order = [t for t, _ in topics.most_common()]
    head = "".join("<th>%s</th>" % esc(n.replace("3+1 ", "")) for _b, n, _d in BANK_ORDER)
    trs = []
    for t in order:
        cells = "".join('<td style="text-align:center">%s</td>' % (per[b].get(t) or "·")
                        for b, _n, _d in BANK_ORDER)
        trs.append("<tr><td>%s</td>%s<td style=\"text-align:center\"><b>%d</b></td></tr>"
                   % (esc(t), cells, topics[t]))
    tot = "".join('<td style="text-align:center"><b>%d</b></td>' % len(rows) for _b, rows in banks)
    return ('<div class="card"><table class="fix"><thead><tr><th>知识点</th>%s<th style="text-align:center">合计</th>'
            "</tr></thead><tbody>%s<tr><td><b>合计</b></td>%s<td style=\"text-align:center\"><b>%d</b></td></tr>"
            "</tbody></table></div>"
            % (head, "".join(trs), tot, sum(len(r) for _b, r in banks)))


def q_block(q, i, static):
    """static=True 时答案和解析直接摊开（复习用）；False 时是可点的自测题。"""
    opts = []
    ans = q.get("a") or []
    for oi, o in enumerate(q.get("o", [])):
        k = "ABCD"[oi]
        cls = "opt"
        if static and k in ans:
            cls += " ok"
        opts.append('<div class="%s" data-i="%d"><span class="k">%s</span><span>%s</span></div>'
                    % (cls, oi, k, esc(o)))
    a_txt = "".join(ans) if ans else "（无）"
    meta = "%s · %s · 第 %s 题" % (TYPE_NAME.get(q.get("t"), q.get("t", "")),
                                 q.get("topic") or "其他", q.get("no"))
    cls = "qz answered" if static else "qz"
    ai = "" if not ans else ans[0]
    why = (q.get("why") or "").strip()
    # 解析原文常以「答案 C。」开头，页面上前面已经单独写了答案，去掉重复那句
    if why.startswith("答案"):
        cut = why.find("。")
        if 0 < cut < 24:
            why = why[cut + 1:].strip()
    return ("""
<div class="%s" data-q="%d" data-a="%d">
  <p class="q"><em>%02d</em>%s <span class="meta">%s</span></p>
  <div class="opts">%s</div>
  <p class="why"><b>答案 %s。</b>%s</p>
</div>""" % (cls, i, "ABCD".index(ai) if ai in "ABCD" else 0, i + 1, esc(q.get("q", "")),
            esc(meta), "".join(opts), esc(a_txt), esc(why)))


def bank_html(banks):
    out = []
    meta = {b: (name, desc) for b, name, desc in BANK_ORDER}
    for bi, (b, rows) in enumerate(banks):
        name, desc = meta[b]
        by_topic = OrderedDict()
        for q in rows:
            by_topic.setdefault(q.get("topic") or "其他", []).append(q)
        body = []
        n = 0
        for t, qs in sorted(by_topic.items(), key=lambda kv: -len(kv[1])):
            body.append("<h3>%s <small>%d 题</small></h3>" % (esc(t), len(qs)))
            for q in qs:
                n += 1
                body.append(q_block(q, n, True))
        out.append("""
<details class="bk" data-key="%s %s">
  <summary>
    <span class="idx">%02d</span>
    <span class="tt">%s</span>
    <span class="chbar"><i><b style="width:100%%"></b></i><em>%d 题</em></span>
  </summary>
  <div class="tbody">
    <p class="hint">%s</p>
    %s
  </div>
</details>""" % (esc(name), esc(" ".join(sorted(by_topic)))[:400], bi + 1, esc(name), len(rows),
                 esc(desc), "".join(body)))
    return "".join(out)


def pick_test(banks, plan):
    picked = []
    for bi, (b, rows_all) in enumerate(banks):
        rows = [q for q in rows_all if q.get("t") in ("s", "j")]
        k = plan.get(b, 0)
        if not rows or not k:
            continue
        step = len(rows) / float(k)
        for j in range(k):
            picked.append(rows[min(len(rows) - 1, int(j * step))])
    return picked


def main():
    css_n = ship_css()
    banks = load()
    qz = pick_test(banks, {"chain": 8, "rag": 6, "agent": 6})
    quiz_html = "".join(q_block(q, i, False) for i, q in enumerate(qz))
    q_total = sum(len(r) for _b, r in banks)
    topics = set(q.get("topic") for _b, rows in banks for q in rows)
    nav = "".join('<a href="%s"%s>%s</a>' % (h, ' class="on"' if k == "ai31" else "", esc(t))
                  for t, h, k in NAV)

    gaps = [
        ("have", "三库题目与解析", "210 题原文、选项、答案、逐题手写解析全部在站内，可搜可筛（题库里也能按库抽题）", ""),
        ("have", "按知识点摊开", "%d 个知识点，矩阵表能看出哪块题多、哪块只有个位数" % len(topics), ""),
        ("miss", "3+1 官方课程大纲 / 教材目录", "题库里只有题，没有这门课的章节结构和学时；要按章复习得有大纲，你发我就按章重排", "等材料"),
        ("miss", "3+1 的动手练习", "三库偏概念和流程（RAG 怎么串、Agent 怎么编排），没有可判分的虚练关；可做「流程排序 / 配置填空」型关卡，目前没做", "未做"),
        ("want", "题目 tier 字段", "题里有 tier（g / y / r），来源和含义没核实，页面不展示，不拿它当难度标签", "不猜"),
    ]
    gap_html = "".join('<div class="gap"><span class="tag %s">%s</span><span><b>%s</b>　%s</span>'
                       '<span class="who">%s</span></div>'
                       % (st, {"have": "已有", "miss": "待补", "want": "不猜"}[st], esc(t), esc(d), esc(w))
                       for st, t, d, w in gaps)

    html = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>3+1（技术链 / RAG / Agent）单页｜灵度工坊</title>
<meta name="description" content="3+1 三库 __QT__ 题：按 __TP__ 个知识点摊开、逐题带解析，抽 20 题自测。">
<meta name="theme-color" content="#0E5A46">
<link rel="icon" href='data:image/svg+xml,<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="7" fill="%230E5A46"/><path d="M8 22h16M11 16h10M14 10h4" stroke="%23fff" stroke-width="2.4" stroke-linecap="round"/></svg>'>
<link rel="stylesheet" href="./assets/course.css">
</head>
<body>
<div class="wrap">

  <div class="top">
    <span class="brand">灵度工坊</span>
    <a href="./">← 回主站</a>
    <a href="./#bank">题库</a>
    __NAV__
    <span>3+1 · 单页</span>
  </div>

  <h1>3+1：三个子库 210 题，摊开按知识点看</h1>
  <p class="lead">这三库在题库里只能一道一道刷。这一页把 210 道题按知识点分组、答案和解析跟着题走，看完再用 20 题自测收一遍。技术链 82、RAG 66、Agent 62，全部有手写解析，不是模板拼句。</p>

  <div class="count">
    <div class="pill"><b>__QT__</b>道题<i>3 个子库合计</i></div>
    <div class="pill"><b>3</b>个子库<i>技术链 / RAG / Agent</i></div>
    <div class="pill"><b>__TP__</b>个知识点<i>矩阵表看分布</i></div>
    <div class="pill"><b>__QT__</b>条解析<i>逐题，带为什么错</i></div>
    <div class="pill"><b>20</b>道自测<i>单选 + 判断，选完就判</i></div>
  </div>

  <h2>01 这批资料是什么 <small>三档分开，别混</small></h2>
  <div class="card">
    <table class="fix">
      <thead><tr><th style="width:96px">档</th><th>内容</th></tr></thead>
      <tbody>
        <tr><td class="ok">可核</td><td>210 道题的题干、选项、答案；每条解析的原文；按题型和知识点的统计数字</td></tr>
        <tr><td class="bad">我的推论</td><td>知识点怎么排序、先看哪块、自测按 8/6/6 抽——这些是我按题量和考试常见问法定的，不是官方要求</td></tr>
        <tr><td>待补</td><td>这门课的官方大纲、教材目录、学时分配。题库里只有题，没有课的结构；要按章学，得有大纲</td></tr>
      </tbody>
    </table>
    <div class="tip">题目出处按题库自带标注：华为 ICT 大赛认证题库对应子库。题里的 tier 字段（g / y / r）含义没核实，页面不拿它当难度。</div>
  </div>

  <h2>02 三库 × 知识点 <small>哪块题多、哪块薄，一眼看出来</small></h2>
  __MATRIX__

  <h2>03 逐题解析 <small>__QT__ 题；按子库折叠，点开就是题干 + 选项 + 答案 + 解析</small></h2>
  <div class="prog">
    <button id="bkOpen">全展开</button>
    <button id="bkShut">全收起</button>
  </div>
  <div class="find"><input id="qs" placeholder="搜题干 / 知识点：RAG、Agent、微调、部署…"></div>
  __BANKS__

  <h2>04 自测 20 题 <small>技术链 8 + RAG 6 + Agent 6，选完立刻判，解析跟着出来</small></h2>
  <div class="prog"><span>答对 <b id="qzOk">0</b>/__QZN__</span><button id="qzReset">重做自测</button></div>
  __QUIZ__

  <h2>05 还缺什么 <small>写清楚，不冒充有</small></h2>
  <div class="card">__GAPS__</div>

  <div class="foot">
    <p>灵度工坊 · 3+1 单页｜样式与网络 / Linux / Python 三页共用 <code>assets/course.css</code>｜数据 <code>data/questions.json</code> + <code>data/explain.json</code></p>
    <p><a href="./">回主站</a> · <a href="./net.html">网络</a> · <a href="./linux.html">Linux</a> · <a href="./python.html">Python</a> · <a href="./ai31.html">3+1</a> · <a href="./ledger.html">资料台账</a></p>
  </div>
</div>

<script>
(function () {
  var KEY = "ld.ai31.v1";
  function all() { try { return JSON.parse(localStorage.getItem(KEY) || "{}") || {}; } catch (e) { return {}; } }
  function st() { var a = all(); if (!a.q || typeof a.q !== "object") a.q = {}; return a; }
  function put(o) { try { localStorage.setItem(KEY, JSON.stringify(o)); } catch (e) {} }

  var qzs = [].slice.call(document.querySelectorAll("#quizBox .qz"));
  function paintQ() {
    var s = st(), ok = 0;
    qzs.forEach(function (q, i) {
      var v = s.q[i], a = parseInt(q.getAttribute("data-a"), 10);
      [].slice.call(q.querySelectorAll(".opt")).forEach(function (o) {
        var oi = parseInt(o.getAttribute("data-i"), 10);
        o.classList.toggle("ok", typeof v === "number" && oi === a);
        o.classList.toggle("no", typeof v === "number" && oi === v && v !== a);
      });
      if (typeof v === "number") { q.classList.add("answered"); if (v === a) ok++; }
      else q.classList.remove("answered");
    });
    var el = document.getElementById("qzOk");
    if (el) el.textContent = ok;
  }
  qzs.forEach(function (q, i) {
    q.addEventListener("click", function (e) {
      var o = e.target.closest ? e.target.closest(".opt") : null;
      if (!o) return;
      var s = st(); s.q[i] = parseInt(o.getAttribute("data-i"), 10); put(s); paintQ();
    });
  });
  paintQ();
  var rz = document.getElementById("qzReset");
  if (rz) rz.addEventListener("click", function () { var s = st(); s.q = {}; put(s); paintQ(); });

  var o1 = document.getElementById("bkOpen"), o2 = document.getElementById("bkShut");
  if (o1) o1.addEventListener("click", function () {
    [].slice.call(document.querySelectorAll("details.bk")).forEach(function (d) { d.open = true; });
  });
  if (o2) o2.addEventListener("click", function () {
    [].slice.call(document.querySelectorAll("details.bk")).forEach(function (d) { d.open = false; });
  });

  /* 搜题干：命中就把该库展开，题目逐条显隐 */
  var inp = document.getElementById("qs");
  if (inp) inp.addEventListener("input", function () {
    var v = inp.value.trim().toLowerCase();
    [].slice.call(document.querySelectorAll("details.bk")).forEach(function (d) {
      var any = false;
      [].slice.call(d.querySelectorAll("#quizBox .qz, .tbody .qz")).forEach(function (q) {
        if (q.closest("#quizBox")) return;
        var hit = !v || q.textContent.toLowerCase().indexOf(v) >= 0;
        q.style.display = hit ? "" : "none";
        if (hit && v) any = true;
      });
      if (v) d.open = any;
    });
  });
})();
</script>
</body>
</html>
"""
    html = (html.replace("__QT__", str(q_total)).replace("__TP__", str(len(topics)))
            .replace("__NAV__", nav).replace("__MATRIX__", matrix_html(banks))
            .replace("__BANKS__", bank_html(banks))
            .replace("__QUIZ__", '<div id="quizBox">%s</div>' % quiz_html)
            .replace("__QZN__", str(len(qz))).replace("__GAPS__", gap_html))
    out = os.path.join(ROOT, "docs", "ai31.html")
    open(out, "w", encoding="utf-8").write(html)
    print("ai31.html: %d 字节 | %d 题 / %d 知识点 | 自测 %d 题 | course.css %d 字节"
          % (len(html.encode("utf-8")), q_total, len(topics), len(qz), css_n))


if __name__ == "__main__":
    main()
