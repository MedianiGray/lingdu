# -*- coding: utf-8 -*-
"""生成整卷计时模拟考：/exam/ 列表 + /exam/<id>/ 一卷一址（2026-12-26）。

卷子来源两条：
1) 自建组卷（SPECS 里写死规则）：按大纲节名从指定题库池里抽题，节分对齐 100。
2) 自带 exam 结构的库自动成卷：以后真题卷入库（带 meta.exam + paper）就自动出现在列表里，
   不用再改代码。

产物：docs/data/exam.js、docs/exam/index.html、docs/exam/<id>/index.html
跑法：python3 -X utf8 tools/build_exam.py（build_site.py 末尾会自动调）
"""
import hashlib
import json
import os
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")

# 自建组卷规则：want=目标题数（真题口径：单选 40 题、填空 40 空各 1 分），
# 现有题量不足时按实有题数折算每题分值，并在 note 里如实写明。
SPECS = [
    {
        "id": "wl3-a",
        "title": "三级网络技术 · 模拟卷 A（组卷 · 非真题）",
        "sub": "按 2025 版大纲 40 / 40 / 20 组卷：单选题、填空题、综合应用题三节分数对齐满分 100；综合应用取规划型大题（给地址块与主机数定掩码）。",
        "code": "NCRE-3-NT",
        "kind": "mock",
        "minutes": 120,
        "pass": 60,
        "note": "这份卷的结构与真题同构：单选 40 题、填空 40 空、综合应用 1 道大题（5 空 × 4 分），共 100 分、120 分钟。"
                "题目来自站内「卷结构样板」与「模块基础题」，全部不是真题原题，练的是时间分配、手算与答题节奏。",
        "sections": [
            {"name": "单项选择题", "score": 40, "want": 40, "types": ["s"], "pool": ["wl3demo", "wl3-fill"]},
            {"name": "填空题", "score": 40, "want": 40, "types": ["f"], "pool": ["wl3-fill", "wl3demo"]},
            {"name": "综合应用题", "score": 20, "want": 5, "types": ["f"], "pool": ["wl3-big", "wl3demo"]},
        ],
    },
]

RET = "../../"

def _cmd_spec(sid, letter, sk, note, bigskip=3, bigtxt=""):
    return {
        "id": sid,
        "title": "三级网络技术 · 模拟卷 %s（配置与排错 · 非真题）" % letter,
        "sub": "结构同真题，题全部取自「配置与排错」专库第 %d–%d 题：交换机/路由器命令判断 + 抓包与排障判读%s。"
               % (sk + 1, sk + 40, ("；综合应用取 " + bigtxt) if bigtxt else ""),
        "code": "NCRE-3-NT",
        "kind": "mock",
        "minutes": 120,
        "pass": 60,
        "note": note,
        "sections": [
            {"name": "单项选择题", "score": 40, "want": 40, "skip": sk, "types": ["s"], "pool": ["wl3-cmd", "wl3-fill"]},
            {"name": "填空题", "score": 40, "want": 40, "skip": sk, "types": ["f"], "pool": ["wl3-cmd", "wl3-fill"]},
            {"name": "综合应用题", "score": 20, "want": 5, "skip": bigskip,
             "types": ["f"], "pool": ["wl3-big", "wl3demo"]},
        ],
    }


SPECS_D = _cmd_spec("wl3-d", "D", 40,
                    "卷 D 取配置与排错库第 41–80 题，与卷 A/B/C 不重题；综合应用取 OSPF 单区域配置题；"
                    "命令按 H3C / VRP 通用语法，回显以考点考试环境为准，抓包按 Wireshark 显示过滤。",
                    bigskip=17, bigtxt="OSPF 单区域配置题")
SPECS_E = _cmd_spec("wl3-e", "E", 80,
                    "卷 E 取配置与排错库第 81–120 题，与前四卷不重题；综合应用取 NAT Server 对外发布题；"
                    "题目偏路由协议、生成树收敛、DHCP/ARP 防护、IPv6 与性能指标。",
                    bigskip=19, bigtxt="NAT Server 对外发布题")


