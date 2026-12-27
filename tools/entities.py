# -*- coding: utf-8 -*-
"""统一实体与关系契约：把「题 / 考点 / 大纲条目 / 知识点 / 资料」串进同一个 ID 空间（2026-12-27）。

口径账本（tools/ledger.py）解决的是「站里有多少」，本脚本解决的是「同一个概念在哪些地方出现」——
也就是框架第①层：题·知识点·考纲条目·知识卷段落·资料条目 → 同一 ID 空间、可互相引用。

ID 约定（全站唯一，不新建一套 URL 体系，直接复用已有的实体页）：
    q:<库>/<题号>            题        → /q/<库>/<题号>/
    topic:<规范名>           概念簇    → 本页锚点 #t-<slug>
    syl:<卷>/<模块>/<条目>    大纲条目  → /s/<卷>/
    kn:<卷>/<节>             应知应会  → /m/vol-<卷>/
    res:link/<序号>          归档链接  → /ref/links/
    res:xpan/<包>            网盘包    → /x/<包>/

跨形态连接靠签名匹配（中文切词 + 集合重合度），不做语义模型：可解释、可复核、几秒跑完。
匹配结果只是「候选引用」，页面上标明是自动匹配，不冒充人工核定。

跑法：python3 -X utf8 tools/entities.py            # 出 JSON + 页面
      python3 -X utf8 tools/entities.py --dry      # 只看聚类质量
"""
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(DATA, "ledger", "entities.json")
PAGE = os.path.join(DOCS, "claims", "entities.html")

# 题源文件 → 库名（20 个文件，合计 7043 题，与 bank.js 的 count 一致）
Q_FILES = [
    ("hcia", "data/questions.json"),
    ("iot2026", "data/banks/iot2026.json"),
    ("ncre3neta", "data/banks/ncre3neta.json"),
    ("ncre3netb", "data/banks/ncre3netb.json"),
    ("ncre3netzt", "data/banks/ncre3netzt.json"),
    ("wl3-big", "data/banks/wl3-big.json"),
    ("wl3-cmd", "data/banks/wl3-cmd.json"),
    ("wl3-fill", "data/banks/wl3-fill.json"),
    ("wl3-ipv6", "data/banks/wl3-ipv6.json"),
    ("wl3demo", "data/banks/wl3demo.json"),
    ("basesw", "data/base-sw.json"),
    ("cloudpub", "data/cloud-bank.json"),
    ("cloudexam", "data/cloud-exam-2023.json"),
    ("cloudfinal", "data/cloud-prov-final.json"),
    ("cloudprov", "data/cloud-prov.json"),
    ("netbank", "data/net-bank.json"),
    ("ncre", "data/sets/ncre.json"),
    ("rcd", "data/sets/rcd.json"),
    ("swfinal", "data/sets/swfinal.json"),
    ("swtask3", "data/sets/swtask3.json"),
]

# 垃圾桶考点：不参与匹配，单独归到「未归类」
JUNK = {"其他", "其他考点", "未分类", "综合概念", "其他杂题"}

# 中文虚词/无信息片段，切词时剔掉
STOP = set("""与 和 的 及 等 其 之 以 对 在 是 为 了 一个 一种 相关 基本 基础 概念 技术 方法
一 二 三 四 五 六 七 八 九 十 第 章 节 项 目 类 型 者 中 上 下 内 外 个 各 该 此
""".split())


def _j(p, default=None):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return default


# 2-gram 里含这些字的直接丢（「址与」「与子」这类跨词噪声，会把覆盖率拉低）
FUNC_CH = set("与的和及之以在为了个各该此其等是")


def sig(s, depth=2):
    """中文签名：先按符号切块，块内取 2-gram（+整块），剔掉虚词与跨词噪声。返回集合。"""
    s = str(s or "")
    out = set()
    for part in re.split(r"[·•/｜|、，,（）()\[\]【】\s\-—_:：;；\"'“”]+", s):
        part = part.strip()
        if not part:
            continue
        if 2 <= len(part) <= 8 and part not in STOP:
            out.add(part)
        for i in range(len(part) - depth + 1):
            g = part[i:i + depth]
            if g in STOP or g.isdigit():
                continue
            if any(ch in FUNC_CH for ch in g):
                continue
            out.add(g)
    return out


