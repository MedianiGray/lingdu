# -*- coding: utf-8 -*-
"""口径账本：把「站里到底有多少」变成一处可核的账（2026-12-27）。

背景：数据层一直是对的（docs/data/bank.js 的 count=7043，与 docs/q 下 23 个库的
单题目录逐库一致），但展示层在漂——首页 meta 写「六例共 3764 题」、正文又有一处
「六例 · 6314 题」、README 写「五例合计 3060 题」、库页把全站总数当本库数、
「73 关 · 4 个终端」（实际 32 关 3 个终端）、「2369 个知识点」（那是外部课程大纲的数）。

根因不是缺数据，是**声明与产物之间没有校验**：数字靠手写，改库不改字。
本脚本做两件事：

  1. 实测（measure）：全部口径从产物与数据源现算，不手写；
  2. 入账（scan + build）：把所有页面/文档里的「N 题 / N 个库 / N 节 / N 关」抓出来
     与实测值比对，冲突出 `data/ledger/claims.json` 与总账页 `docs/ledger/claims.html`。

跑法：python3 -X utf8 tools/ledger.py
      再跑 build_site.py 会把账本值填进模板占位符。
"""
import io
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(DATA, "ledger", "claims.json")
PAGE = os.path.join(DOCS, "claims", "index.html")


def _j(p, default=None):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return default


def _bank_js():
    """docs/data/bank.js —— 题库的唯一数据源（构建期生成，逐库声明题量）。"""
    p = os.path.join(DOCS, "data", "bank.js")
    try:
        s = open(p, encoding="utf-8").read().split("=", 1)[1].rstrip().rstrip(";")
        return json.loads(s)
    except Exception:
        return {}


def _count_dirs(path):
    try:
        return len([d for d in os.listdir(path)
                    if d.isdigit() and os.path.isdir(os.path.join(path, d))])
    except Exception:
        return 0


# ---------------- 1. 实测 ----------------

