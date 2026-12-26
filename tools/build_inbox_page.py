# -*- coding: utf-8 -*-
"""生成站内《投题库 · 三步走》页 /inbox/（2026-12-26）。

为什么做这一页：别的对话（收集题、批量整理题库的那种）看不到仓库里的 inbox/README.md，
每次都要用户在中间来回转述。把投递契约发成一条稳定网址，把链接丢过去，对方照页面出 JSON 就能入库。

页面内容是**从真实数据里算出来的**（现有库键、题量、单库上限），不手写，避免过期。

跑法：python3 -X utf8 tools/build_inbox_page.py
产物：docs/inbox/index.html
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")
OUT = os.path.join(DOCS, "inbox", "index.html")

GREEN = "#0E5A46"

CSS = """
*{box-sizing:border-box}
body{margin:0;background:#F6F5F1;color:#1D1D1B;
  font:16px/1.72 -apple-system,BlinkMacSystemFont,"PingFang SC","Noto Sans CJK SC","Microsoft YaHei",sans-serif}
.wrap{max-width:760px;margin:0 auto;padding:0 18px 64px}
.hd{position:sticky;top:0;z-index:9;background:rgba(246,245,241,.94);backdrop-filter:saturate(1.6) blur(8px);
  border-bottom:1px solid #E4E1D8}
.hd .in{max-width:760px;margin:0 auto;padding:11px 18px;display:flex;align-items:center;gap:10px}
.hd a.bk{display:inline-flex;align-items:center;gap:5px;color:%(G)s;text-decoration:none;font-size:14px;
  border:1px solid #CFDCD5;border-radius:999px;padding:5px 12px;background:#fff}
.hd .ttl{font-size:15px;font-weight:600;color:#294A3E;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
h1{font-size:26px;line-height:1.35;margin:22px 0 6px;letter-spacing:.2px}
.sub{color:#6B6A63;font-size:14px;margin:0 0 22px}
h2{font-size:19px;margin:34px 0 10px;padding-left:11px;border-left:4px solid %(G)s;line-height:1.4}
h3{font-size:16px;margin:22px 0 8px;color:#294A3E}
p{margin:10px 0}
.card{background:#fff;border:1px solid #E6E2D8;border-radius:14px;padding:16px 16px 14px;margin:14px 0;
  box-shadow:0 1px 2px rgba(20,40,30,.04)}
.step{display:flex;gap:12px;align-items:flex-start}
.num{flex:0 0 30px;height:30px;border-radius:9px;background:%(G)s;color:#fff;font-weight:700;font-size:15px;
  display:flex;align-items:center;justify-content:center}
pre{background:#12241D;color:#DCE9E2;border-radius:11px;padding:13px 14px;overflow-x:auto;font-size:12.5px;
  line-height:1.62;margin:10px 0;font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
  -webkit-overflow-scrolling:touch;white-space:pre}
code{background:#EDEAE1;border-radius:5px;padding:1px 5px;font-size:13px;
  font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
table{width:100%%;border-collapse:collapse;margin:12px 0;font-size:13.5px}
th,td{border-bottom:1px solid #E6E2D8;padding:8px 6px;text-align:left;vertical-align:top}
th{background:#F0EEE6;font-weight:600;color:#3A5A4C;font-size:13px}
td code{font-size:12px}
.chips{display:flex;flex-wrap:wrap;gap:7px;margin:10px 0 4px}
.chip{background:#fff;border:1px solid #D8D3C6;border-radius:999px;padding:4px 11px;font-size:12.5px;color:#3A5A4C}
.chip b{color:%(G)s}
.warn{background:#FFF8E6;border:1px solid #F0DFB4;border-radius:12px;padding:12px 14px;margin:14px 0;font-size:14px}
.ok{background:#EDF6F1;border:1px solid #CBE3D6;border-radius:12px;padding:12px 14px;margin:14px 0;font-size:14px}
.ft{margin-top:34px;padding-top:16px;border-top:1px solid #E4E1D8;color:#7A7970;font-size:13px}
.ft a{color:%(G)s}
""" % {"G": GREEN}


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def load_banks():
    p = os.path.join(DOCS, "data", "bank.js")
    txt = open(p, encoding="utf-8").read().split("=", 1)[1].rstrip().rstrip(";")
    d = json.loads(txt)
    rows = []
    for k, v in d["banks"].items():
        rows.append((k, v.get("name", ""), int(v.get("n", 0))))
    rows.sort(key=lambda r: -r[2])
    return d.get("count", 0), rows


MIN_JSON = '''{
  "meta": { "key": "wl3-2023-03", "name": "三级网络技术 2023年3月真题", "case": "E",
            "source": "××题库截图整理，2026-12-26" },
  "questions": [
    { "q": "IPv6 地址长度是多少位？", "o": ["32 位","64 位","128 位","256 位"], "a": ["C"],
      "topic": "IPv6 · 格式" },
    { "q": "ip route-static 0.0.0.0 0 （　） 10.1.1.1 的空缺处应填？", "o": [], "a": ["10.1.1.2"],
      "topic": "配置 · 静态路由" }
  ]
}'''

PAPER_JSON = '''{
  "meta": {
    "key": "wl3-2023-03",
    "name": "三级网络技术 2023年3月真题",
    "exam": { "code": "NCRE-3-NT", "duration": 120, "total": 100,
      "sections": [ {"name":"单项选择题","score":40},
                    {"name":"填空题","score":40},
                    {"name":"综合应用题","score":20} ] }
  },
  "questions": [
    { "paper":"2023年3月真题", "sec":"单项选择题", "score":1, "topic":"子网划分",
      "q":"……", "o":["A项","B项","C项","D项"], "a":["C"] },

    { "paper":"2023年3月真题", "sec":"填空题", "score":1, "topic":"静态路由",
      "q":"ip route-static 0.0.0.0 0 （　） 10.1.1.1", "o":[], "a":["10.1.1.2"] },

    { "paper":"2023年3月真题", "sec":"综合应用题", "score":4, "group":"综合应用题 第1题",
      "topic":"子网规划", "q":"（1）该部门子网掩码是（　）。", "o":[], "a":["255.255.254.0"] },
    { "paper":"2023年3月真题", "sec":"综合应用题", "score":4, "group":"综合应用题 第1题",
      "topic":"子网规划", "q":"（2）该子网网络地址是（　）。", "o":[], "a":["172.20.0.0"] }
  ]
}'''

CMD = '''# ① 先校验，不落盘（会打印「按卷 / 按题型节」的题数与分值合计）
python -X utf8 tools/ingest_inbox.py inbox/<你的文件>.json --dry

# ② 正式入库（会自动剔重；重投自己用 --force）
python -X utf8 tools/ingest_inbox.py inbox/<你的文件>.json

# ③ 重建站点并自检链接
python -X utf8 tools/build_site.py
python -X utf8 tools/check_links.py'''

GIT = '''# 在自己的仓库副本里（分支 main）
cd <仓库目录>
cp <你的文件>.json inbox/
python -X utf8 tools/ingest_inbox.py inbox/<你的文件>.json --dry
python -X utf8 tools/ingest_inbox.py inbox/<你的文件>.json
python -X utf8 tools/build_site.py && python -X utf8 tools/check_links.py
git add -A && git commit -m "题库：导入 <库名>（<题数> 题）"
git push origin main'''

PROMPT = '''你把整理好的题按下面这一份 JSON 输出，我要直接导入题库站（https://medianigray.github.io/lingdu/inbox/ 有完整规约）。
只输出 JSON，不要解释。格式：
{"meta":{"key":"小写英文库键","name":"库名","case":"E","source":"出处"},
 "questions":[{"q":"题干","o":["选项1","选项2","选项3","选项4"],"a":["A"],"topic":"知识点"}]}
规则：
1) 题干原样保留、不要加序号；选项不要带 "A." 前缀；
2) 判断题选项写 ["正确","错误"]；多选题答案是字母数组；填空/简答题 o 留 []，a 写文字答案；
3) 原卷没给答案就写 "a":[]，不要编；
4) 每道题尽量给 topic，两段式写成「章节 · 小类」，例如「配置 · VLAN」「运维 · 抓包」；
5) 库键用拼音或英文小写，2~16 位，不要中文；
6) 如果这批题能确认卷名，每道题加 "paper":"2023年3月真题" 与 "sec":"单项选择题/填空题/综合应用题" 与 "score":分值；
   综合应用题一题多空，每空一条题、用 "group":"综合应用题 第1题" 归组；
7) 同一批题只出一份文件。'''


def main():
    count, rows = load_banks()
    chips = "\n".join(
        '<span class="chip"><b>%s</b> %s · %d 题</span>' % (esc(k), esc(n[:18]), qty)
        for k, n, qty in rows)

    html = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="%(G)s">
<title>往灵度工坊投题库 · 三步走</title>
<link rel="icon" href="../icon.svg">
<style>%(CSS)s</style>
</head>
<body>
<header class="hd"><div class="in">
  <a class="bk" href="../b/">← 题库</a>
  <span class="ttl">投稿 · 从别的对话接入题库</span>
</div></header>
<main class="wrap">

<h1>往灵度工坊投题库 · 三步走</h1>
<p class="sub">这一页是给「收集题、批量整理题库」的其他人或别的对话看的：照下面出 JSON，跑两条命令，
就能并进站里，自动生成独立库页 <code>/b/库键/</code>，每题还有自己的地址。当前站内 <b>%(COUNT)d 题 / %(NB)d 个库</b>。</p>

<div class="ok"><b>一句话版本：</b>出一份 JSON，丢进 <code>inbox/</code>，跑
<code>ingest_inbox.py</code>，再 <code>build_site.py</code>。库键定了就是网址，别用中文。</div>

<h2>第一步 · 出 JSON</h2>

<div class="card">
<div class="step"><div class="num">1</div><div>
<h3>够用的最小格式（先跑通这条）</h3>
<p>只给「题干 / 选项 / 答案」三件套就行，题型、编号、统计、去重全由脚本自己算。</p>
<pre>%(MINJSON)s</pre>
</div></div>
</div>

<div class="card">
<div class="step"><div class="num">2</div><div>
<h3>真题卷要用这个格式（带考试结构）</h3>
<p>一份真题卷 = 一个库。用 <code>meta.exam</code> 声明卷面结构，每题用 <code>paper</code> / <code>sec</code> /
<code>score</code> / <code>group</code> 归位。这样站上会自动多出一份整卷模拟考，题干上方还会显示「卷名 · 题型节 · 分值」。</p>
<pre>%(PAPERJSON)s</pre>
<div class="warn"><b>只交选择题的题库进不了 40/40/20。</b>三级网络技术是 单选 40 题（1 分）+ 填空 40 空（1 分）+
综合应用 20 分，只交选择题那 60 分永远是空的，模拟考跑不起来。</div>
</div></div>
</div>

<h2>第二步 · 入库</h2>
<div class="card">
<pre>%(CMD)s</pre>
<p>入库后文件会被规整成 <code>data/banks/&lt;库键&gt;.json</code>，<code>inbox/</code> 里的原件留着当存根。
<code>--dry</code> 只校验不落盘，会打印「按卷 / 按题型节」的题数与分值合计，先看它跟 <code>total</code> 对不对得上。</p>
</div>

<h2>第三步 · 交给主仓（自己有仓库权限时）</h2>
<div class="card">
<pre>%(GIT)s</pre>
<p>没有仓库权限就把那份 JSON 发回来，主仓这边跑同样两条命令入库。</p>
</div>

<h2>硬规则（踩了就退件）</h2>
<table>
<tr><th>规则</th><th>说明</th></tr>
<tr><td>库键</td><td>小写字母/数字，2~16 位，<b>它就是网址</b>，定了别改；不能跟站内已有库撞</td></tr>
<tr><td>单库上限</td><td>4000 题；超了拆两个库</td></tr>
<tr><td>case</td><td>只能 A–G，不写默认 E（「我的上传」）</td></tr>
<tr><td>答案</td><td><code>"B"</code> / <code>["B"]</code> / <code>"AB"</code> / <code>"正确"</code> 都认；原卷没答案就 <code>[]</code>，<b>不要编</b></td></tr>
<tr><td>选项</td><td>不要带 "A." 前缀，脚本会自动剥</td></tr>
<tr><td>去重</td><td>题干归一化后跟全站 %(COUNT)d 题比一遍，撞车的自动剔掉并报数</td></tr>
<tr><td>按卷投递</td><td><code>sec</code> 必须是 <code>exam.sections</code> 里的题型名；综合应用一题多空，每空一条题、用 <code>group</code> 归组</td></tr>
<tr><td>厂商别写死</td><td>三级上机考哪家命令没有权威结论：命令按 H3C / 华为 VRP 通用语法写，或注明「以考点考试环境为准」</td></tr>
<tr><td>抓包题</td><td>按 Wireshark 显示过滤表达式写；「给现象判原因」比「背过滤器名字」有用</td></tr>
</table>

<h2>站内已有的库键（别撞）</h2>
<div class="chips">
%(CHIPS)s
</div>

<h2>复制给收集方的提示词</h2>
<div class="card">
<pre>%(PROMPT)s</pre>
</div>

<h2>按章节堆的几千道题，怎么改成按卷</h2>
<p>手里只有「按章节/知识点堆的选择题」也能救，三条路：</p>
<table>
<tr><th>情况</th><th>怎么投</th></tr>
<tr><td>能确认卷名</td><td>按卷拆库，一份卷一个库（<code>wl3-2023-03</code>），带 <code>paper</code>/<code>sec</code>/<code>score</code>；26 套卷 = 26 个库 = 站上自动 26 份模拟考</td></tr>
<tr><td>确认不了卷名</td><td>先建不带 <code>exam</code> 的章节库（只给 <code>topic</code>），别硬编卷名——假卷名会让分值对账一直报错</td></tr>
<tr><td>只有选择题</td><td>可以先投，但要明白：它进不了整卷模拟考的那 60 分</td></tr>
</table>

<div class="ft">
  <p>灵度工坊 · 题库投递说明 · 内容由构建脚本从真实题库数据生成，题量与库键会随站内变化自动刷新。</p>
  <p><a href="../b/">回题库目录</a> · <a href="../exam/">整卷模拟考</a> · <a href="../m/vol-wl3-exam/">三级知识卷</a></p>
</div>

</main>
</body>
</html>
""" % {"G": GREEN, "CSS": CSS, "COUNT": count, "NB": len(rows), "MINJSON": esc(MIN_JSON),
       "PAPERJSON": esc(PAPER_JSON), "CMD": esc(CMD), "GIT": esc(GIT),
       "PROMPT": esc(PROMPT), "CHIPS": chips}

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(html)
    print("inbox 页：docs/inbox/index.html（%d 字节），列了 %d 个库键，站内 %d 题"
          % (len(html.encode("utf-8")), len(rows), count))


if __name__ == "__main__":
    main()