def jac(a, b):
    """真 Jaccard（分母取并集）。用 min 作分母会让短名把长名整口吞掉，实测过。"""
    if not a or not b:
        return 0.0
    inter = len(a & b)
    return inter / float(len(a | b))


def cover(a, b):
    """覆盖率：b 里出现了 a 的多少比例（用于「考点 → 条目」这种一大一小的匹配）。"""
    if not a or not b:
        return 0.0
    return len(a & b) / float(len(a))


# ---------------- 1. 题 ----------------

def collect_q():
    rows = []
    for lib, rel in Q_FILES:
        d = _j(os.path.join(ROOT, rel), {}) or {}
        qs = d.get("questions") or d.get("items") or []
        for q in qs:
            no = q.get("no")
            if no is None:
                continue
            rows.append({"lib": lib, "no": str(no), "topic": str(q.get("topic") or "未分类").strip(),
                         "q": (q.get("q") or q.get("t") or "")[:60], "ans": str(q.get("a") or "")[:20]})
    return rows


# ---------------- 2. 考点聚类 ----------------

def cluster_topics(rows, thr=0.62):
    """同义考点归并：签名 Jaccard ≥ thr 且长度相近，才视为同一概念（并查集）。"""
    names = {}
    for r in rows:
        t = r["topic"]
        if t in JUNK:
            continue
        names.setdefault(t, sig(t))
    keys = sorted(names)
    parent = {k: k for k in keys}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            # 长度差超过 3 倍的不比，避免「IP」「IP 地址与子网划分」这种跨层级合并
            la, lb = len(a), len(b)
            if la and lb and (max(la, lb) / float(min(la, lb)) > 3):
                continue
            if jac(names[a], names[b]) >= thr:
                ra, rb = find(a), find(b)
                if ra != rb:
                    parent[rb] = ra

    groups = {}
    for k in keys:
        groups.setdefault(find(k), []).append(k)

    # 规范名：簇内题数最多的成员
    cnt = {}
    for r in rows:
        cnt[r["topic"]] = cnt.get(r["topic"], 0) + 1
    clusters = []
    for root, members in groups.items():
        members.sort(key=lambda m: -cnt.get(m, 0))
        canon = members[0]
        clusters.append({"canon": canon, "members": members,
                         "key": re.sub(r"\W+", "-", canon).strip("-").lower()})
    clusters.sort(key=lambda c: -sum(cnt.get(m, 0) for m in c["members"]))
    return clusters


# ---------------- 3. 另三边的条目 ----------------

def syl_entries():
    out = []
    for vol in ("aisec", "ict"):
        d = _j(os.path.join(ROOT, "data", "syllabus-%s.json" % vol), {}) or {}
        for mod in d.get("modules", []):
            for cat in mod.get("cats", []):
                for it in cat.get("items", []):
                    n = it.get("n") or ""
                    out.append({"id": "syl:%s/%s/%s" % (vol, mod.get("key"), n),
                                "vol": vol, "mod": mod.get("name") or mod.get("key"),
                                "cat": cat.get("name"), "n": n, "d": it.get("d") or "",
                                "href": "../s/%s/" % vol, "sig": sig(n + " " + (it.get("d") or ""))})
    d = _j(os.path.join(ROOT, "data", "syllabus-hcip.json"), {}) or {}
    for ch in d.get("chapters", []):
        out.append({"id": "syl:hcip/0/%s" % ch, "vol": "hcip", "mod": "HCIP 课程表",
                    "cat": "", "n": ch, "d": "", "href": "../s/hcip/", "sig": sig(ch)})
    return out


META_HINT = ("题量现状", "核对", "站内整理", "我的笔记", "说明", "备忘", "进度", "自检",
             "/b/", "2026-", "站内", "专库", "新增）")