# 卷 C：换成「配置与排错」池，和卷 A/B 不重题，专练 H/I 两章。
SPECS_C = {
    "id": "wl3-c",
    "title": "三级网络技术 · 模拟卷 C（配置与排错 · 非真题）",
    "sub": "结构与真题同构，题目全部来自「配置与排错」专库；综合应用取 VLAN 与 Trunk 配置题。",
    "code": "NCRE-3-NT",
    "kind": "mock",
    "minutes": 120,
    "pass": 60,
    "note": "卷 C 的题来自 wl3-cmd（H/I 章专库），与卷 A、卷 B 不重题；命令按 H3C / VRP 通用语法，"
            "回显以考点考试环境为准，抓包按 Wireshark 显示过滤。",
    "sections": [
        {"name": "单项选择题", "score": 40, "want": 40, "skip": 0, "types": ["s"], "pool": ["wl3-cmd", "wl3-fill"]},
        {"name": "填空题", "score": 40, "want": 40, "skip": 0, "types": ["f"], "pool": ["wl3-cmd", "wl3-fill"]},
        {"name": "综合应用题", "score": 20, "want": 5, "skip": 14, "types": ["f"], "pool": ["wl3-big", "wl3demo"]},
    ],
}

# 卷 B 与卷 A 同池不同题：靠 skip 跳过卷 A 用过的 40 题 / 40 空 / 第 1 道大题。
SPECS_B = {
    "id": "wl3-b",
    "title": "三级网络技术 · 模拟卷 B（组卷 · 非真题）",
    "sub": "与卷 A 同一题库池、题不重复：选择题从第 41 题起，填空题从第 41 空起；综合应用取反算型大题（给 IP 加掩码反推网络号）。",
    "code": "NCRE-3-NT",
    "kind": "mock",
    "minutes": 120,
    "pass": 60,
    "note": "结构与真题同构（40 + 40 + 20），题全部来自站内基础题与综合应用题，不是真题原题；"
            "和卷 A 不重题，两套连着做可以当一轮完整模拟。",
    "sections": [
        {"name": "单项选择题", "score": 40, "want": 40, "skip": 40, "types": ["s"], "pool": ["wl3demo", "wl3-fill"]},
        {"name": "填空题", "score": 40, "want": 40, "skip": 40, "types": ["f"], "pool": ["wl3-fill", "wl3demo"]},
        {"name": "综合应用题", "score": 20, "want": 5, "skip": 9, "types": ["f"], "pool": ["wl3-big", "wl3demo"]},
    ],
}


def short_hash(s):
    return hashlib.md5(s.encode("utf-8")).hexdigest()[:6]


def pick(payload_by_bank, spec):
    """按节抽题；返回 [(节名, 节分, [题目...], note)]。"""
    out = []
    for sec in spec["sections"]:
        cands = []
        for k in sec.get("pool", []):
            for q in payload_by_bank.get(k, []):
                if sec["name"] == "综合应用题":
                    if q.get("sec") != "综合应用题":
                        continue
                elif q.get("sec") and q.get("sec") != sec["name"]:
                    continue
                if sec.get("types") and q.get("t") not in sec["types"]:
                    continue
                cands.append(q)
        _skip = int(sec.get("skip", 0) or 0)
        # 综合应用题按大题整组取，避免半道题；skip 对综合应用按「大题」跳，不按「空」跳
        if sec["name"] == "综合应用题":
            groups, ordered = {}, []
            for q in cands:
                g = q.get("group") or ("单题%d" % q["id"])
                if g not in groups:
                    groups[g] = []
                    ordered.append(g)
                groups[g].append(q)
            ordered = ordered[_skip:]     # 卷 B 取第 2 道大题
            picked = []
            for g in ordered:
                if len(picked) + len(groups[g]) > sec["want"]:
                    break
                picked.extend(groups[g])
        else:
            cands = cands[_skip:]          # 卷 B 从第 41 题起
            seen, picked = set(), []
            for q in cands:
                if q.get("id") in seen:
                    continue
                seen.add(q.get("id"))
                picked.append(q)
                if len(picked) >= sec["want"]:
                    break
        note = ""
        if len(picked) < sec["want"]:
            note = "现有 %d 题，目标 %d 题，按实有题数折算每题分值" % (len(picked), sec["want"])
        if not picked:
            note = "这节还没题，本卷这节 0 分，先跳过"
        out.append((sec["name"], sec["score"], picked, note))
    return out