def measure():
    bj = _bank_js()
    banks = bj.get("banks", {})
    libs = len(banks) or len([d for d in os.listdir(os.path.join(DOCS, "q"))
                             if os.path.isdir(os.path.join(DOCS, "q", d))]) \
        if os.path.isdir(os.path.join(DOCS, "q")) else 0

    # 逐库：声明 vs 产物单题目录，任何不一致单列
    lib_rows = []
    for k, v in banks.items():
        dec = int(v.get("n") or 0)
        real = _count_dirs(os.path.join(DOCS, "q", k))
        lib_rows.append({"lib": k, "name": v.get("name") or k, "declared": dec,
                         "in_product": real, "ok": dec == real,
                         "case": (v.get("case") or "").upper()[:1]})
    total = int(bj.get("count") or sum(r["declared"] for r in lib_rows))

    # 例数：按 case 字母去重（A–G）
    cases = sorted(set(r["case"] for r in lib_rows if r["case"]))

    # 知识卷（篇式练习）
    pg = _j(os.path.join(DATA, "passage", "index.json"), {}) or {}
    pg_q = sum(int((v.get("stats") or {}).get("questions") or 0) for v in pg.get("vols", []))
    pg_sec = sum(int((v.get("stats") or {}).get("lessons") or 0) for v in pg.get("vols", []))

    # 大纲（站内可勾进度的条目数，与外部课程大纲分开）
    syl = {}
    for name in ("aisec", "ict"):
        d = _j(os.path.join(DATA, "syllabus-%s.json" % name), {}) or {}
        n = 0
        for mod in d.get("modules", []):
            n += int(mod.get("count") or 0)
        syl[name] = n
    dh = _j(os.path.join(DATA, "syllabus-hcip.json"), {}) or {}
    syl["hcip"] = len(dh.get("chapters", []))

    # 应知应会知识点
    kn = _j(os.path.join(DATA, "knowledge", "index.json"), {}) or {}
    kn_items = 0
    for v in kn.get("volumes", []):
        st = v.get("stats") or {}
        kn_items += int(st.get("items") or st.get("recall") or st.get("paras") or 0)

    # 虚练（docs/l 下每关一个数字目录）
    lab = {}
    lroot = os.path.join(DOCS, "l")
    if os.path.isdir(lroot):
        for m in os.listdir(lroot):
            p = os.path.join(lroot, m)
            if os.path.isdir(p) and m not in ("index.html",):
                n = _count_dirs(p)
                if n:
                    lab[m] = n

    # 云库、链接、审核、采集、受检
    cov = (_j(os.path.join(DATA, "wps", "coverage.json"), {}) or {}).get("stats", {})
    links = _j(os.path.join(DATA, "ref", "links.json"), [])
    if isinstance(links, dict):
        links_n = len(links.get("list") or links.get("items") or [])
    elif isinstance(links, list):
        links_n = len(links)
    else:
        links_n = 0
    rv = _j(os.path.join(DATA, "ref", "review.json"), {}) or {}
    rv_n = len(rv.get("items", []))
    lv = _j(os.path.join(DATA, "live", "sources.json"), {}) or {}
    lv_n = len(lv.get("sources", lv)) if isinstance(lv, (dict, list)) else 0
    av = (_j(os.path.join(DATA, "answer-verify.json"), {}) or {}).get("stats", {})

    m = {
        "bank_total": total,
        "bank_libs": libs,
        "cases": len(cases),
        "passage_q": pg_q,
        "passage_sec": pg_sec,
        "syl_items": sum(syl.values()),
        "syl_vols": len(syl),
        "know_items": kn_items,
        "lab_levels": sum(lab.values()),
        "lab_modes": len(lab),
        "wps_dirs": int(cov.get("dirs") or 0),
        "wps_files": int(cov.get("files") or 0),
        "wps_text": int(cov.get("textFiles") or 0),
        "links": links_n,
        "review_items": rv_n,
        "live_sources": lv_n,
        "verify_total": int(av.get("total") or 0),
        "verify_doubt": int(av.get("doubt") or 0),
        "verify_platform": int(av.get("platform") or 0),
        "verify_platform_tried": int(av.get("platformTried") or 0),
    }
    return m, lib_rows, lab, syl


# ---------------- 2. 声明扫描 ----------------

# 只抓「结构性总量位置」，不抓分项（子库题数、单卷题数本来就该各不相同）。
# 一条断言要能被判成冲突，必须同时满足：位置可确定 + 单位指向全站总量。
CLAIM_PATTERNS = [
    # 全站总量只在「共 / 合计 / 总计 / 全库 / 全站」这类词附近才算总数
    (re.compile(r"(?:共|合计|总计|全库|全站|覆盖)[^。<｜|]{0,8}?([0-9]{3,5})\s*题"), "bank_total", "题量"),
    (re.compile(r"([0-9]{1,2})\s*个库"), "bank_libs", "库数"),
    (re.compile(r"(?:共|合计|总计|覆盖)[^。<｜|]{0,6}?([0-9]{1,2})\s*例"), "cases", "例数"),
    (re.compile(r"(?:共|合计|总计)[^。<｜|]{0,6}?([0-9]{1,3})\s*关"), "lab_levels", "虚练关数"),
    (re.compile(r"([0-9]{3,4})\s*(?:个)?知识点"), "know_items", "知识点数"),
]

SCAN_TARGETS = ["README.md"]

# meta 描述与统计卡片这类「唯一位置」，数字一定是全站口径，单独判
META_RX = re.compile(r'content="[^"]*?([0-9]{3,5})\s*题')
ID_RX = [("hQ", re.compile(r'id="hQ"[^>]*>([0-9]+)'), "bank_total", "题量"),
         ("hLab", re.compile(r'id="hLab"[^>]*>([0-9]+)'), "lab_levels", "虚练关数")]


