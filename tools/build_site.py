#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把模板、引擎、题库数据合成单文件站点 docs/index.html。"""
import json, os, datetime, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
tpl = open(os.path.join(ROOT, "site", "index.template.html"), encoding="utf-8").read().lstrip("\ufeff")
app = open(os.path.join(ROOT, "site", "app.js"), encoding="utf-8").read()
plat_path = os.path.join(ROOT, "site", "platform.js")
if os.path.exists(plat_path):
    app = open(plat_path, encoding="utf-8").read() + "\n" + app
vrp_path = os.path.join(ROOT, "site", "vrp.js")
if os.path.exists(vrp_path):
    app = app + "\n" + open(vrp_path, encoding="utf-8").read()
py_path = os.path.join(ROOT, "site", "pylab.js")
if os.path.exists(py_path):
    app = app + "\n" + open(py_path, encoding="utf-8").read()
route_path = os.path.join(ROOT, "site", "router.js")
if os.path.exists(route_path):
    app = app + "\n" + open(route_path, encoding="utf-8").read()

# 模块片段：模板里只留 <!--@mod:xxx--> 标记，正文放在 site/mods/<xxx>.html，单独维护
import re as _re
mods_dir = os.path.join(ROOT, "site", "mods")


def _mod(m):
    mid = m.group(1)
    p = os.path.join(mods_dir, mid + ".html")
    if not os.path.exists(p):
        raise SystemExit("缺模块片段：" + p)
    return open(p, encoding="utf-8").read().rstrip()


tpl = _re.sub(r"<!--@mod:([a-z0-9_]+)-->", _mod, tpl)

data = open(os.path.join(ROOT, "data", "questions.json"), encoding="utf-8").read()

if "</script" in app:
    raise SystemExit("app.js 含有 </script，不能内联")
payload = json.loads(data)  # 校验

# 期末冲刺：三门课的考点清单与自测题（data/final.json）
fin_path = os.path.join(ROOT, "data", "final.json")
if os.path.exists(fin_path):
    payload["final"] = json.load(open(fin_path, encoding="utf-8"))
    # 自测题另存一份：data/final-quiz.json 按科目 key 覆盖 quiz，题目单独维护不动考点
    fq_path = os.path.join(ROOT, "data", "final-quiz.json")
    if os.path.exists(fq_path):
        fq = json.load(open(fq_path, encoding="utf-8"))
        for s in payload["final"].get("subjects", []):
            qs = fq.get(s.get("key"))
            if qs:
                s["quiz"] = qs
        print("finalquiz:", {s["key"]: len(s.get("quiz", [])) for s in payload["final"]["subjects"]})
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    print("final:", len(payload["final"].get("subjects", [])), "科",
          sum(len(s.get("quiz", [])) for s in payload["final"].get("subjects", [])), "道自测题")

cloud_path = os.path.join(ROOT, "data", "cloud-space.json")
# 赛项大纲：云库《华为ICT大赛考试大纲》拆出的 93 个知识点
syl_path = os.path.join(ROOT, "data", "syllabus-ict.json")
if os.path.exists(syl_path):
    payload["syllabus"] = {"exams": [dict(key="ict", **json.load(open(syl_path, encoding="utf-8")))]}
    ai_path = os.path.join(ROOT, "data", "syllabus-aisec.json")
    if os.path.exists(ai_path):
        payload["syllabus"]["exams"].append(dict(key="aisec", **json.load(open(ai_path, encoding="utf-8"))))
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    print("syllabus:", [(e["key"], e["meta"]["total"]) for e in payload["syllabus"]["exams"]])
audit_path = os.path.join(ROOT, "data", "wps", "exam-audit.json")
if os.path.exists(audit_path):
    payload["examAudit"] = json.load(open(audit_path, encoding="utf-8"))
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    print("examAudit:", payload["examAudit"]["meta"]["count"], "份")
if os.path.exists(cloud_path):
    payload["cloud"] = json.load(open(cloud_path, encoding="utf-8"))
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))

# 云赛道公开练习卷：单独一份卷，并进第 5 库，不与本机考场抄录库抢 key
cb_path = os.path.join(ROOT, "data", "cloud-bank.json")
if os.path.exists(cb_path):
    cb = json.load(open(cb_path, encoding="utf-8"))
    name = cb["meta"]["name"]
    extra = []
    for q in cb["questions"]:
        item = {
            "id": 960000 + int(q["no"]), "b": "cloudpub", "bn": name, "no": q["no"],
            "t": q["t"], "q": q["q"], "o": q["o"], "a": q.get("a") or [],
            "topic": q["topic"], "tier": "g",
        }
        if q.get("flag"):
            item["tip"] = q["flag"]
        for _f in ("answerNote", "doubtNote", "dupOf", "inferred"):
            if q.get(_f):
                item[_f] = q[_f]
        extra.append(item)
    payload["questions"] = payload["questions"] + extra
    payload["banks"]["cloudpub"] = {"n": len(extra), "s": cb["stats"]["s"], "m": cb["stats"]["m"],
                                    "j": cb["stats"]["j"], "g": len(extra), "y": 0, "r": 0}
    payload["count"] = len(payload["questions"])
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    print("cloudpub:", len(extra), "题（含答案", cb["stats"]["withAnswer"], "）")

# 省赛题库三卷（云赛道 459 / 基础软件 145 / 网络赛道 1508）：各成一库，不与前面几库混 key
for fn, key, base in (("cloud-prov.json", "cloudprov", 970000), ("base-sw.json", "basesw", 980000),
                      ("net-bank.json", "netbank", 990000)):
    bp = os.path.join(ROOT, "data", fn)
    if not os.path.exists(bp):
        continue
    b = json.load(open(bp, encoding="utf-8"))
    name = b["meta"]["name"]
    extra2 = []
    for q in b["questions"]:
        item = {
            "id": base + int(q["seq"]), "b": key, "bn": name, "no": int(q["seq"]),
            "t": q["t"], "q": q["q"], "o": q["o"], "a": q.get("a") or [],
            "topic": q["topic"], "tier": "g",
        }
        if q.get("af"):
            item["af"] = q["af"]
        if q.get("tip"):
            item["tip"] = q["tip"]
        for _f in ("answerNote", "doubtNote", "dupOf", "fmt"):
            if q.get(_f):
                item[_f] = q[_f]
        extra2.append(item)
    payload["questions"] = payload["questions"] + extra2
    st = b["stats"]
    payload["banks"][key] = {"n": len(extra2), "s": st["s"], "m": st["m"], "j": st["j"],
                             "f": st.get("f", 0), "g": len(extra2), "y": 0, "r": 0}
    payload["count"] = len(payload["questions"])
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    print(key + ":", len(extra2), "题（含答案", st["withAnswer"], "，剔除", st.get("dropped", 0), "）")