def normalize_scores(secs):
    """一节内均摊分值；若每题自带 score 且合计等于节分，则用自带分。"""
    items = []
    for name, score, picked, note in secs:
        if not picked:
            continue
        own = [q.get("score") for q in picked]
        use_own = all(isinstance(x, (int, float)) and x > 0 for x in own) and abs(sum(own) - score) < 0.01
        per = score / len(picked)
        for i, q in enumerate(picked):
            sc = own[i] if use_own else round(per, 2)
            if not use_own and i == len(picked) - 1:
                sc = round(score - round(per, 2) * (len(picked) - 1), 2)
            it = dict(q)
            it["score"] = sc
            it["sec"] = name
            items.append(it)
    return items


def spec_from_bank(k, b, arr, paper=None):
    exam = b.get("exam") or {}
    secs = []
    for s in exam.get("sections") or []:
        secs.append({"name": s.get("name"), "score": s.get("score") or 0, "want": 9999,
                     "types": None, "pool": [k]})
    pool = [q for q in arr if (paper is None or q.get("paper") == paper)]
    picked = []
    for sec in secs:
        qs = [q for q in pool if q.get("sec") == sec["name"]]
        picked.append((sec["name"], sec["score"], qs, ""))
    items = normalize_scores(picked)
    total = sum(s["score"] for s in secs)
    tag = (paper or "整库")
    return {
        "id": k + ("-" + short_hash(paper) if paper else ""),
        "title": (b.get("name") or k) + (" · " + paper if paper else ""),
        "sub": "这一份来自站内题库，题目自带卷名与节名；分值按各节满分摊到每题。",
        "code": exam.get("code") or "",
        "kind": "bank",
        "minutes": exam.get("duration") or 120,
        "pass": 60,
        "total": total,
        "note": ("题量 %d 题、" % len(items)) + ("真题卷" if tag != "整库" else "整库题") +
                ("；题目来源与版权见题库页说明。" ),
        "sections": [{"name": s["name"], "score": s["score"], "n": sum(1 for it in items if it["sec"] == s["name"]),
                      "note": ""} for s in secs],
        "items": items,
    }


HTML = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#0E5A46">
<title>__TITLE__</title>
<link rel="icon" href='__ICON__'>
<link rel="stylesheet" href="__RET__assets/exam.css">
</head>
<body data-exam="__ID__">
<header class="hd"><div class="in">
  <a class="bk" href="__RET__exam/">← 模拟考</a>
  <span class="ttl" id="ttl">__TITLE__</span>
  <span class="clock" id="clock">--:--</span>