def _scan_files():
    files = [os.path.join(ROOT, "README.md")] if os.path.exists(os.path.join(ROOT, "README.md")) else []
    tpl = os.path.join(ROOT, "site", "index.template.html")
    if os.path.exists(tpl):
        files.append(tpl)
    for p in [os.path.join(DOCS, "index.html")]:
        if os.path.exists(p):
            files.append(p)
    # 库页抽样 + 账本页本身不扫
    bdir = os.path.join(DOCS, "b")
    if os.path.isdir(bdir):
        for d in sorted(os.listdir(bdir))[:24]:
            p = os.path.join(bdir, d, "index.html")
            if os.path.exists(p):
                files.append(p)
    return files


def scan(m):
    """把页面里写死的数字抓出来，与账本值比对。返回冲突清单。"""
    out = []
    seen = set()
    for f in _scan_files():
        rel = os.path.relpath(f, ROOT)
        try:
            s = open(f, encoding="utf-8").read()
        except Exception:
            continue
        # 只扫可见文本与 meta，不去抓 JSON/脚本里的数字（避免噪声）
        s = re.sub(r"(?s)<script.*?</script>", " ", s)
        s = re.sub(r"(?s)<style.*?</style>", " ", s)

        def _push(key, label, val, ctx):
            truth = int(m.get(key) or 0)
            if not truth or val == truth:
                return
            sig = (rel, key, val)
            if sig in seen:
                return
            seen.add(sig)
            out.append({"file": rel, "kind": key, "label": label,
                        "written": val, "ledger": truth,
                        "context": re.sub(r"\s+", " ", ctx).strip()[:100]})

        # 1) 结构性总量位置
        for rx, key, label in CLAIM_PATTERNS:
            for mm in rx.finditer(s):
                _push(key, label, int(mm.group(1)),
                      s[max(0, mm.start() - 40):mm.end() + 20])
        # 2) meta 描述里写死的题数（唯一位置，必是全站口径）
        for mm in META_RX.finditer(s):
            _push("bank_total", "meta 题量", int(mm.group(1)),
                  s[max(0, mm.start() - 40):mm.end() + 20])
        # 3) 统计卡片 hQ / hLab 的现值
        for _id, rx, key, label in ID_RX:
            for mm in rx.finditer(s):
                _push(key, label + "（#%s）" % _id, int(mm.group(1)),
                      s[max(0, mm.start() - 30):mm.end() + 40])
    return out


# ---------------- 3. 输出 ----------------

LEDGER_KEYS = [
    ("bank_total", "题库总题数", "题", "docs/data/bank.js 的 count，与 docs/q 单题目录逐库对账"),
    ("bank_libs", "题库库数", "库", "bank.js 的 banks 键数"),
    ("cases", "题库例数", "例", "按 case 字母去重"),
    ("passage_q", "知识卷题数", "题", "data/passage/index.json 各卷 stats.questions 之和"),
    ("passage_sec", "知识卷节数", "节", "同上 stats.lessons 之和"),
    ("syl_items", "大纲条目数", "条", "三卷 syllabus 的 items/chapters 之和（站内可勾进度）"),
    ("know_items", "应知应会知识点", "条", "data/knowledge/index.json 三卷 items 之和"),
    ("lab_levels", "虚练关数", "关", "docs/l 下每关一个数字目录"),
    ("lab_modes", "虚练子模式", "个", "docs/l 下的模式目录数"),
    ("wps_dirs", "云库目录", "个", "data/wps/coverage.json stats.dirs"),
    ("wps_files", "云库文件", "个", "同上 stats.files"),
    ("links", "链接归档", "条", "data/ref/links.json"),
    ("review_items", "审核台条目", "条", "data/ref/review.json items"),
    ("live_sources", "采集源", "个", "data/live/sources.json"),
    ("verify_total", "答案受检", "题", "data/answer-verify.json stats.total"),
    ("verify_doubt", "存疑", "题", "同上 stats.doubt"),
    ("verify_platform", "平台判分", "题", "同上 stats.platform"),
]

