# -*- coding: utf-8 -*-
"""把 data/papers/*.json 出成「一卷一址」的卷页：/q/<库键>/s<n>/。

口径：卷页记全两件事——试卷逐行原文、参考答案逐行原文；另给一张客观题答案速查表，
表里每个题号直连题库里那道题（一题一址），点得到、核得着。
主观题（作文/翻译/材料分析/论述）不入题库，在这里照录原文与得分点。
跑法：python3 -X utf8 tools/build_papers.py（build_site.py 之后）
"""
import html
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")
DATA = os.path.join(ROOT, "data")
BANK = os.path.join(DATA, "banks")
PAPERS = os.path.join(DATA, "papers")

CSS = """<style id="papcss">
main{max-width:760px;margin:0 auto;padding:22px 16px 90px}
.crumb{font-size:12px;color:var(--dim);margin-bottom:12px}
.crumb a{color:var(--accent)}
.note{border-left:3px solid var(--accent);background:color-mix(in srgb,var(--accent) 6%,transparent);
  padding:9px 12px;border-radius:0 8px 8px 0;font-size:.94em;margin:1em 0}
h3.sec{font-size:14px;margin:1.8em 0 .5em;padding-left:9px;border-left:3px solid var(--accent);color:var(--dim)}
p.ln{margin:.42em 0;font-size:.95em;line-height:1.72}
p.ln.opt{color:var(--dim);font-size:.92em;margin:.18em 0;padding-left:1.2em}
p.ln.dir{color:var(--dim);font-size:.9em;font-style:italic}
details.raw{margin:1.4em 0 0;border:1px solid var(--line);border-radius:10px;background:var(--card)}
details.raw summary{cursor:pointer;padding:10px 12px;font-size:13px;font-weight:600;color:var(--accent)}
details.raw .in{padding:0 12px 14px}
table.key{width:100%;border-collapse:collapse;font-size:13px;margin:.6em 0 1.2em}
table.key th,table.key td{border:1px solid var(--line);padding:6px 8px;text-align:center}
table.key th{background:color-mix(in srgb,var(--accent) 7%,transparent);color:var(--dim);font-weight:600}
table.key a{color:var(--accent);text-decoration:none;border-bottom:1px dotted var(--accent)}
.subj{border:1px solid var(--line);border-radius:10px;background:var(--card);padding:12px 14px;margin:.9em 0}
.subj b.q{display:block;margin-bottom:.5em}
.subj p{margin:.3em 0;font-size:.93em;line-height:1.7}
.chips{display:flex;flex-wrap:wrap;gap:6px;margin:.8em 0 1.2em}
.chip{font-size:12px;padding:2px 9px;border:1px solid var(--line);border-radius:999px;color:var(--dim);background:var(--card)}
.chips a{font-size:12px;color:var(--accent);border:1px solid var(--line);border-radius:999px;padding:2px 9px;
  background:var(--card);text-decoration:none}
.toc-head{font-size:13px;color:var(--dim);margin:1.4em 0 .5em;padding-left:9px;border-left:3px solid var(--accent)}
table.key{display:table;table-layout:fixed;width:100%;overflow-wrap:anywhere}
table.key col.c1{width:38%}table.key col.c2{width:22%}table.key col.c3{width:40%}
p.ln{overflow-wrap:anywhere}
.pager{display:flex;gap:8px;margin:2.2em 0 0;padding-top:1em;border-top:1px solid var(--line)}
.pager a{flex:1;padding:10px 12px;border:1px solid var(--line);border-radius:10px;background:var(--card);
  font-size:13px;text-align:center;text-decoration:none;transition:transform .18s,border-color .18s}
.pager a:hover{border-color:var(--accent);transform:translateY(-2px)}
.pager a small{display:block;color:var(--dim);font-size:11px}
</style>"""