</div><div class="bar"><i id="bar"></i></div></header>
<main class="wrap" id="app"></main>
<div class="mask" id="mask"></div>
<div class="sheet" id="sheet"></div>
<div class="ops" id="ops"></div>
<script src="__RET__data/exam.js"></script>
<script src="__RET__assets/exam.js"></script>
</body>
</html>
"""

INDEX = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#0E5A46">
<title>整卷计时模拟考 · 灵度工坊</title>
<link rel="icon" href='__ICON__'>
<link rel="stylesheet" href="../assets/exam.css">
<style>
.ex{display:block;background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px 15px;margin:10px 0;
box-shadow:0 1px 2px rgba(20,30,25,.04)}
.ex h3{margin:0 0 4px;font-size:16px}
.ex p{margin:0;font-size:13px;color:var(--sub);line-height:1.6}
.ex .kv{margin:9px 0 0}
</style>
</head>
<body>
<header class="hd"><div class="in">
  <a class="bk" href="../b/">← 题库</a>
  <span class="ttl">整卷计时模拟考</span>
  <span class="clock" style="font-size:13px;padding:7px 8px">__MIN__ 分钟</span>
</div></header>
<main class="wrap">
  <div class="card">
    <h1>按真卷节奏走一遍</h1>
    <p class="sub">题目进来多少，卷就多厚；到点自动交卷，按题型节算分，交完直接给错题和参考答案。</p>
    <div class="kv"><span>__N__ 份卷</span><span>120 分钟</span><span>40 / 40 / 20</span><span>及格 60</span></div>
    <p class="note">说明：三级网络技术的真题卷还没入库，现在的模拟卷由站内「卷结构样板」和「模块基础题」组出来，
    练的是时间分配、手算和答题节奏，不是押题。<b>题目一旦带卷名节名入库，这里会自动多出新的整卷。</b></p>
  </div>
  __LIST__
  <div style="display:flex;flex-direction:column;gap:9px;margin-top:14px">
    <a class="btn line" href="../b/">回题库目录</a>
    <a class="btn line" href="../m/vol-wl3-exam/">三级 · 考试模块与上机清单</a>
  </div>
</main>
</body>
</html>
"""

ICON = ("data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'>"
        "<rect width='32' height='32' rx='7' fill='%230E5A46'/><text x='16' y='23' font-size='19' "
        "text-anchor='middle' fill='%23FFFFFF'>灵</text></svg>")


def load_built():
    """读构建产物 docs/data/bank.js + docs/data/q/*.js（那里是合并后的全量题库）。
    build_site 跑完才有；单独调试时若不存在，退回 data/questions.json 的裸数据。"""
    qdir = os.path.join(DOCS, "data", "q")
    bjs = os.path.join(DOCS, "data", "bank.js")
    by_bank, banks = {}, {}
    if os.path.isdir(qdir) and os.path.exists(bjs):
        raw = open(bjs, encoding="utf-8").read()
        meta = json.loads(raw.split("=", 1)[1].rstrip().rstrip(";"))
        banks = meta.get("banks") or {}
        for f in sorted(os.listdir(qdir)):
            if not f.endswith(".js"):
                continue
            t = open(os.path.join(qdir, f), encoding="utf-8").read()
            i = t.index("]=") + 2
            by_bank[f[:-3]] = json.loads(t[i:].rstrip().rstrip(";"))
        return banks, by_bank
    payload = json.load(open(os.path.join(ROOT, "data", "questions.json"), encoding="utf-8"))
    for q in payload.get("questions") or []:
        by_bank.setdefault(q["b"], []).append(q)
    return payload.get("banks") or {}, by_bank