TOKENS = """
/* ===== 字号/间距/字重/行高档位（与全站同一套，改这里不会与 normalize 脚本打架） ===== */
:root{
  --fs-1:11px; --fs-2:12px; --fs-3:13px; --fs-4:15px; --fs-5:17px; --fs-6:19px;
  --sp-1:2px; --sp-2:4px; --sp-3:6px; --sp-4:8px;
  --sp-5:10px; --sp-6:12px; --sp-7:16px; --sp-8:20px;
  --fw-1:400; --fw-2:600; --fw-3:700;
  --lh-1:1.15; --lh-2:1.3; --lh-3:1.45; --lh-4:1.6; --lh-5:1.75; --lh-6:1.9;
}
"""

CSS = """
:root{--bg:#F7F6F1;--fg:#1B1B18;--dim:#6B6B62;--line:#DEDCD2;--card:#FFF;--accent:#0E5A46;--warn:#A8541E}
html[data-theme="dark"]{--bg:#141613;--fg:#EAE8E0;--dim:#9A9A90;--line:#2E322C;--card:#1B1E1A;--accent:#7FCDB4;--warn:#E0A06A}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);
     font:var(--fs-4)/var(--lh-5) -apple-system,"Segoe UI","Microsoft YaHei",sans-serif}
.wrap{max-width:960px;margin:0 auto;padding:var(--sp-7) var(--sp-8) 80px}
h1{font-size:22px;margin:0 0 var(--sp-3);letter-spacing:-.01em}
p.lead{margin:0 0 var(--sp-8);color:var(--dim);font-size:var(--fs-3)}
h2{font-size:var(--fs-3);letter-spacing:.06em;color:var(--dim);font-weight:var(--fw-2);
   margin:30px 0 var(--sp-5);text-transform:uppercase}
table{width:100%;border-collapse:collapse;font-size:var(--fs-3);background:var(--card);
      border:1px solid var(--line);border-radius:12px;overflow:hidden}
th,td{padding:9px var(--sp-6);text-align:left;border-bottom:1px solid var(--line);vertical-align:top}
th{font-size:var(--fs-2);color:var(--dim);font-weight:var(--fw-2);background:rgba(0,0,0,.02)}
html[data-theme="dark"] th{background:rgba(255,255,255,.03)}
tr:last-child td{border-bottom:0}
td.n{font-family:ui-monospace,Consolas,monospace;text-align:right;white-space:nowrap}
td.b{font-weight:var(--fw-2);font-family:ui-monospace,Consolas,monospace}
td.note{color:var(--dim);font-size:var(--fs-2)}
.ok{color:var(--accent)}
.bad{color:var(--warn);font-weight:var(--fw-2)}
.tag{display:inline-block;font-size:var(--fs-1);padding:1px 7px;border-radius:999px;
     border:1px solid var(--line);color:var(--dim)}
p.note{font-size:var(--fs-2);color:var(--dim);margin:var(--sp-5) 0 0}
code{font-family:ui-monospace,Consolas,monospace;font-size:.92em;background:rgba(0,0,0,.04);
     padding:1px 5px;border-radius:4px}
html[data-theme="dark"] code{background:rgba(255,255,255,.07)}
.back{display:inline-block;margin-top:26px;font-size:var(--fs-3);color:var(--accent);text-decoration:none}
"""