# 导入库：data/banks/*.json（别的对话收集来的整套题，2026-12-25 起走这条路）
# 一份文件就是一个 tkc.bank/1：meta.key 定库键、meta.name 定库名、meta.case 定归哪一例（默认 E 我的上传）。
# 加库不再改这个脚本，投一件就跑一趟构建，独立库页 /b/<key>/ 与每题一址自动出。
_bdir = os.path.join(ROOT, "data", "banks")
if os.path.isdir(_bdir):
    _bfs = [f for f in sorted(os.listdir(_bdir)) if f.endswith(".json") and not f.startswith("_")]
    for _bi, _bf in enumerate(_bfs):
        try:
            _b = json.load(open(os.path.join(_bdir, _bf), encoding="utf-8"))
        except Exception as _e:
            print("banks/%s: 读不动，跳过（%s）" % (_bf, _e))
            continue
        _m = _b.get("meta") or {}
        _key = (_m.get("key") or "").strip()
        if not _key or _key in (payload.get("banks") or {}):
            print("banks/%s: 库键%s，跳过" % (_bf, "为空" if not _key else "与既有库撞车"))
            continue
        _nm = _m.get("name") or _key
        _base = int(_m.get("base") or (900000 + 4000 * _bi))
        _ex = []
        for _q in _b.get("questions") or []:
            if not (_q.get("q") or "").strip():
                continue
            _n = len(_ex) + 1
            _it = {
                "id": _base + int(_q.get("seq") or _n),
                "b": _key, "bn": _nm, "no": int(_q.get("seq") or _n),
                "t": _q["t"], "q": _q["q"], "o": _q.get("o") or [], "a": _q.get("a") or [],
                "topic": _q.get("topic") or "未分类", "tier": _q.get("tier") or "g",
            }
            for _f in ("af", "tip", "answerNote", "doubtNote", "fmt",
                       "paper", "sec", "score", "group"):
                if _q.get(_f):
                    _it[_f] = _q[_f]
            _ex.append(_it)
        if not _ex:
            print("banks/%s: 没有可用题，跳过" % _bf)
            continue
        payload["questions"] = payload["questions"] + _ex
        _st = {"n": len(_ex), "s": 0, "m": 0, "j": 0, "f": 0, "g": len(_ex), "y": 0, "r": 0,
               "name": _nm, "case": (_m.get("case") or "E").upper()[:1]}
        for _q in _ex:
            if _q.get("t") in _st:
                _st[_q["t"]] += 1
        _exm = _m.get("exam")
        if isinstance(_exm, dict) and _exm:
            _st["exam"] = _exm
        if any(q.get("paper") for q in _ex):
            _pp = []
            for _q in _ex:
                _pk = _q.get("paper") or ""
                if _pp and _pp[-1]["name"] == _pk:
                    _pp[-1]["n"] += 1
                elif _pk not in [x["name"] for x in _pp]:
                    _pp.append({"name": _pk, "n": 1})
                else:
                    [x for x in _pp if x["name"] == _pk][0]["n"] += 1
            _st["papers"] = _pp
        payload["banks"][_key] = _st
        payload["count"] = len(payload["questions"])
        data = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
        print("banks/%s: 入库 %d 题（第 %s 例）" % (_bf, len(_ex), _st["case"]))

# 云赛道省赛初赛真卷 60 题（官方平台逐题判分采集，2026-12-01 实测）
cx_path = os.path.join(ROOT, "data", "cloud-exam-2023.json")
if os.path.exists(cx_path):
    cx = json.load(open(cx_path, encoding="utf-8"))
    name = cx["meta"]["name"]
    extra3 = []
    for q in cx["questions"]:
        item = {
            "id": 1010000 + int(q["no"]), "b": "cloudexam", "bn": name, "no": int(q["no"]),
            "t": q["t"], "q": q["q"], "o": q["o"], "a": q.get("a") or [],
            "topic": q["topic"], "tier": q.get("tier", "g"), "src": q.get("src"),
            "platform": q.get("platform"),
            "docVerify": q.get("docVerify"),
        }
        if q.get("af"):
            item["af"] = q["af"]
        if q.get("tip"):
            item["tip"] = q["tip"]
        extra3.append(item)
    payload["questions"] = payload["questions"] + extra3
    st = cx["stats"]
    payload["banks"]["cloudexam"] = {"n": len(extra3), "s": st["s"], "m": st["m"], "j": st["j"], "f": 0,
                                    "g": st.get("platformRight", 0), "y": st.get("platformWrong", 0), "r": 0}
    payload["count"] = len(payload["questions"])
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    print("cloudexam:", len(extra3), "题（平台判对", st["platformRight"], "/ 判错", st["platformWrong"], "）")

# 云赛道省复赛样题 150 题（936 分通过那套，截图逐题转录，离线复核非平台判分）
cf_path = os.path.join(ROOT, "data", "cloud-prov-final.json")
if os.path.exists(cf_path):
    cf = json.load(open(cf_path, encoding="utf-8"))
    name = cf["meta"]["name"]
    extra4 = []
    for q in cf["questions"]:
        item = {
            "id": 1020000 + int(q["seq"]), "b": "cloudfinal", "bn": name, "no": int(q["seq"]),
            "t": q["t"], "q": q["q"], "o": q["o"], "a": q.get("a") or [],
            "topic": q["topic"], "tier": "g",
        }
        if q.get("af"):
            item["af"] = q["af"]
        if q.get("tip"):
            item["tip"] = q["tip"]
        extra4.append(item)
    payload["questions"] = payload["questions"] + extra4
    st = cf["stats"]
    payload["banks"]["cloudfinal"] = {"n": len(extra4), "s": st["s"], "m": st["m"], "j": st["j"],
                                      "f": st.get("f", 0), "g": len(extra4), "y": 0, "r": 0}
    payload["count"] = len(payload["questions"])
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    print("cloudfinal:", len(extra4), "题（离线答案，含答案", st["withAnswer"], "）")

# 上传套（用户每一次上传的习题集）：一套一库，独立成例，不与既有库合并
sets_dir = os.path.join(ROOT, "data", "sets")
if os.path.isdir(sets_dir):
    sidx_p = os.path.join(sets_dir, "index.json")
    if os.path.exists(sidx_p):
        sidx = json.load(open(sidx_p, encoding="utf-8"))
        xchk_p = os.path.join(sets_dir, "crosscheck.json")
        xchk = json.load(open(xchk_p, encoding="utf-8")) if os.path.exists(xchk_p) else {}
        sets_meta, order = [], 0
        for s in sidx.get("sets", []):
            sp = os.path.join(sets_dir, s["key"] + ".json")
            if not os.path.exists(sp):
                continue
            sd = json.load(open(sp, encoding="utf-8"))
            base = 1030000 + order * 5000
            order += 1
            got = []
            for q in sd["questions"]:
                item = {
                    "id": base + int(q["no"]), "b": s["key"], "bn": sd["meta"]["name"],
                    "no": int(q["no"]), "t": q["t"], "q": q["q"], "o": q["o"],
                    "a": q.get("a") or [], "topic": q.get("topic") or "其他", "tier": "g",
                    "setKey": s["key"], "setName": sd["meta"]["name"],
                    "setDate": sd["meta"]["uploaded"], "setSrc": sd["meta"]["source"],
                }
                for _f in ("answerNote", "doubtNote", "dupOf", "inferred", "tip", "af", "fmt"):
                    if q.get(_f):
                        item[_f] = q[_f]
                # 套题自带的逐题解析（云库里抽出来的题多半带原文解析）
                if q.get("ex"):
                    item["ex"] = q["ex"]
                xs = (xchk.get("q") or {}).get(s["key"] + ":" + str(q["no"]))
                if xs:
                    item["xv"] = xs
                got.append(item)
            payload["questions"] = payload["questions"] + got
            st = sd["stats"]
            payload["banks"][s["key"]] = {"n": len(got), "s": st["s"], "m": st["m"], "j": st["j"],
                                          "f": st.get("f", 0), "g": len(got), "y": 0, "r": 0}
            payload["count"] = len(payload["questions"])
            sets_meta.append({"key": s["key"], "name": sd["meta"]["name"],
                              "source": sd["meta"]["source"], "uploaded": sd["meta"]["uploaded"],
                              "case": s.get("case") or sd["meta"].get("case") or "",
                              "stats": st})
            print("set " + s["key"] + ":", len(got), "题（", sd["meta"]["uploaded"], "）")
        payload["sets"] = sets_meta
        if xchk:
            payload["xcheck"] = xchk.get("meta") or {}
            print("  双版比对:", len((xchk.get("q") or {})), "条已标记")
            # 反向标记：既有库里同一道题也挂上「另有转录答案不同」，练旧库时不会踩到暗坑
            bmap = {}
            for it in payload["questions"]:
                if it.get("setKey"):
                    continue
                bmap.setdefault(str(it.get("b")) + ":" + str(it.get("no")), it)
            rc = 0
            for k, v in (xchk.get("q") or {}).items():
                sk, sno = k.split(":")
                tgt = bmap.get(str(v.get("bank")) + ":" + str(v.get("no")))
                if not tgt:
                    continue
                sq = None
                for it in payload["questions"]:
                    if it.get("setKey") == sk and str(it.get("no")) == sno:
                        sq = it
                        break
                tgt["xv"] = {"bank": sk, "no": sno, "r": v.get("r"),
                             "a": (sq or {}).get("a") or [],
                             "state": v.get("state"),
                             "setName": (sq or {}).get("setName", sk)}
                rc += 1
            print("  反向标记:", rc, "题")
        data = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))