def kn_entries():
    """应知应会条目。笔记型/元信息型条目（说的是「我整理到哪了」）不参与匹配。"""
    out = []
    d = _j(os.path.join(ROOT, "data", "knowledge", "index.json"), {}) or {}
    for v in d.get("volumes", []):
        vid = v.get("id")
        body = _j(os.path.join(ROOT, "data", "knowledge", "%s.json" % vid), {}) or {}
        for _si, sec in enumerate(body.get("sections", []), 1):
            sec_t = sec.get("title") or ""
            for it in sec.get("items", []):
                txt = it.get("text") or it.get("t") or ""
                head = sec_t + " " + txt[:80]
                if any(h in head for h in META_HINT):
                    continue
                out.append({"id": "kn:%s/%s" % (vid, it.get("id")), "vol": vid,
                            "volTitle": v.get("title"), "sec": sec_t,
                            "n": it.get("n") or "", "t": txt[:70],
                            "href": "../p/%s/%d/" % (vid, _si),
                            "sig": sig(txt[:120])})
    return out


def res_entries():
    out = []
    lk = _j(os.path.join(ROOT, "data", "ref", "links.json"), []) or []
    if isinstance(lk, dict):
        lk = lk.get("list") or lk.get("items") or []
    for i, x in enumerate(lk):
        out.append({"id": "res:link/%d" % i, "kind": "归档链接", "t": x.get("t") or "",
                    "meta": (x.get("a") or "") + (" · " + (x.get("c") or "") if x.get("c") else ""),
                    "href": "../ref/links/", "sig": sig((x.get("t") or "") + " " + (x.get("c") or ""))})
    xp = _j(os.path.join(ROOT, "data", "resources", "xpan.json"), {}) or {}
    for p in xp.get("packs", []):
        name = p.get("name") or p.get("title") or p.get("id") or ""
        out.append({"id": "res:xpan/%s" % (p.get("id") or p.get("slug") or name),
                    "kind": "网盘包", "t": name, "meta": p.get("files_n") and "%s 个文件" % p.get("files_n") or "",
                    "href": "../x/", "sig": sig(name)})
    return out


# ---------------- 4. 组关系 ----------------

def build_index(dry=False):
    rows = collect_q()
    clusters = cluster_topics(rows)
    syl = syl_entries()
    kn = kn_entries()
    res = res_entries()

    by_topic = {}
    for r in rows:
        by_topic.setdefault(r["topic"], []).append(r)

    out = []
    for c in clusters:
        members = []
        libs = {}
        nq = 0
        for m in c["members"]:
            qs = by_topic.get(m, [])
            nq += len(qs)
            libc = {}
            sample = {}
            for q in qs:
                libc[q["lib"]] = libc.get(q["lib"], 0) + 1
                if len(sample.setdefault(q["lib"], [])) < 6:
                    sample[q["lib"]].append(q["no"])
            for k, v in libc.items():
                libs[k] = libs.get(k, 0) + v
            members.append({"name": m, "n": len(qs),
                            "libs": [{"lib": k, "n": v} for k, v in sorted(libc.items(), key=lambda x: -x[1])],
                            "sample": sample})
        csig = set()
        for m in c["members"]:
            csig |= sig(m)

        def best(pool, topn, thr):
            scored = [(cover(csig, e["sig"]), e) for e in pool]
            scored = [x for x in scored if x[0] >= thr]
            scored.sort(key=lambda x: -x[0])
            return [{"id": e["id"], "n": e.get("n") or "", "d": e.get("d") or e.get("t") or "",
                     "where": e.get("mod") or e.get("sec") or e.get("meta") or "",
                     "href": e.get("href"), "score": round(s, 2)} for s, e in scored[:topn]]

        out.append({
            "id": "topic:%s" % c["canon"], "canon": c["canon"], "key": c["key"],
            "n_questions": nq, "n_libs": len(libs),
            "libs": [{"lib": k, "n": v} for k, v in sorted(libs.items(), key=lambda x: -x[1])],
            "members": members,
            "syllabus": best(syl, 4, 0.5),
            "knowledge": best(kn, 3, 0.62),
            "resources": best(res, 3, 0.4),
        })

    junk = [r for r in rows if r["topic"] in JUNK]
    if dry:
        print("题 %d 条 · 考点 %d 个 · 概念簇 %d 个（跨库簇 %d）"
              % (len(rows), len(by_topic), len(out), sum(1 for c in out if c["n_libs"] > 1)))
        print("未归类（垃圾桶考点）%d 题" % len(junk))
        print("大纲条目 %d · 知识点 %d · 资料 %d" % (len(syl), len(kn), len(res)))
        for c in out[:8]:
            print("  %-24s %4d 题 / %d 库 → 大纲 %d · 知识点 %d · 资料 %d"
                  % (c["canon"], c["n_questions"], c["n_libs"],
                     len(c["syllabus"]), len(c["knowledge"]), len(c["resources"])))
        return None
    return {"clusters": out, "unclassified": len(junk), "n_questions": len(rows),
            "n_syllabus": len(syl), "n_knowledge": len(kn), "n_resources": len(res)}