HEAD = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} · 灵度工坊</title>
<meta name="description" content="{desc}">
<link rel="icon" href='data:image/svg+xml,<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="7" fill="%230E5A46"/><text x="16" y="23" font-size="19" text-anchor="middle" fill="%23FFFFFF">灵</text></svg>'>
<link rel="stylesheet" href="{up}q/ld.css">{css}</head><body>
<div class="top"><div class="top-in"><a class="back" href="../">题目目录</a><div class="vt">{vt}<small>{sub}</small></div>
<div class="tools"><button data-fs="-">A-</button><button data-fs="+">A+</button><button data-theme-toggle>夜间</button></div></div></div>
<main>"""

TAIL = """</main>
<script src="{up}q/ld.js"></script>
<script defer src="{up}assets/motion.js"></script>
<script defer src="{up}assets/corner.js"></script>
</body></html>"""

SEC_RE = ("Part ", "一、", "二、", "三、", "四、", "五、", "六、")
PART_NAME = {"II": "Part II · 阅读理解", "IV": "Part IV · 语法填空", "III": "Part III · 句子匹配"}


def render_lines(lines):
    out = []
    for l in lines:
        t = html.escape(l)
        if l.startswith(SEC_RE):
            out.append('<h3 class="sec">%s</h3>' % t)
        elif l.startswith("Directions:") or l.startswith("说明：") or l.startswith("评分"):
            out.append('<p class="ln dir">%s</p>' % t)
        elif l[:2] in ("A.", "B.", "C.", "D.", "E.", "F.", "G.", "H.", "I.", "J.") and len(l) < 90:
            out.append('<p class="ln opt">%s</p>' % t)
        else:
            out.append('<p class="ln">%s</p>' % t)
    return "\n".join(out)


def load_bank(key):
    p = os.path.join(BANK, key + ".json")
    j = json.load(open(p, encoding="utf-8"))
    return j["meta"], j["questions"]


def answer_rows(paper, questions):
    """客观题速查表：按题型分组，题号直连那一题。"""
    by_seq = {q["seq"]: q for q in questions}
    groups = {}
    for k, seq in paper["map"].items():
        q = by_seq.get(seq)
        if not q:
            continue
        groups.setdefault(q["part"], []).append((k, q))
    out = []
    for part, rows in groups.items():
        out.append('<div class="toc-head">%s</div>' % html.escape(PART_NAME.get(part, part)))
        out.append('<table class="key"><colgroup><col class="c1"><col class="c2"><col class="c3"></colgroup>'
                   '<tr><th>原卷题号</th><th>答案</th><th>题库条目</th></tr>')
        for k, q in rows:
            label = str(k).split("-")[-1] if "-" in str(k) else str(k)
            out.append('<tr><td>%s</td><td><b>%s</b></td><td><a href="../%d/">第 %d 题</a></td></tr>'
                       % (html.escape(label), html.escape("".join(q["a"])),
                          int(q["no"]), int(q["no"])))
        out.append("</table>")
    return "\n".join(out)


def build_paper(paper, meta, questions):
    key, no = paper["key"], paper["no"]
    up = "../../../"
    u = "../s%d/" % no
    body = [HEAD.format(title=paper["title"], desc=paper["title"] + " 原卷与参考答案 · " + meta["name"],
                        up=up, css=CSS, vt=html.escape(paper["title"]).replace("大学英语期末考试", "英语期末"),
                        sub="原卷 + 参考答案")]
    body.append('<div class="crumb"><a href="../../../../">灵度工坊</a> · <a href="../../../">题库</a> · '
                '<a href="../../">%s</a> · 卷%s</div>'
                % (html.escape(meta["name"]), html.escape(paper["vol"][-1])))
    body.append("<h1>%s</h1>" % html.escape(paper["title"]))
    cnt = paper.get("counts") or {}
    # 主观题名目跟着卷子走：英语是作文/翻译，近代史是材料分析/论述，别一张模板套两份卷
    _eng = paper.get("key", "").startswith("eng")
    _want = ("作文", "翻译", "句子匹配", "词汇匹配") if _eng else ("材料分析题", "论述题", "材料分析", "论述")
    _subj = list(_want[:3] if _eng else _want[:2])
    body.append('<p class="note">这是原卷整份照录：题目、选项、参考答案一字未改。'
                '客观题另在题库里一题一址（下表点得进去）；%s这类主观题只在下面照录，'
                '没有强行塞进题库——机器判不了的不装能判。</p>' % "、".join(_subj))
    body.append('<div class="chips">%s</div>' % "".join(
        '<span class="chip">%s %d</span>' % (html.escape(k), v) for k, v in cnt.items()))
    body.append('<h3 class="sec">客观题答案速查（每题连到题库那一条）</h3>')
    body.append(answer_rows(paper, questions))

    body.append('<details class="raw" open><summary>试卷原文（逐行照录）</summary><div class="in">%s</div></details>'
                % render_lines(paper["exam"]))
    if paper.get("ans"):
        body.append('<details class="raw"><summary>参考答案原文（逐行照录）</summary><div class="in">%s</div></details>'
                    % render_lines(paper["ans"]))
    if paper.get("subjective"):
        body.append('<h3 class="sec">主观题与得分点（照录自答案卷）</h3>')
        for s in paper["subjective"]:
            pts = [p for p in (s["note"] or "").split("\n") if p.strip()]
            body.append('<div class="subj"><b class="q">%s</b>%s</div>'
                        % (html.escape(s["stem"]).replace("\n", "<br>"),
                           "".join('<p>%s</p>' % html.escape(p) for p in pts)))

    prevn, nextn = no - 1, no + 1
    pg = ['<div class="pager">']
    pg.append('<a href="../s%d/">← 卷%s<small>上一份</small></a>' % (prevn, "一二三四"[prevn - 1])
              if prevn >= 1 else '<a href="../">← 三卷目录<small>全部卷</small></a>')
    pg.append('<a href="../">三卷目录<small>%s</small></a>' % html.escape(meta["name"]))
    pg.append('<a href="../s%d/">卷%s →<small>下一份</small></a>' % (nextn, "一二三四"[nextn - 1])
              if nextn <= 3 else '<a href="../../">回题目目录<small>一题一址</small></a>')
    pg.append("</div>")
    body.append("".join(pg))
    body.append(TAIL.format(up=up))
    d = os.path.join(DOCS, "q", key, "s%d" % no)
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "index.html"), "w", encoding="utf-8", newline="\n").write("\n".join(body))
    return d


def build_index(key, meta, papers):
    up = "../../"
    body = [HEAD.format(title=meta["name"] + " · 三卷目录", desc=meta["name"] + " 三套原卷与参考答案",
                        up=up, css=CSS, vt=html.escape(meta["name"]), sub="三卷 · 一卷一址")]
    body.append('<div class="crumb"><a href="../../../">灵度工坊</a> · <a href="../../">题库</a> · '
                '<a href="../">%s</a> · 三卷</div>' % html.escape(meta["name"]))
    body.append("<h1>%s · 三卷</h1>" % html.escape(meta["name"]))
    body.append('<p class="note">一卷一址，卷内是原卷整份 + 参考答案；能判的客观题已经在题库里一题一址。</p>')
    for p in papers:
        cnt = p.get("counts") or {}
        body.append('<a class="ep-row" href="s%d/"><span class="no2">卷%s</span>'
                    '<span class="t"><b>%s</b><span>%s</span></span><span class="d">%d 题</span></a>'
                    % (p["no"], p["vol"][-1], html.escape(p["title"]),
                       " · ".join("%s %d" % (k, v) for k, v in cnt.items()),
                       sum(v for k, v in cnt.items() if "材料" not in k and "论述" not in k)))
    body.append('<div class="pager"><a href="../">← 题目目录<small>一题一址</small></a>'
                '<a href="../../">全部题库<small>23 库</small></a></div>')
    body.append(TAIL.format(up=up))
    d = os.path.join(DOCS, "q", key, "s")
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "index.html"), "w", encoding="utf-8", newline="\n").write("\n".join(body))


def link_from_bank_dir(key, papers):
    """在库目录页顶部挂一行「原卷三份」，让卷页找得到。幂等。"""
    p = os.path.join(DOCS, "q", key, "index.html")
    if not os.path.exists(p):
        return 0
    h = open(p, encoding="utf-8").read()
    mark = "<!-- papers-entry -->"
    if mark in h:
        # 只摘掉旧块本身。旧写法是 h[:h.index(mark)]，第二次跑会把标记之后的整页（题目列表、
        # 收尾标签）一起砍掉，留下一个 1.2KB 的残页——英语/近代史两个库目录页就这么坏过一次。
        h = re.sub(re.escape(mark) + r"\s*<div class=\"chips\"[\s\S]*?</div>", "", h, count=1)
    rows = "".join('<a href="s%d/">卷%s</a>' % (p["no"], p["vol"][-1]) for p in papers)
    block = ('%s<div class="chips" style="margin:.2em 0 1.2em">'
             '<a href="s/">原卷三份 · 参考答案</a>%s</div>' % (mark, rows))
    h2 = h.replace("<main>", "<main>" + block, 1)
    open(p, "w", encoding="utf-8", newline="\n").write(h2)
    return 1


def main():
    total = 0
    for name in sorted(os.listdir(PAPERS)):
        if not name.endswith(".json"):
            continue
        key = name[:-5]
        papers = json.load(open(os.path.join(PAPERS, name), encoding="utf-8"))
        meta, questions = load_bank(key)
        for paper in papers:
            build_paper(paper, meta, questions)
            total += 1
        build_index(key, meta, papers)
        link_from_bank_dir(key, papers)
        print("%s：%d 卷 + 目录页，题 %d" % (key, len(papers), len(questions)))
    print("卷页合计 %d 个" % total)


if __name__ == "__main__":
    main()