# 参考解析：按 库:题号 挂到题上，逐题真解析（不是模板拼句）
ex_path = os.path.join(ROOT, "data", "explain.json")
if os.path.exists(ex_path):
    ex = json.load(open(ex_path, encoding="utf-8"))
    hit = 0
    cov = {}
    for it in payload["questions"]:
        k = str(it.get("b")) + ":" + str(it.get("no"))
        e = ex.get(k)
        tot = cov.setdefault(it.get("b"), [0, 0])
        tot[1] += 1
        if isinstance(e, dict) and e.get("w"):
            it["ex"] = {"w": e.get("w", ""), "d": e.get("d", ""), "s": e.get("s", "")}
            tot[0] += 1
            hit += 1
    for b in sorted(cov):
        got, allq = cov[b]
        payload["banks"].setdefault(b, {})["ex"] = got
        print("  解析覆盖 %-11s %d/%d" % (b, got, allq))
    print("解析:", hit, "题命中 /", len(ex), "条解析")

# 云赛道考场实测：只存平台报告页给得出口径与战绩，不含题原文
ce_path = os.path.join(ROOT, "data", "cloud-exam.json")
if os.path.exists(ce_path):
    payload["exam"] = json.load(open(ce_path, encoding="utf-8"))
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    best = max((r.get("score") or 0) for r in payload["exam"]["records"])
    print("cloudexam: 记录", len(payload["exam"]["records"]), "最高", best)

# 云赛道真题考场：三场真实考试的战绩与次数口径（题原文另存 cloud-exam-2023.json）
cr_path = os.path.join(ROOT, "data", "cloud-exam-2023-runs.json")
if os.path.exists(cr_path):
    payload["examruns"] = json.load(open(cr_path, encoding="utf-8"))
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    print("examruns: 场次", len(payload["examruns"]["records"]),
          "最高", max((r.get("score") or 0) for r in payload["examruns"]["records"]))

# 资源平台：链接 / 实验手册 / 文档 / 图片题库统一资源层
res_path = os.path.join(ROOT, "data", "resources.json")
if os.path.exists(res_path):
    payload["resources"] = json.load(open(res_path, encoding="utf-8"))
    # 网盘里的那几包：清单跟主页一起发，省一次请求
    xp_path = os.path.join(ROOT, "data", "resources", "xpan.json")
    if os.path.exists(xp_path):
        payload["xpan"] = json.load(open(xp_path, encoding="utf-8"))
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    print("resources:", payload["resources"]["stats"],
          "| xpan:", (payload.get("xpan") or {}).get("stats"))

# 网盘清单快照（纯文本，站内点开就能读当时看到的列表）
xp_raw_src = os.path.join(ROOT, "data", "resources", "xpan-raw")
xp_raw_dst = os.path.join(ROOT, "docs", "data", "resources", "xpan-raw")
if os.path.isdir(xp_raw_src):
    if os.path.isdir(xp_raw_dst):
        shutil.rmtree(xp_raw_dst)
    shutil.copytree(xp_raw_src, xp_raw_dst)
    print("xpan-raw:", len(os.listdir(xp_raw_dst)), "份清单原文")

# 校内入口与三份清单原文（drives.json + raw/），站内直接读，不依赖云库
dr_src_json = os.path.join(ROOT, "data", "resources", "drives.json")
dr_dst_json = os.path.join(ROOT, "docs", "data", "resources", "drives.json")
if os.path.exists(dr_src_json):
    os.makedirs(os.path.dirname(dr_dst_json), exist_ok=True)
    shutil.copy2(dr_src_json, dr_dst_json)
dr_raw_src = os.path.join(ROOT, "data", "resources", "raw")
dr_raw_dst = os.path.join(ROOT, "docs", "data", "resources", "raw")
if os.path.isdir(dr_raw_src):
    if os.path.isdir(dr_raw_dst):
        shutil.rmtree(dr_raw_dst)
    shutil.copytree(dr_raw_src, dr_raw_dst)
    _dj = os.path.join(ROOT, "data", "resources", "drives.json")
    _ds = json.load(open(_dj, encoding="utf-8")).get("stats", {}) if os.path.exists(_dj) else {}
    print("drives:", _ds.get("school", 0), "个校内入口 ·", _ds.get("misc", 0), "个常用 ·",
          len(os.listdir(dr_raw_dst)), "份清单原文")

# WPS 班级云库索引：目录与文件逐层抓取，站内可搜、可跳回云库
wps_path = os.path.join(ROOT, "data", "wps", "library.json")
if os.path.exists(wps_path):
    payload["wps"] = json.load(open(wps_path, encoding="utf-8"))
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    st = payload["wps"]["stats"]
    print("wps:", st["dirs"], "目录 /", st["files"], "文件")

# WPS 二级上机 16 套（云库 练习WPS 那一支，参考答案正文已抽成本地文本）
w2_path = os.path.join(ROOT, "data", "wps2", "catalog.json")
if os.path.exists(w2_path):
    payload["wps2"] = json.load(open(w2_path, encoding="utf-8"))
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    print("wps2:", payload["wps2"]["stats"]["sets"], "套 /", payload["wps2"]["stats"]["files"], "份参考答案")
u2_path = os.path.join(ROOT, "data", "wps2", "units.json")
if os.path.exists(u2_path) and "wps2" in payload:
    payload["wps2"]["units"] = json.load(open(u2_path, encoding="utf-8"))
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    print("wps2 units:", len(payload["wps2"]["units"]["units"]), "个")
s2_path = os.path.join(ROOT, "data", "wps2", "steps.json")
if os.path.exists(s2_path) and "wps2" in payload:
    payload["wps2"]["steps"] = json.load(open(s2_path, encoding="utf-8"))
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    print("wps2 steps:", payload["wps2"]["steps"]["stats"]["n"], "题")
cov_path = os.path.join(ROOT, "data", "wps", "coverage.json")
if os.path.exists(cov_path):
    payload["wpsCover"] = json.load(open(cov_path, encoding="utf-8"))
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    print("wpsCover:", payload["wpsCover"]["stats"]["files"], "份文件 /",
          payload["wpsCover"]["stats"]["textOk"], "份可读 /",
          payload["wpsCover"]["stats"]["textEmpty"], "份抽不出 /",
          payload["wpsCover"]["stats"]["binary"], "份非文本")

# 云库正文层：文件已抽成本地纯文本，站内直接读、直接搜，不再只是外链
wt_idx = os.path.join(ROOT, "data", "wps", "text-index.json")
wt_dir = os.path.join(ROOT, "data", "wps", "text")
wt_out = os.path.join(ROOT, "docs", "data", "wps")
if os.path.exists(wt_idx):
    widx = json.load(open(wt_idx, encoding="utf-8"))
    slim = [{"id": r["id"], "n": r["n"], "p": r.get("p", ""), "e": r.get("e", ""),
             "chars": r.get("chars", 0), "topic": r.get("topic", ""),
             "ok": bool(r.get("ok")), "note": r.get("note", "")} for r in widx["items"]]
    payload["wpsText"] = {"schema": widx.get("schema"), "note": widx.get("note"),
                          "stats": widx.get("stats"), "items": slim}
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    if os.path.isdir(wt_out):
        shutil.rmtree(wt_out)
    os.makedirs(wt_out)
    allmap = {}
    for fn in os.listdir(wt_dir):
        if not fn.endswith(".json"):
            continue
        j = json.load(open(os.path.join(wt_dir, fn), encoding="utf-8"))
        json.dump(j, open(os.path.join(wt_out, fn), "w", encoding="utf-8"),
                  ensure_ascii=False, separators=(",", ":"))
        # 搜正文只带前 8 万字：表格答案类的数据量能到几百万字，整份塞进 all.json 会拖垮首屏
        t = j.get("text", "")
        allmap[str(j["id"])] = {"n": j["n"], "p": j.get("p", ""), "text": t[:80000],
                               "chars": j.get("chars", len(t)), "trunc": len(t) > 80000}
    json.dump(allmap, open(os.path.join(wt_out, "all.json"), "w", encoding="utf-8"),
              ensure_ascii=False, separators=(",", ":"))
    print("wpsText:", len(slim), "份（抽到字", sum(1 for r in slim if r["ok"]), "份 /",
          round(sum(r["chars"] for r in slim) / 10000.0, 1), "万字）",
          "| all.json", round(os.path.getsize(os.path.join(wt_out, "all.json")) / 1048576.0, 2), "MB")

# 答案验证分层：doubt 存疑清单，platform 状态由前端回填
verify_path = os.path.join(ROOT, "data", "answer-verify.json")
if os.path.exists(verify_path):
    payload["verify"] = json.load(open(verify_path, encoding="utf-8"))
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    print("verify: 存疑", payload["verify"]["stats"]["doubt"])