def _esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def render(m, lib_rows, lab, syl, conflicts):
    import datetime
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")

    rows = "".join(
        "<tr><td>%s</td><td class='b'>%s</td><td>%s</td><td class='note'>%s</td></tr>"
        % (_esc(label), m.get(k, 0), _esc(unit), _esc(src))
        for k, label, unit, src in LEDGER_KEYS)

    libs = "".join(
        "<tr><td><code>%s</code></td><td>%s</td><td class='n'>%d</td><td class='n'>%d</td>"
        "<td class='%s'>%s</td></tr>"
        % (_esc(r["lib"]), _esc(r["name"]), r["declared"], r["in_product"],
           "ok" if r["ok"] else "bad", "一致" if r["ok"] else "不一致")
        for r in lib_rows)

    if conflicts:
        cf = "".join(
            "<tr><td><code>%s</code></td><td>%s</td><td class='n'>%d</td>"
            "<td class='n bad'>%d</td><td class='note'>%s</td></tr>"
            % (_esc(c["file"]), _esc(c["label"]), c["written"], c["ledger"],
               _esc(c["context"][:90]))
            for c in conflicts)
        cf_body = ("<table><tr><th>文件</th><th>断言</th><th>页面写的</th>"
                   "<th>账本值</th><th>上下文</th></tr>%s</table>"
                   "<p class='note'>这些是<b>待裁决项</b>：页面上的数字与账本不一致。"
                   "改法只有一条——把页面改成从账本取值，不要在页面里手写。</p>" % cf)
    else:
        cf_body = "<p class='note ok'>页面与账本一致，无待裁决项。</p>"

    lab_line = " · ".join("%s %d 关" % (k, v) for k, v in sorted(lab.items()))
    syl_line = " · ".join("%s %d 条" % (k, v) for k, v in sorted(syl.items()))

    return """<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>口径账本 · 灵度工坊</title>
<meta name="description" content="灵度工坊口径账本：站里每个数字的唯一归口，逐项标明实测值与算法出处，并列出页面上的待裁决项。">
<style id="lingdu-tokens">%s</style>
<style>%s</style>
</head><body><div class="wrap">
<h1>口径账本</h1>
<p class="lead">站里每个数字的唯一归口。全部现算，不手写；页面与该表不一致时，以本表为准。
生成于 %s。</p>

<h2>一、总账</h2>
<table><tr><th>口径</th><th>账本值</th><th>单位</th><th>怎么算的</th></tr>%s</table>
<p class="note">虚练分布：%s；大纲分布：%s。</p>

<h2>二、题库逐库对账（声明 vs 产物）</h2>
<table><tr><th>库</th><th>名称</th><th>声明题数</th><th>产物题目录</th><th>判定</th></tr>%s</table>
<p class="note">声明取自 <code>docs/data/bank.js</code>，产物是 <code>docs/q/&lt;库&gt;/&lt;n&gt;/</code> 的数字目录。
两边一致才说明「说多少、真有多少」。</p>

<h2>三、待裁决（页面写的 ≠ 账本）</h2>
%s

<p class="note">站里有多少，看这一页；同一个概念在哪些库、哪些题、哪几段大纲里出现，
看 <a href="./entities.html">实体索引 →</a>。</p>
<a class="back" href="../index.html">← 回首页</a>
</div>
<script>
(function(){var t=localStorage.getItem("ld.theme");if(t)document.documentElement.dataset.theme=t;})();
</script>
</body></html>""" % (TOKENS, CSS, now, rows, _esc(lab_line), _esc(syl_line), libs, cf_body)


def build(write_page=True):
    m, lib_rows, lab, syl = measure()
    conflicts = scan(m)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    payload = {"generated": __import__("datetime").datetime.now().isoformat(timespec="seconds"),
               "counts": m, "libs": lib_rows, "labs": lab, "syllabus": syl,
               "conflicts": conflicts}
    with io.open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)
    if write_page:
        os.makedirs(os.path.dirname(PAGE), exist_ok=True)
        with io.open(PAGE, "w", encoding="utf-8", newline="\n") as f:
            f.write(render(m, lib_rows, lab, syl, conflicts))
    # 给构建链用的替换表
    return m, conflicts


if __name__ == "__main__":
    m, cf = build()
    print("账本：题 %d · 库 %d · 例 %d · 卷 %d 题/%d 节 · 大纲 %d 条 · 虚练 %d 关/%d 模式"
          % (m["bank_total"], m["bank_libs"], m["cases"], m["passage_q"],
             m["passage_sec"], m["syl_items"], m["lab_levels"], m["lab_modes"]))
    print("待裁决 %d 处" % len(cf))
    for c in cf[:12]:
        print("  %-34s %s 写 %d，账本 %d" % (c["file"], c["label"], c["written"], c["ledger"]))