# ---------------- 5. 页面 ----------------

TOKENS = """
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
body{margin:0;background:var(--bg);color:var(--fg);font:var(--fs-4)/var(--lh-5) -apple-system,"Segoe UI","Microsoft YaHei",sans-serif}
.wrap{max-width:900px;margin:0 auto;padding:var(--sp-7) var(--sp-8) 80px}
h1{font-size:22px;margin:0 0 var(--sp-3);letter-spacing:-.01em}
p.lead{margin:0 0 var(--sp-6);color:var(--dim);font-size:var(--fs-3)}
h2{font-size:var(--fs-3);letter-spacing:.06em;color:var(--dim);font-weight:var(--fw-2);margin:30px 0 var(--sp-5);text-transform:uppercase}
.sum{display:flex;flex-wrap:wrap;gap:var(--sp-2) var(--sp-6);padding:var(--sp-6);border:1px solid var(--line);border-radius:12px;background:var(--card);font-size:var(--fs-3);color:var(--dim);margin-bottom:var(--sp-6)}
.sum b{color:var(--fg);font-weight:var(--fw-2);font-family:ui-monospace,Consolas,monospace}
.q{display:flex;align-items:center;gap:var(--sp-4);width:100%;padding:var(--sp-5) var(--sp-6);margin:var(--sp-2) 0;border:1px solid var(--line);border-radius:10px;background:var(--card);font:inherit;font-size:var(--fs-3);text-align:left;cursor:pointer}
.q:hover{border-color:var(--accent)}
.q .nm{font-weight:var(--fw-2);flex:1;min-width:0}
.q .n{font-family:ui-monospace,Consolas,monospace;color:var(--dim);white-space:nowrap}
.q .bar{height:4px;border-radius:2px;background:var(--accent);opacity:.35;flex:0 0 auto;min-width:8px}
.has{font-size:var(--fs-1);padding:1px 6px;border-radius:999px;border:1px solid var(--accent);color:var(--accent);white-space:nowrap}
.multi{border-color:var(--accent);border-left-width:3px}
.box{margin:0 0 var(--sp-5);padding:var(--sp-5) var(--sp-6);border:1px solid var(--line);border-radius:10px;background:var(--card);font-size:var(--fs-3)}
.box .h{font-weight:var(--fw-2);margin-bottom:var(--sp-3)}
.box .sub{color:var(--dim);font-size:var(--fs-2);margin:var(--sp-3) 0 var(--sp-2)}
.chips{display:flex;flex-wrap:wrap;gap:var(--sp-2)}
.chips a,.chips span{font-size:var(--fs-2);padding:2px 8px;border:1px solid var(--line);border-radius:999px;color:var(--dim);text-decoration:none;font-family:ui-monospace,Consolas,monospace}
.chips a:hover{color:var(--accent);border-color:var(--accent)}
ul.lnk{list-style:none;margin:0;padding:0;font-size:var(--fs-3)}
ul.lnk li{padding:var(--sp-2) 0;color:var(--dim)}
ul.lnk li b{color:var(--fg);font-weight:var(--fw-1)}
ul.lnk li a{color:var(--accent);text-decoration:none}
input#s{width:100%;padding:var(--sp-5) var(--sp-6);margin:0 0 var(--sp-5);border:1px solid var(--line);border-radius:999px;background:var(--card);color:var(--fg);font:inherit;font-size:var(--fs-3)}
input#s:focus{outline:none;border-color:var(--accent)}
p.note{font-size:var(--fs-2);color:var(--dim);margin:var(--sp-5) 0 0}
code{font-family:ui-monospace,Consolas,monospace;font-size:.92em;background:rgba(0,0,0,.04);padding:1px 5px;border-radius:4px}
html[data-theme="dark"] code{background:rgba(255,255,255,.07)}
.back{display:inline-block;margin-top:26px;font-size:var(--fs-3);color:var(--accent);text-decoration:none}
"""