# 答案溯源账本：文档原答案 vs 站内当前答案，差一条就得在界面上标一条
asrc_path = os.path.join(ROOT, "data", "answer-source.json")
if os.path.exists(asrc_path):
    asrc = json.load(open(asrc_path, encoding="utf-8"))
    amap = {}
    for it in payload["questions"]:
        rec = (asrc.get("map") or {}).get(str(it.get("id")))
        if rec:
            amap[str(it.get("id"))] = rec
    payload["answerSource"] = {"meta": asrc.get("meta") or {}, "map": amap}
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    print("answerSource:", len(amap), "题答案与文档不一致（账本内", len(asrc.get("map") or {}), "条）")

# 学习记录：实操沉淀成可检索条目（命令可复制、可跳回题库）
notes_path = os.path.join(ROOT, "data", "notes", "notes.json")
if os.path.exists(notes_path):
    payload["notes"] = json.load(open(notes_path, encoding="utf-8"))
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    print("notes:", len(payload["notes"]["items"]), "条 ·", len(payload["notes"]["tracks"]), "栏")

# 知识卷按需加载：只有卷 JSON 发布到站点，不内联进首页（长文卷十几万字）
kn_src = os.path.join(ROOT, "data", "knowledge")
kn_dst = os.path.join(ROOT, "docs", "data", "knowledge")
if os.path.isdir(kn_src):
    if os.path.isdir(kn_dst):
        shutil.rmtree(kn_dst)
    os.makedirs(kn_dst)
    for name in os.listdir(kn_src):
        src = os.path.join(kn_src, name)
        if os.path.isfile(src) and name.endswith(".json"):
            shutil.copyfile(src, os.path.join(kn_dst, name))
    idx = os.path.join(kn_dst, "index.json")
    if os.path.exists(idx):
        print("volumes:", len(json.load(open(idx, encoding="utf-8")).get("volumes", [])))

# 应知应会知识点卡：按库发布，进背诵模块时再取（132 张卡约 80KB，不占首屏）
kn2_src = os.path.join(ROOT, "data", "know")
kn2_dst = os.path.join(ROOT, "docs", "data", "know")
if os.path.isdir(kn2_src):
    if os.path.isdir(kn2_dst):
        shutil.rmtree(kn2_dst)
    os.makedirs(kn2_dst)
    for name in os.listdir(kn2_src):
        src = os.path.join(kn2_src, name)
        if os.path.isfile(src) and name.endswith(".json"):
            shutil.copyfile(src, os.path.join(kn2_dst, name))
    ki = os.path.join(kn2_dst, "index.json")
    if os.path.exists(ki):
        payload["know"] = json.load(open(ki, encoding="utf-8"))
        print("know:", sum(l.get("count", 0) for l in payload["know"].get("libraries", [])), "张卡")

# 篇式练习（一节知识点 + 本节配套题）：按卷发布，打开时才取
pg_src = os.path.join(ROOT, "data", "passage")
pg_dst = os.path.join(ROOT, "docs", "data", "passage")
if os.path.isdir(pg_src):
    if os.path.isdir(pg_dst):
        shutil.rmtree(pg_dst)
    os.makedirs(pg_dst)
    for name in os.listdir(pg_src):
        src = os.path.join(pg_src, name)
        if os.path.isfile(src) and name.endswith(".json"):
            shutil.copyfile(src, os.path.join(pg_dst, name))
    pi = os.path.join(pg_dst, "index.json")
    if os.path.exists(pi):
        _pv = json.load(open(pi, encoding="utf-8")).get("vols", [])
        print("passage:", len(_pv), "卷 ·", sum(v.get("stats", {}).get("questions", 0) for v in _pv), "题")

# 网安大纲：116KB 节点表 + 平台清单 + 外部原文存档，进模块时才取
sc_src = os.path.join(ROOT, "data", "security")
sc_dst = os.path.join(ROOT, "docs", "data", "security")
if os.path.isdir(sc_src):
    if os.path.isdir(sc_dst):
        shutil.rmtree(sc_dst)
    shutil.copytree(sc_src, sc_dst)  # 连 raw/ 一起放进来：原文要在站内能读到
    _oi = os.path.join(sc_dst, "outline.json")
    if os.path.exists(_oi):
        _od = json.load(open(_oi, encoding="utf-8"))
        print("security:", _od.get("stats", {}).get("phases", 0), "阶段 ·",
              _od.get("stats", {}).get("modules", 0), "模块 ·",
              _od.get("stats", {}).get("topics", 0), "知识点")
    _ai = os.path.join(sc_dst, "archive.json")
    if os.path.exists(_ai):
        _ad = json.load(open(_ai, encoding="utf-8"))
        print("archive:", _ad.get("stats", {}).get("items", 0), "条存档 ·",
              _ad.get("stats", {}).get("raw", 0), "份原文 ·", _ad.get("fetched", ""))

# 云盘资料清单：云库里挖出来的网盘分享，一份 json 就够
cl_src = os.path.join(ROOT, "data", "cloud")
cl_dst = os.path.join(ROOT, "docs", "data", "cloud")
if os.path.isdir(cl_src):
    if os.path.isdir(cl_dst):
        shutil.rmtree(cl_dst)
    shutil.copytree(cl_src, cl_dst)
    _cli = os.path.join(cl_dst, "links.json")
    if os.path.exists(_cli):
        _cld = json.load(open(_cli, encoding="utf-8"))
        print("cloud:", _cld.get("stats", {}).get("items", 0), "条分享 ·",
              _cld.get("stats", {}).get("sources", 0), "份来源")

# 三家机构的公开页存档：整页 html + 抽出的 txt，站内直接读
vd_src = os.path.join(ROOT, "data", "vendors")
vd_dst = os.path.join(ROOT, "docs", "data", "vendors")
if os.path.isdir(vd_src):
    if os.path.isdir(vd_dst):
        shutil.rmtree(vd_dst)
    shutil.copytree(vd_src, vd_dst)
    _vj = os.path.join(vd_dst, "vendors.json")
    if os.path.exists(_vj):
        _vd = json.load(open(_vj, encoding="utf-8"))
        print("vendors:", len(_vd.get("vendors", [])), "家 ·",
              _vd.get("stats", {}).get("ok", 0), "个页面已存档 ·", _vd.get("updated", ""))

html = tpl.replace("__BUILD_DATE__", datetime.date.today().isoformat())
out = os.path.join(ROOT, "docs", "index.html")

# ---- 拆文件：样式 / 脚本 / 题库数据各自成文件，index.html 只留骨架 ----
# 单文件时代一个 index.html 2.3M 字符，改一行样式也要重建整页；现在三样独立发、可缓存。
import hashlib


def v_of(s):
    return hashlib.md5(s.encode("utf-8")).hexdigest()[:10]


assets = os.path.join(ROOT, "docs", "assets")
os.makedirs(assets, exist_ok=True)
css = open(os.path.join(ROOT, "site", "app.css"), encoding="utf-8").read()
open(os.path.join(assets, "app.css"), "w", encoding="utf-8", newline="\n").write(css)
open(os.path.join(assets, "app.js"), "w", encoding="utf-8", newline="\n").write(app)

# ---- 首屏只留目录，题库按库切分（2026-12-20）----
# 原来 data/bank.js 把 3095 道题连同全部元信息一次塞给首屏（3.1MB / gzip 673KB），
# 而首页真正要用的只有各库题数与统计。现在首屏只带 meta + 统计，
# 进哪一库、点哪套题时再按库取 data/q/<库>.js。
allq = payload["questions"]
site_sets = {s["key"]: s for s in (payload.get("sets") or [])}


def bank_case(k, given=""):
    if given:
        return str(given).upper()[:1]
    s = site_sets.get(k)
    if s and s.get("case"):
        return s["case"]
    if k == "netbank":
        return "D"
    if k == "basesw":
        return "C"
    if k == "cloud" or str(k).startswith("cloud"):
        return "B"
    if s:
        return "E"
    return "A"


bybank = {}
for q in allq:
    bybank.setdefault(q["b"], []).append(q)

for k, b in (payload.get("banks") or {}).items():
    arr = bybank.get(k) or []
    b["name"] = (arr[0].get("bn") if arr else "") or (site_sets.get(k, {}).get("name") or k)
    b["case"] = bank_case(k, b.get("case"))