def main():
    banks, by_bank = load_built()

    exams = []

    # 1) 自建组卷
    for spec in SPECS:
        secs = pick(by_bank, spec)
        items = normalize_scores(secs)
        total = sum(sc for _n, sc, _p, _nt in secs if _p)
        exams.append({
            "id": spec["id"], "title": spec["title"], "sub": spec["sub"], "code": spec.get("code", ""),
            "kind": "mock", "minutes": spec["minutes"], "pass": spec["pass"], "total": round(total, 2),
            "note": spec["note"],
            "sections": [{"name": n, "score": s, "n": sum(1 for it in items if it["sec"] == n), "note": nt}
                         for n, s, picked, nt in secs if picked],
            "items": items,
        })

    for spec in [SPECS_B, SPECS_C, SPECS_D, SPECS_E]:
        secs = pick(by_bank, spec)
        items = normalize_scores(secs)
        total = sum(sc for _n, sc, _p, _nt in secs if _p)
        if not items:
            continue
        exams.append({
            "id": spec["id"], "title": spec["title"], "sub": spec["sub"], "code": spec.get("code", ""),
            "kind": "mock", "minutes": spec["minutes"], "pass": spec["pass"], "total": round(total, 2),
            "note": spec["note"],
            "sections": [{"name": n, "score": s, "n": sum(1 for it in items if it["sec"] == n), "note": nt}
                         for n, s, picked, nt in secs if picked],
            "items": items,
        })

    # 2) 自带 exam 结构的库自动成卷（按 paper 拆份）
    for k, b in banks.items():
        if not (b.get("exam") and b.get("exam", {}).get("sections")):
            continue
        if k == "wl3demo":
            continue  # 已进组卷池，避免重复
        arr = by_bank.get(k) or []
        if len(arr) < 3:
            continue
        papers = [p.get("name") for p in (b.get("papers") or []) if p.get("n")]
        if papers:
            for p in papers:
                exams.append(spec_from_bank(k, b, arr, p))
        else:
            exams.append(spec_from_bank(k, b, arr))

    stamp = hashlib.md5(json.dumps([e["id"] for e in exams]).encode("utf-8")).hexdigest()[:8]
    for e in exams:
        e["stamp"] = stamp

    # ---- 数据 ----
    data_dir = os.path.join(DOCS, "data")
    os.makedirs(data_dir, exist_ok=True)
    js = "window.__EXAM__=" + json.dumps({"stamp": stamp, "exams": exams}, ensure_ascii=False,
                                         separators=(",", ":")) + ";\n"
    open(os.path.join(data_dir, "exam.js"), "w", encoding="utf-8", newline="\n").write(js)

    # ---- 资产 ----
    assets = os.path.join(DOCS, "assets")
    os.makedirs(assets, exist_ok=True)
    shutil.copyfile(os.path.join(ROOT, "site", "exam.css"), os.path.join(assets, "exam.css"))
    shutil.copyfile(os.path.join(ROOT, "site", "exam.js"), os.path.join(assets, "exam.js"))

    # ---- 一卷一址 ----
    exam_root = os.path.join(DOCS, "exam")
    if os.path.isdir(exam_root):
        shutil.rmtree(exam_root)
    os.makedirs(exam_root)
    for e in exams:
        d = os.path.join(exam_root, e["id"])
        os.makedirs(d, exist_ok=True)
        html = (HTML.replace("__TITLE__", e["title"])
                    .replace("__ID__", e["id"])
                    .replace("__RET__", RET)
                    .replace("__ICON__", RET + "icon.svg"))
        open(os.path.join(d, "index.html"), "w", encoding="utf-8", newline="\n").write(html)

    # ---- 列表页 ----
    cards = []
    for e in exams:
        secs = " · ".join("%s %s分/%d题" % (s["name"], ("%g" % s["score"]), s["n"]) for s in e.get("sections") or [])
        cards.append('<a class="ex" href="./%s/"><h3>%s</h3><p>%s</p><div class="kv">'
                     '<span>%d 分钟</span><span>满分 %g</span><span>%d 题</span></div>'
                     '<p style="margin-top:8px">%s</p></a>'
                     % (e["id"], e["title"], e["sub"], e["minutes"], e["total"], len(e["items"]), secs))
    idx = (INDEX.replace("__LIST__", "".join(cards))
                .replace("__N__", str(len(exams)))
                .replace("__MIN__", str(exams[0]["minutes"] if exams else 120))
                .replace("__ICON__", "../icon.svg"))
    open(os.path.join(exam_root, "index.html"), "w", encoding="utf-8", newline="\n").write(idx)

    print("exam:", len(exams), "份卷 |", ", ".join("%s(%d题/%g分)" % (e["id"], len(e["items"]), e["total"]) for e in exams))


if __name__ == "__main__":
    main()