def _e(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def _row(c, maxq):
    nq = c["n_questions"]
    w = max(6, int(round(80.0 * nq / maxq)))
    cls = "q multi" if c["n_libs"] > 1 else "q"
    # 少数派标记：有大纲或应知应会支撑的才打标，否则一眼全是「裸」，反而看不清
    tag = ('<span class="has">有大纲</span>' if c["syllabus"] else
           ('<span class="has">有应知应会</span>' if c["knowledge"] else ""))
    return ('<details id="t-%s"><summary class="%s">'
            '<span class="bar" style="width:%dpx"></span>'
            '<span class="nm">%s</span>%s'
            '<span class="n">%d 题 · %d 库</span></summary>'
            '<div class="box">%s</div></details>'
            % (c["key"], cls, w, _e(c["canon"]), tag, nq, c["n_libs"], _detail(c)))


def _detail(c):
    out = []
    # 成员：同一概念在不同库里的不同叫法
    mem = []
    for m in c["members"]:
        libs = "、".join("%s %d" % (x["lib"], x["n"]) for x in m["libs"])
        mem.append("<li><b>%s</b>　%s</li>" % (_e(m["name"]), _e(libs)))
    out.append('<div class="sub">同一概念的不同叫法（各库里分别叫）</div><ul class="lnk">%s</ul>' % "".join(mem))

    # 题：每库给前几个题号，直接可点
    chips = []
    for m in c["members"]:
        for lib, nos in m["sample"].items():
            for no in nos:
                chips.append('<a href="../q/%s/%s/">%s-%s</a>' % (lib, no, lib, no))
    if chips:
        out.append('<div class="sub">题（前 6 个／库，点开即该题页）</div><div class="chips">%s</div>' % "".join(chips))

    if c["syllabus"]:
        out.append('<div class="sub">大纲条目（%d）</div><ul class="lnk">%s</ul>' % (
            len(c["syllabus"]),
            "".join('<li><a href="%s">%s</a> · %s　<b>%s</b> <span style="opacity:.6">%s</span></li>'
                    % (x["href"], _e(x["where"]), _e(x["n"]), _e((x["d"] or "")[:52]), x["score"])
                    for x in c["syllabus"])))
    if c["knowledge"]:
        out.append('<div class="sub">应知应会（%d）</div><ul class="lnk">%s</ul>' % (
            len(c["knowledge"]),
            "".join('<li><a href="%s">%s</a>　%s <span style="opacity:.6">%s</span></li>'
                    % (x["href"], _e((x["where"] or "")[:26]), _e((x["d"] or "")[:56]), x["score"])
                    for x in c["knowledge"])))
    if c["resources"]:
        out.append('<div class="sub">资料（%d）</div><ul class="lnk">%s</ul>' % (
            len(c["resources"]),
            "".join('<li><a href="%s">%s</a>　%s <span style="opacity:.6">%s</span></li>'
                    % (x["href"], _e((x["where"] or "")[:20]), _e((x["d"] or "")[:52]), x["score"])
                    for x in c["resources"])))
    if not (c["syllabus"] or c["knowledge"] or c["resources"]):
        out.append('<div class="sub">这一条只有题，站内还没有对应的大纲条目、应知应会或资料——是缺口，不是匹配失败。</div>')
    return "".join(out)


def render(data):
    cs = data["clusters"]
    maxq = max(c["n_questions"] for c in cs) or 1
    multi = [c for c in cs if c["n_libs"] > 1]
    bare = [c for c in cs if not c["syllabus"] and not c["knowledge"] and not c["resources"]]

    rows = "".join(_row(c, maxq) for c in cs)
    def _agg(c):
        """跨库行里的库与题量按库聚合，别让同名多成员把同一个库重复列五遍。"""
        d = {}
        for m in c["members"]:
            for x in m["libs"]:
                d[x["lib"]] = d.get(x["lib"], 0) + x["n"]
        return "、".join("%s %d" % (k, v) for k, v in sorted(d.items(), key=lambda x: -x[1]))

    mrows = "".join(
        '<li><a href="#t-%s">%s</a>　%s　<span style="opacity:.6">%d 题</span></li>'
        % (c["key"], _e(c["canon"]), _e(_agg(c)), c["n_questions"])
        for c in multi)

    return """<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>实体索引 · 灵度工坊</title>
<meta name="description" content="灵度工坊实体索引：把题、考点、大纲条目、应知应会、资料串进同一个 ID 空间，查一个概念在哪些库、哪些题、哪几段大纲里出现。">
<style id="lingdu-tokens">%s</style>
<style>%s</style>
</head><body><div class="wrap">
<h1>实体索引</h1>
<p class="lead">查一个概念在哪些地方出现。题、考点、大纲条目、应知应会、资料用同一套 ID，跨形态互相引用；
连接靠关键词签名自动匹配，是<b>候选引用</b>，不冒充人工核定。</p>
<div class="sum">
<span>概念 <b>%d</b></span><span>跨库概念 <b>%d</b></span>
<span>题 <b>%d</b></span><span>垃圾桶考点 <b>%d</b> 题未归类</span>
<span>大纲条目 <b>%d</b></span><span>应知应会 <b>%d</b></span><span>资料 <b>%d</b></span>
<span>缺支撑（无大纲/应知应会/资料）<b>%d</b></span>
</div>

<h2>一、跨库概念</h2>
<p class="note">同一个考点在不同题库里叫法不同、题量不同。这一节把它们摆到一起，就是「口径差」清单。</p>
<ul class="lnk">%s</ul>

<h2>二、全部概念</h2>
<input id="s" type="search" placeholder="搜概念名，如 子网 / WLAN / 数据库" autocomplete="off">
<div id="ls">%s</div>
<p class="note">打<b>有大纲</b>／<b>有应知应会</b>标记的，是站内已有对应条目的少数；多数概念目前只有题，
站内还没有大纲条目、应知应会或资料——那是缺口，不是匹配失败。条目后面发灰的数字是自动匹配的覆盖率，
只表示关键词重合多少，不表示语义等价。</p>

<p class="note">站里每个数字的归口在 <a href="./index.html">口径账本 →</a>。</p>
<a class="back" href="./index.html">← 口径账本</a>
</div>
<script>
(function(){
  var t=localStorage.getItem("ld.theme"); if(t) document.documentElement.dataset.theme=t;
  var box=document.getElementById("s"), ls=document.getElementById("ls");
  if(!box||!ls) return;
  var items=[].slice.call(ls.children);
  box.addEventListener("input", function(){
    var v=box.value.trim().toLowerCase();
    items.forEach(function(el){
      var k=(el.querySelector(".nm")||{}).textContent||"";
      el.style.display=(!v || k.toLowerCase().indexOf(v)>=0)?"":"none";
    });
  });
})();
</script>
</body></html>""" % (TOKENS, CSS, len(cs), len(multi), data["n_questions"], data["unclassified"],
                        data["n_syllabus"], data["n_knowledge"], data["n_resources"],
                        len(bare), mrows, rows)


def build():
    data = build_index(dry=False)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with io.open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"generated": __import__("datetime").datetime.now().isoformat(timespec="seconds"),
                   "id_space": {"q": "q:<库>/<题号>", "topic": "topic:<规范名>",
                                "syl": "syl:<卷>/<模块>/<条目>", "kn": "kn:<卷>/<节>",
                                "res": "res:link/<序号> | res:xpan/<包>"},
                   "counts": {k: v for k, v in data.items() if k != "clusters"},
                   "clusters": data["clusters"]}, f, ensure_ascii=False, indent=1)
    os.makedirs(os.path.dirname(PAGE), exist_ok=True)
    with io.open(PAGE, "w", encoding="utf-8", newline="\n") as f:
        f.write(render(data))
    return data


if __name__ == "__main__":
    if "--dry" in sys.argv:
        build_index(dry=True)
    else:
        d = build()
        cs = d["clusters"]
        print("实体索引：%d 概念（跨库 %d）· %d 题 · 未归类 %d · 大纲 %d · 知识点 %d · 资料 %d"
              % (len(cs), sum(1 for c in cs if c["n_libs"] > 1), d["n_questions"], d["unclassified"],
                 d["n_syllabus"], d["n_knowledge"], d["n_resources"]))
        print("裸考点 %d 个" % sum(1 for c in cs if not c["syllabus"] and not c["knowledge"] and not c["resources"]))
        print("产出", os.path.relpath(OUT, ROOT), "|", os.path.relpath(PAGE, ROOT))