stats = {
    "total": len(allq),
    "fill": sum(1 for q in allq if q.get("t") == "f"),
    "noKey": sum(1 for q in allq if not (q.get("a") or [])),
    "ex": sum(1 for q in allq if isinstance(q.get("ex"), dict) and q["ex"].get("w")),
    "cases": {},
}
_bks = payload.get("banks") or {}
for k, arr in bybank.items():
    c = bank_case(k, (_bks.get(k) or {}).get("case"))
    stats["cases"][c] = stats["cases"].get(c, 0) + len(arr)
payload["stats"] = stats

idr = []
for k, arr in bybank.items():
    ids = [int(q["id"]) for q in arr if str(q.get("id", "")).isdigit()]
    if ids:
        idr.append([k, min(ids), max(ids)])
payload["idr"] = sorted(idr, key=lambda r: r[1])

qdir = os.path.join(ROOT, "docs", "data", "q")
if os.path.isdir(qdir):
    shutil.rmtree(qdir)
os.makedirs(qdir)
for k, arr in bybank.items():
    js = 'window.__BANK_PARTS__=window.__BANK_PARTS__||{};window.__BANK_PARTS__[%s]=%s;\n' % (
        json.dumps(k, ensure_ascii=False), json.dumps(arr, ensure_ascii=False, separators=(",", ":")))
    open(os.path.join(qdir, k + ".js"), "w", encoding="utf-8", newline="\n").write(js)

slim = dict(payload)
slim["questions"] = []
slim_data = json.dumps(slim, ensure_ascii=False, separators=(",", ":"))
bank_js = "window.__BANK_DATA__=" + slim_data + ";\n"
open(os.path.join(ROOT, "docs", "data", "bank.js"), "w", encoding="utf-8", newline="\n").write(bank_js)

html = (html.replace("__CSS_V__", v_of(css))
            .replace("__APP_V__", v_of(app))
            .replace("__DATA_V__", v_of(slim_data)))
open(out, "w", encoding="utf-8", newline="\n").write(html)
print("index.html: %d 字节 | assets/app.js %d | data/bank.js %d | 题库分片 %d 个"
      % (os.path.getsize(out), os.path.getsize(os.path.join(assets, "app.js")),
         os.path.getsize(os.path.join(ROOT, "docs", "data", "bank.js")), len(bybank)))
print("bytes:", os.path.getsize(out), "questions:", len(allq), "| 首屏 data/bank.js 省掉",
      round((len(data) - len(slim_data)) / 1048576.0, 2), "MB")

# ---- 每库一条独立网址（2026-12-21）----
# GitHub Pages 是纯静态，不能做服务端重写；于是给每个子题库复制一份页面骨架，
# 只多注入一个入口变量。打开 /b/<库>/ 就直接落进那一库，URL 稳定、可收藏、可分享，
# 每个页面标题也是库名（分享出去显示的是"HCIA-AI 题库"而不是整站）。
# 引用路径全部抬两级（../../），页面在 /b/<库>/index.html。
import re as _re_ent
import shutil as _sh_ent

broot = os.path.join(ROOT, "docs", "b")
if os.path.isdir(broot):
    _sh_ent.rmtree(broot)
os.makedirs(broot)

ent_rows = []
for k, b in (payload.get("banks") or {}).items():
    bn = b.get("name") or k
    n = b.get("n") or 0
    if not n:
        continue
    d = os.path.join(broot, k)
    os.makedirs(d)
    _mods = len(set(((q.get("topic") or "").strip() or "未分类") for q in (bybank.get(k) or [])))
    if k == "wl3demo" or n < 12 or _mods < 2:
        _mods = 0
    page = _re_ent.sub(r'(src|href)="(assets|data|tts)/', r'\1="../../\2/', html)
    page = page.replace("<title>灵度工坊 · 题库与期末</title>",
                        "<title>%s · 灵度工坊题库</title>" % bn)
    page = (page.replace('href="manifest.webmanifest"', 'href="../../manifest.webmanifest"')
                .replace('href="icon.svg"', 'href="../../icon.svg"')
                .replace('href="./', 'href="../../'))
    # 入口变量必须排在 app.js 之前：app.js 一执行就会读它
    page = page.replace('<script src="../../assets/app.js',
                        '<script>window.__LD_ENTRY__={bank:%s};</script>\n<script src="../../assets/app.js'
                        % json.dumps(k), 1)
    page = page.replace("</body>",
                        '<script>if(!window.__LD_ENTRY__){window.__LD_ENTRY__={bank:%s};}</script>\n</body>'
                        % json.dumps(k))
    if _mods:
        # 库内模块目录入口（2026-12-26）：左下角小胶囊，不挡刷题区的主操作
        page = page.replace("</body>",
            '<a id="modentry" href="./t/" style="position:fixed;left:12px;bottom:14px;z-index:2147483000;'
            'padding:8px 13px;border-radius:999px;background:#0E5A46;color:#fff;font-size:12.5px;'
            'text-decoration:none;box-shadow:0 4px 14px rgba(14,90,70,.28);opacity:.94">'
            '按模块看（%d）</a>\n</body>' % _mods)
    open(os.path.join(d, "index.html"), "w", encoding="utf-8", newline="\n").write(page)
    _exm = b.get("exam") or {}
    _line = ""
    if isinstance(_exm, dict) and _exm:
        _secs = [str((x or {}).get("name") or "") + (" %s 分" % (x.get("score"),) if (x or {}).get("score") else "")
                 for x in (_exm.get("sections") or [])]
        _line = " · ".join([x for x in [
            ("%s 分钟" % _exm.get("duration")) if _exm.get("duration") else "",
            ("满分 %s" % _exm.get("total")) if _exm.get("total") else "",
            " / ".join([t for t in _secs if t]),
        ] if x])
    ent_rows.append((k, bn, n, b.get("case") or "", _line, _mods))

# /b/ 目录页：大分类 + 小模块 + 即时搜索（模板在 site/bank_dir.html）
ent_rows.sort(key=lambda r: (-r[2]))
CASE_TXT = {"A": "第一例 · HCIA-AI", "B": "第二例 · 云赛道", "C": "第三例 · 基础软件",
            "D": "第四例 · 网络赛道", "E": "我的上传", "F": "第五例 · 入党积极分子",
            "G": "第六例 · 计算机二级"}

kn_stats = {}
for _kid in ("hist-gangyao", "mao-articles"):
    _p = os.path.join(ROOT, "data", "knowledge", _kid + ".json")
    if os.path.exists(_p):
        _j = json.load(open(_p, encoding="utf-8"))
        _s = _j.get("stats") or {}
        if _kid == "hist-gangyao":
            kn_stats[_kid] = {"line": "%d 章 · %d 条" % (_s.get("sections", 0), _s.get("items", 0))}
        else:
            kn_stats[_kid] = {"line": "%d 篇 · %d 段" % (_s.get("articles", 0), _s.get("paras", 0))}

import sys as _sys
_sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_bank_dir import build as _build_bank_dir

idx = _build_bank_dir(ent_rows, CASE_TXT, kn_stats)
open(os.path.join(broot, "index.html"), "w", encoding="utf-8", newline="\n").write(idx)
print("独立库页: %d 个（docs/b/<库>/index.html）+ 目录页（分组版）" % len(ent_rows))

# ---- 库内「大分类 → 小模块」独立页（2026-12-26）----
# 每库按 topic 再切一层：/b/<库>/t/ 模块目录 + /b/<库>/t/<slug>/ 模块题面页。
# 放在独立库页之后跑：bro 会被上面 rmtree，顺序颠倒会把模块页删掉。
try:
    import build_bank_modules as _bm
    _bm.main()
except Exception as _e:  # 模块页挂了不影响主站
    print("模块页跳过：", _e)

# ---- 每个模块一条独立网址（2026-12-21）----
# 题库已经能一库一址，其余模块同样处理：/m/<模块>/ 打开就落在那个模块上，
# 虚练台的四个子模式、知识卷的每一卷也各有自己的页。首页顶栏"更多"里有总目录 /m/。
MODS = [
    ("plat", "平台概览", "站点定位、能力与入口", "站"),
    ("bank", "题库", "按库刷 · 按段刷 · 按章听", "库"),
    ("security", "网安大纲", "网盾大师课 V7.0 全量节点，可勾进度", "安"),
    ("cloud", "云盘资料", "班级云库里的网盘分享清单，带提取码", "盘"),
    ("vendors", "机构资料", "网盾 / 360 智榜样 / 众元，公开页各存一份", "构"),
    ("volumes", "知识卷", "长文型与条目型，按章读", "卷"),
    ("passage", "篇式练习", "一节知识点读完就地自测", "篇"),
    ("lab", "虚练台", "网页里的假终端，命令真判分", "练"),
    ("notes", "记录", "本机做题记录、正确率、错题", "记"),
    ("final", "期末冲刺", "期末卷与套题", "末"),
    ("syllabus", "教学大纲", "课程大纲对照", "纲"),
    ("resources", "资料库", "课件、链接、文档", "料"),
    ("wps", "云库", "WPS 与云文档入口", "云"),
    ("method", "背题法", "背题的节奏与方法", "法"),
    ("import", "导入", "上传题库、生成独立库页", "入"),
    ("legal", "声明", "来源、版权与免责", "明"),
]
LABS = [
    ("linux", "Linux 实训", "8 关文件与权限"),
    ("vrp", "VRP 网络", "16 关真机同款命令"),
    ("py", "Python", "8 关脚本练习"),
    ("wps", "WPS 操作题", "41 题按步骤做"),
]

mroot = os.path.join(ROOT, "docs", "m")
if os.path.isdir(mroot):
    _sh_ent.rmtree(mroot)
os.makedirs(mroot)

_LED_CACHE = [None]


def _led_counts():
    """账本值取一次缓存住：_m_page 会被调三十几次，不能每次都扫盘。"""
    if _LED_CACHE[0] is None:
        try:
            import ledger as _L0
            _LED_CACHE[0] = _L0.measure()[0]
        except Exception:
            _LED_CACHE[0] = {}
    return _LED_CACHE[0]


_CN = {1: "一", 2: "二", 3: "三", 4: "四", 5: "五", 6: "六", 7: "七", 8: "八", 9: "九", 10: "十"}

M_RAW = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>%s · 灵度工坊</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#FCFCFA;color:#15191C;
 font:16px/1.75 -apple-system,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif}
.wrap{max-width:720px;margin:0 auto;padding:34px 20px 80px}
h1{font-size:1.5em;line-height:1.4;margin:.1em 0 .3em}
.sub{color:#6B7280;font-size:13px;margin:0 0 1.3em}
h2{font-size:13px;color:#6B7280;font-weight:600;letter-spacing:.04em;margin:2.2em 0 .5em}
ul{list-style:none;padding:0;margin:0}
li{border-bottom:1px solid #E7E8E9}
li a{display:flex;gap:12px;align-items:baseline;padding:14px 2px;color:#15191C;text-decoration:none}
li a:hover{color:#0E5A46}
li i{font-style:normal;color:#6B7280;font-size:12px;min-width:62px;font-variant-numeric:tabular-nums}
li b{font-weight:600;flex:1;font-size:15px}
li em{font-style:normal;color:#6B7280;font-size:12px}
.btn{display:inline-block;margin-top:20px;padding:11px 22px;background:#0E5A46;color:#fff;
 border-radius:10px;font-size:14px;text-decoration:none}
footer{margin-top:36px;color:#6B7280;font-size:12px;border-top:1px solid #E7E8E9;padding-top:14px}
footer a{color:#0E5A46}
</style></head><body><div class="wrap">%s</div></body></html>"""


def _m_raw(sub, title, inner):
    """不套首页模板的静态页：/m/ 下这些页原先整页复制首页，标题与正文对不上。"""
    d = os.path.join(mroot, sub)
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "index.html"), "w", encoding="utf-8", newline="\n").write(M_RAW % (title, inner))
    return d


def _m_redir(sub, title, to, n, stat):
    """旧地址不 404：一句话说明并给新入口，不再复制首页正文。"""
    inner = ('<h1>%s</h1><p class="sub">这卷原来是一整页，读起来没法单独分享某一章。'
             '现在并进「一节一址」：%s，每章一个地址，条目点一下记「已背」。</p>'
             '<ul><li><a href="%s"><i>%d 章</i><b>进这卷目录</b><em>%s</em></a></li></ul>'
             '<a class="btn" href="%s">打开目录 →</a>'
             '<footer>本页只为保留旧地址 · <a href="../../p/">全部知识卷</a> · '
             '<a href="../">回模块目录</a></footer>') % (title, stat, to, n, stat, to)
    return _m_raw(sub, title, inner)


def _m_page(entry, title, sub=None, desc=None):
    d = os.path.join(mroot, sub or entry)
    os.makedirs(d, exist_ok=True)
    p = _re_ent.sub(r'(src|href)="(assets|data|tts)/', r'\1="../../\2/', html)
    # 首页专用动效块不进派生页（否则 ./ref/ 相对路径在 /m/xx/ 下必断）
    p = _re_ent.sub(r"<!--MOTION-->.*?<!--/MOTION-->", "", p, flags=_re_ent.S)
    p = p.replace("<title>灵度工坊 · 题库与期末</title>", "<title>%s · 灵度工坊</title>" % title)
    _c0 = _led_counts()
    _tot0 = str(_c0.get("bank_total") or "")
    if _tot0:
        p = (p.replace("__SIX__", _tot0).replace("__TOTAL__", _tot0)
              .replace("六例 ·", _CN.get(_c0.get("cases"), "七") + "例 ·"))
    p = (p.replace('href="manifest.webmanifest"', 'href="../../manifest.webmanifest"')
          .replace('href="icon.svg"', 'href="../../icon.svg"')
          .replace('href="./', 'href="../../'))
    ent = json.dumps(entry, ensure_ascii=False)
    p = p.replace('<script src="../../assets/app.js',
                  '<script>window.__LD_ENTRY_MOD__=%s;</script>\n<script src="../../assets/app.js' % ent, 1)
    p = p.replace("</body>",
                  '<script>if(!window.__LD_ENTRY_MOD__){window.__LD_ENTRY_MOD__=%s;}</script>\n</body>' % ent)
    open(os.path.join(d, "index.html"), "w", encoding="utf-8", newline="\n").write(p)
    return d

for k, nm, ds, ch in MODS:
    if k == "volumes":
        continue  # 知识卷改成真静态总览（见下方 _m_raw），不再复制首页
    ent = {"mod": k}
    if k == "passage":
        ent = {"mod": "volumes", "pg": "ict"}
    _m_page(ent, "%s · %s" % (nm, ds.split("，")[0]), sub=k)
for sk, sn, sd in LABS:
    if sk == "wps":
        # WPS 练习本体在 wps 模块（#wps2 区），独立页直接落到 wps 视图并定位练习
        _m_page({"mod": "wps", "drill": True}, "%s · 虚练台" % sn, sub="lab-" + sk)
    else:
        _m_page({"mod": "lab", "sub": sk}, "%s · 虚练台" % sn, sub="lab-" + sk)

# 知识卷每卷一页：打开直接进阅读器
vol_rows = []
try:
    _kidx = json.load(open(os.path.join(ROOT, "data", "knowledge", "index.json"), encoding="utf-8"))
    for v in (_kidx.get("volumes") or []):
        vid = v.get("id")
        if not vid:
            continue
        st = v.get("stats") or {}
        def _i(x):
            try:
                return int(x or 0)
            except Exception:
                return 0
        if (v.get("kind") or "") == "corpus":
            nch = _i(st.get("articles"))
            stat = "%d 篇 · %d 段 · %d 字" % (nch, _i(st.get("paras")), _i(st.get("chars")))
        else:
            nch = _i(st.get("sections"))
            stat = "%d 章 · %d 条 · %d 字" % (nch, _i(st.get("items")), _i(st.get("chars")))
        vol_rows.append((vid, v.get("title") or vid, st.get("chars") or 0, v.get("kindLabel") or "", nch, stat))
        _m_redir("vol-" + vid, v.get("title") or vid, "../../p/%s/" % vid, nch, stat)
except Exception as e:
    print("知识卷页跳过:", e)

# 篇式练习每卷一页：打开直接落到那一卷
pg_rows = []
try:
    _pidx = json.load(open(os.path.join(ROOT, "data", "passage", "index.json"), encoding="utf-8"))
    for v in (_pidx.get("vols") or []):
        vid = v.get("id")
        if not vid:
            continue
        _m_page({"mod": "volumes", "pg": vid}, v.get("title") or vid, sub="pg-" + vid)
        st = v.get("stats") or {}
        def _ii(x):
            try:
                return int(x or 0)
            except Exception:
                return 0
        pg_rows.append((vid, v.get("title") or vid, _ii(st.get("lessons")), _ii(st.get("questions"))))
except Exception as e:
    print("篇式练习页跳过:", e)

# /m/volumes/：知识卷总览（真内容 · 页面上不再有一整份首页正文）
try:
    import html as _hh

    def _e0(x):
        return _hh.escape(str(x), quote=False)

    _vrows = "".join(
        '<li><a href="../../p/%s/"><i>%d %s</i><b>%s</b><em>%s</em></a></li>'
        % (vid, nch, ("篇" if "长文" in (kl or "") else "章"), _e0(t), _e0(stat))
        for vid, t, c, kl, nch, stat in vol_rows)
    _prows = "".join(
        '<li><a href="../../p/%s/"><i>%d 节</i><b>%s</b><em>%d 题</em></a></li>'
        % (vid, ls, _e0(t), qn) for vid, t, ls, qn in pg_rows)
    _vn = len(vol_rows) + len(pg_rows)
    _vin = ('<h1>知识卷</h1><p class="sub">应知应会三卷 + 备赛知识两卷，每章每节都是能单独分享的地址；'
            '条目型点一下记「已背」，长文型按段读。进度存本机，与旧的站内阅读器共用同一份。</p>'
            '<h2>应知应会 · 逐条背</h2><ul>%s</ul>'
            '<h2>备赛知识卷 · 读过自测</h2><ul>%s</ul>'
            '<a class="btn" href="../../p/">打开「一节一址」总目录 →</a>'
            '<footer>本页是静态总览（%d 卷）。原先这里的整页阅读器已并进 <a href="../../p/">/p/</a>，'
            '不再留两套入口 · <a href="../">回模块目录</a></footer>') % (_vrows, _prows, _vn)
    _m_raw("volumes", "知识卷 · 长文型与条目型", _vin)
except Exception as _e:
    print("知识卷总览跳过：", _e)

# /m/ 总目录
def _mrow(href, name, meta):
    return ('<li><a href="%s/"><b>%s</b><span>%s</span></a></li>' % (href, name, meta))

g_mod = "".join(_mrow(k, "<i>%s</i>%s" % (ch, nm), ds) for k, nm, ds, ch in MODS)
g_lab = "".join(_mrow("lab-" + sk, sn, sd) for sk, sn, sd in LABS)
g_vol = "".join(_mrow("../p/" + vid, t, "%s · %s" % (kl, stat)) for vid, t, c, kl, nch, stat in vol_rows)
g_pg = "".join(_mrow("pg-" + vid, t, "%s 节 · %s 题" % (ls, qn)) for vid, t, ls, qn in pg_rows)
g_bank = "".join(_mrow("../b/" + k, b.get("name") or k, "%s 题" % (b.get("n") or 0))
                 for k, b in (payload.get("banks") or {}).items() if (b.get("n") or 0))
g_course = "".join(
    '<li><a href="../%s"><b>%s</b><span>专题页</span></a></li>' % (h, n)
    for h, n in [("net.html", "网络"), ("linux.html", "Linux"), ("python.html", "Python"),
                 ("ai31.html", "3+1"), ("ledger.html", "台账")])
# 口径账本值（构建期现算，页面不手写数字；见 tools/ledger.py）
try:
    import ledger as _LED
    _CNT = _LED.measure()[0]
except Exception as _e:
    print("账本取值跳过：", _e)
    _CNT = {}

# 逐条地址：每条内容自己一页（题库每题、大纲每模块、云盘每包、机构每页、虚练每关、知识卷每节）
g_ent = "".join(_mrow(h, t, s) for h, t, s in [
    ("../q", "题库 · 一题一址", "%d 题，每题一页" % len(allq)),
    ("../p", "知识卷 · 一节一址", "备赛卷 + 应知应会，每章每节一个地址"),
    ("../s", "大纲 · 一模块一址", "%d 卷 · %d 条" % (_CNT.get("syl_vols", 0), _CNT.get("syl_items", 0))),
    ("../x", "云盘 · 一包一址", "6 包，提取码与清单"),
    ("../v", "机构 · 一页一址", "3 家 18 页原文"),
    ("../l", "虚练 · 一关一址", "%d 关，要求与参考命令" % _CNT.get("lab_levels", 0)),
    ("../claims", "口径账本 · 一个数一账", "站里每个数字的唯一归口，与页面逐项对账"),
    ("../claims/entities.html", "实体索引 · 一个概念一处查", "题 / 考点 / 大纲 / 应知应会 / 资料 同一 ID 空间"),
])

idx = """<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>全部页面 · 灵度工坊</title>
<style>body{margin:0;padding:24px 18px 60px;background:#0E5A46;color:#fff;
font:15px/1.6 -apple-system,"Segoe UI","Microsoft YaHei",sans-serif}
h1{font-size:19px;margin:0 0 4px}p.o{opacity:.72;font-size:13px;margin:0 0 20px}
h2{font-size:12.5px;font-weight:600;opacity:.7;letter-spacing:.08em;margin:22px 0 8px;font-family:Consolas,monospace}
ul{list-style:none;padding:0;margin:0;display:grid;gap:8px}
a{display:block;padding:12px 15px;border-radius:12px;background:rgba(255,255,255,.1);
color:#fff;text-decoration:none}a:active{background:rgba(255,255,255,.2)}
b{font-weight:600;display:block}a span{font-size:12px;opacity:.7}
b i{font-style:normal;display:inline-block;width:1.5em;opacity:.6;font-family:Consolas,monospace}
a.home{margin-top:20px;text-align:center;background:#fff;color:#0E5A46;font-weight:600}</style>
</head><body><h1>全部页面</h1><p class="o">每个模块、每个子模式、每一卷都有自己的网址</p>
<h2>模块</h2><ul>%s</ul>
<h2>逐条地址 · 每一条内容自己一页</h2><ul>%s</ul>
<h2>虚练台 · 子模式</h2><ul>%s</ul>
<h2>知识卷 · 每卷一页</h2><ul>%s</ul>
<h2>篇式练习 · 每卷一页</h2><ul>%s</ul>
<h2>题库 · 每库一页</h2><ul>%s</ul>
<h2>专题页</h2><ul>%s</ul>
<a class="home" href="../">回到灵度工坊首页</a></body></html>""" % (g_mod, g_ent, g_lab, g_vol, g_pg, g_bank, g_course)
open(os.path.join(mroot, "index.html"), "w", encoding="utf-8", newline="\n").write(idx)
print("模块页: %d 个（docs/m/<模块>/）+ %d 个虚练子模式 + %d 卷 + %d 篇式卷 + 目录页"
      % (len(MODS), len(LABS), len(vol_rows), len(pg_rows)))

# ---- 知识卷：一节一址的阅读页（docs/p/）----
# 主站是单页应用，靠 hash 分不出"某一章"的地址；这里预渲染成静态页，每节一条 URL。
# 放在构建最后跑，保证卷内容更新后阅读页同步。
try:
    import build_read_pages
    build_read_pages.OUT = os.path.join(ROOT, "docs", "p")
    build_read_pages.SRC = os.path.join(ROOT, "data", "passage")
    build_read_pages.main()
except Exception as _e:
    print("read pages: 跳过（%s: %s）" % (type(_e).__name__, str(_e)[:80]))

# ---- 每条内容一条地址（2026-12-22）----
# 题库每题、大纲每模块、云盘每包、机构每页、虚练每关，各自预渲染成静态页，
# 地址稳定可分享。题库走内存对象（bybank 带解析），其余从 data/ 直接读。
try:
    import build_entity_pages as _ep
    _ep.build_all(bybank, payload.get("banks") or {})
except Exception as _e2:
    import traceback as _tb
    print("entity pages: 跳过（%s: %s）" % (type(_e2).__name__, str(_e2)[:120]))
    _tb.print_exc()

# ---- 404：搬到站内别处，别让人撞死在 GitHub 默认页 ----
_404src = os.path.join(ROOT, "site", "404.html")
if os.path.exists(_404src):
    shutil.copyfile(_404src, os.path.join(ROOT, "docs", "404.html"))
    print("404.html: 已发（%d 字节）" % os.path.getsize(_404src))

# ---- 全站图标兜底（2026-12-23）----
# 各段的模板各写各的 head，漏一个就变成浏览器去讨 /favicon.ico 拿 404。
# 这里统一做一道兜底：docs 下任何没声明 rel="icon" 的页面，补一个内联 SVG 图标。
_FAV = ("<link rel=\"icon\" href='data:image/svg+xml,"
        "<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 32 32\">"
        "<rect width=\"32\" height=\"32\" rx=\"7\" fill=\"%230E5A46\"/>"
        "<text x=\"16\" y=\"23\" font-size=\"19\" text-anchor=\"middle\" "
        "fill=\"%23FFFFFF\">灵</text></svg>'>")
_n_fav = 0
for _dp, _dn, _fn in os.walk(os.path.join(ROOT, "docs")):
    for _f in _fn:
        if not _f.endswith(".html"):
            continue
        _p = os.path.join(_dp, _f)
        try:
            _s = open(_p, encoding="utf-8").read()
        except Exception:
            continue
        if 'rel="icon"' in _s:
            continue
        _i = _s.find("</title>")
        if _i >= 0:
            _i += 8
        else:
            _i = _s.find("<head>")
            if _i < 0:
                continue
            _i += 6
        _s = _s[:_i] + "\n" + _FAV + _s[_i:]
        open(_p, "w", encoding="utf-8", newline="\n").write(_s)
        _n_fav += 1
print("favicon: 补了 %d 个页面" % _n_fav)

# ---- 整卷计时模拟考（2026-12-26）：读刚生成的 docs/data/q/* 组卷，出一卷一址 ----
try:
    import build_exam as _bx
    _bx.main()
except Exception as _e:
    print("build_exam 跳过：", _e)

# ---- 投稿说明页（2026-12-26）：把 inbox 投递契约发成一条稳定网址，给别的对话看 ----
try:
    import build_inbox_page as _ib
    _ib.main()
except Exception as _e:
    print("build_inbox_page 跳过：", _e)

# ---- 参考库子站（2026-12-26）：site/ref/ → docs/ref/，页面里的题量占位符换成真实值 ----
try:
    import build_ref as _rf
    _rf.main()
except Exception as _e:
    print("build_ref 跳过：", _e)

# ---- 首页收尾（2026-12-26）：注入动效脚本 + 用最新 bank.js 填真实题量 ----
def _finish_index():
    import json as _j
    _DOCS = os.path.join(ROOT, "docs")
    p = os.path.join(_DOCS, "index.html")
    if not os.path.exists(p):
        return
    s = open(p, encoding="utf-8").read()
    six = tot = 0
    try:
        bj = _j.loads(open(os.path.join(_DOCS, "data", "bank.js"), encoding="utf-8")
                      .read().split("=", 1)[1].rstrip().rstrip(";"))
        banks = bj.get("banks", {})
        tot = int(bj.get("count") or sum(int(v.get("n") or 0) for v in banks.values()))

        def _case(k, v):
            c = (v.get("case") or "").upper()[:1]
            if c:
                return c
            if k == "netbank":
                return "D"
            if k == "basesw":
                return "C"
            if k.startswith("cloud"):
                return "B"
            return "E"
        six = sum(int(v.get("n") or 0) for k, v in banks.items() if _case(k, v) in "ABCDFG")
    except Exception as e:
        print("首页题量回填跳过：", e)
    s = s.replace("__SIX__", str(six or "")).replace("__TOTAL__", str(tot or ""))
    if "ref/motion-kit.js" not in s:
        s = s.replace("</body>", MOTION_HTML + "</body>", 1)
    open(p, "w", encoding="utf-8", newline="\n").write(s)

    # ---- 口径账本收尾（2026-12-27）：页面上的数字一律由账本填，不在页面里手写 ----
    try:
        import ledger as _lg
        import ledger_apply as _la
        _la.main()
        _lg.build()
        import entities as _en
        _en.build()
    except Exception as _e:
        print("口径账本收尾跳过：", _e)


MOTION_HTML = """
<script src="./ref/motion-kit.js"></script>
<script>
(function(){
  if (!window.LDMotion) return;
  var M = window.LDMotion;
  var fine = window.matchMedia && matchMedia('(hover:hover) and (pointer:fine)').matches;
  /* 3D 视差：首页右栏四张统计卡随鼠标分层倾斜，闲着自动停帧 */
  var hr = document.querySelector('.hero-r');
  if (hr) { hr.style.transformStyle = 'preserve-3d'; M.tilt(hr, {amt: 7}); }
  var ht = document.querySelector('.hero-tags');
  if (fine && ht) {
    /* 毒液按钮：只给首屏第一颗按钮 */
    var first = ht.querySelector('a');
    if (first) M.venom(first, {reach: 120});
    /* 磁吸：整组入口按钮，指针靠近被吸过去、离开弹回 */
    M.mag(ht, {strength: .24, reach: 64});
  }
  /* 点击涟漪：首屏入口按钮 */
  if (ht) M.ripple(ht.querySelectorAll('a'), {color: 'rgba(79,191,152,.34)'});
  /* 顶栏收起：下滚让位、上滚立刻回来（长页读文时最有用） */
  M.bar(document.querySelector('.hd'));
  /* 静止开关：这份页面的动效可以一键摘掉，信息不依赖它 */
  M.switchUI(document.querySelector('.hd-act'));
  /* 数字滚动：四张统计卡的数字各自从 0 滚上来（等 app.js 写完真实值再起） */
  setTimeout(function () {
    var bs = document.querySelectorAll('.hstat b');
    for (var i = 0; i < bs.length; i++) M.count(bs[i], {dur: 1100});
  }, 260);
})();
</script>
"""

# ---- 长文页动效（2026-12-26）：docs/m/vol-*/ 阅读追踪 + 顶栏收起 ----
# 这些页可能由别的会话直接写进 docs，源不在本仓库，所以按产物幂等注入。
VOL_MOTION_HTML = """
<!--ldvol-motion:v2-->
<script src="%(root)sref/motion-kit.js"></script>
<script>
(function(){
  if (!window.LDMotion) return;
  var M = window.LDMotion;
  M.bar(document.querySelector('.hd'), {from: 220});
  var root = document.querySelector('main') || document.body;
  /* 逐句演透：段落按句切分，滚到哪句亮哪句（上一版是按段点亮，颗粒太粗） */
  M.sentence(root, {line: 0.58, dim: 0.28});
  /* 竖纹玻璃：卷首信息卡与目录块 */
  ['.hero-r', '.coursenav', '.note'].forEach(function(sel){
    var el = document.querySelector(sel);
    if (el) M.glaze(el, {});
  });
})();
</script>
"""

_LDVOL_RE = __import__("re").compile(r"<!--ldvol-motion[^>]*-->[\s\S]*?</script>\s*", __import__("re").I)


def _finish_volpages(force=False):
    import glob as _g
    _DOCS = os.path.join(ROOT, "docs")
    n = 0
    for p in sorted(_g.glob(os.path.join(_DOCS, "m", "vol-*", "index.html"))):
        try:
            s = open(p, encoding="utf-8").read()
            if "</body>" not in s:
                continue
            if len(s) < 12000 or "readerOv" not in s:
                continue  # 中转页/总览页不是阅读页，跳过
            has = "ldvol-motion" in s
            if has and "ldvol-motion:v2" in s and not force:
                continue
            if has:                       # 剥离旧版再插，保证可重复执行
                s = _LDVOL_RE.sub("", s)
            s = s.replace("</body>", (VOL_MOTION_HTML % {"root": "../../"}) + "</body>", 1)
            open(p, "w", encoding="utf-8", newline="\n").write(s)
            n += 1
        except Exception as e:
            print("长文页动效跳过", p, e)
    if n:
        print("长文页动效注入：%d 页（docs/m/vol-*）" % n)


try:
    _finish_index()
except Exception as _e:
    print("首页收尾跳过：", _e)

try:
    _finish_volpages()
except Exception as _e:
    print("长文页动效跳过：", _e)

# ---- 接口台子站（2026-12-26）：入口、契约、资料摊一页，顺手补导航链 ----
try:
    import build_ports as _bp
    _bp.main()
except Exception as _e:
    print("build_ports 跳过：", _e)

# ---- 参考库子站（2026-12-26）：site/ref/ → docs/ref/，页面里的题量占位符换成真实值 ----
try:
    import build_ref as _rf
    _rf.main()
except Exception as _e:
    print("build_ref 跳过：", _e)
