# 把「华为 ICT 备赛知识库」「AI 安全备赛知识库」拆成"一节知识点 + 本节配套题"
# 结构：一.1.1 标题 / ① 原理讲解 …… ⑤ 关联延伸 / 配套题目 / 判断题·单选题·多选题（答案+解析）
import json, io, os, re, collections

ROOT = r"I:\UserData\35342\Doubao\chats\2026-11-27\new-chat-3\tiku-hub"
TD = os.path.join(ROOT, "data", "wps", "text")
OUT = os.path.join(ROOT, "data", "passage")

HEAD = re.compile(r"^([一二三四五六七八九十]+)\s*[\.．]\s*(\d+)(?:\s*[\.．]\s*(\d+))?\s+(.{2,60})$")
HEAD3 = re.compile(r"^(\d{1,2}\.\d{1,2}\.\d{1,2})\s+(.{2,60})$")
HEAD2 = re.compile(r"^(\d{1,2}\.\d{1,2})\s+(.{2,40})$")
PART = re.compile(r"^([一二三四五六七八九十]+)\s*[、．]\s*(.{2,30})$")
SEC = re.compile(r"^([①②③④⑤⑥⑦])\s*(原理讲解|配置要点|实操/配置要点|常见考点|实验建议|实验/练习建议|关联延伸|实操要点)")
QNO = re.compile(r"^\s*(\d{1,3})\s*[\.．]\s*(.{4,})$")
OPT = re.compile(r"^\s*([ABCD])\s*[\.．]\s*(.+)$")
ANS = re.compile(r"^答案\s*[:：]\s*((?:[ABCD][\s,，、]*)+|正确|错误)")
EXP = re.compile(r"^解析\s*[:：]\s*(.*)$")


def parse_doc(docid, volid, title):
    d = json.load(io.open(os.path.join(TD, docid + ".json"), encoding="utf-8"))
    lines = [l.strip() for l in (d.get("text") or "").replace("\r", "").split("\n")]
    lessons, cur = [], None
    state = "head"          # head / body / quiz
    qmode = ""              # j / s / m
    part = ""
    qcur = None

    def close_q():
        nonlocal qcur
        if not qcur:
            return
        if qcur["a"] and (qcur["o"] or qcur["t"] == "j"):
            if cur is not None:
                cur["questions"].append(qcur)
        qcur = None

    def close_lesson():
        close_q()
        if cur and cur["title"]:
            lessons.append(cur)

    for ln in lines:
        if not ln:
            continue
        mp = PART.match(ln)
        if mp and len(ln) < 34:
            part = mp.group(2).strip()
            continue
        mh = HEAD.match(ln)
        m3 = HEAD3.match(ln)
        m2 = HEAD2.match(ln)
        if m2 and not m3 and not mh:
            part = m2.group(2).strip()
        if not mh and m3:
            mh = None
            close_lesson()
            cur = {"id": "%s-%s" % (volid, m3.group(1)), "no": m3.group(1), "title": m3.group(2).strip(),
                   "part": part, "blocks": [], "questions": []}
            state, qmode, qcur = "head", "", None
            continue
        if mh:
            close_lesson()
            num = mh.group(1) + "." + mh.group(2) + ("." + mh.group(3) if mh.group(3) else "")
            cur = {"id": "%s-%s" % (volid, num), "no": num, "title": mh.group(4).strip(),
                   "part": part, "blocks": [], "questions": []}
            state, qmode, qcur = "head", "", None
            continue
        if cur is None:
            continue
        if ln.startswith("配套题目") or ln == "题目":
            state, qmode = "quiz", ""
            continue
        if state != "quiz":
            ms = SEC.match(ln)
            if ms:
                cur["blocks"].append({"h": ms.group(2), "t": []})
                continue
            if cur["blocks"]:
                cur["blocks"][-1]["t"].append(ln)
            else:
                cur["blocks"].append({"h": "", "t": [ln]})
            continue
        # 题目区
        if ln in ("判断题", "判断"):
            close_q(); qmode = "j"; continue
        if ln in ("单选题", "单选"):
            close_q(); qmode = "s"; continue
        if ln in ("多选题", "多选"):
            close_q(); qmode = "m"; continue
        ma = ANS.match(ln)
        if ma and qcur:
            g = ma.group(1)
            qcur["a"] = [c for c in g if c in "ABCD"] if any(c in "ABCD" for c in g) \
                else (["J"] if g == "正确" else ["F"])
            continue
        me = EXP.match(ln)
        if me and qcur:
            qcur["exp"] = me.group(1).strip()
            continue
        mo = OPT.match(ln)
        if mo and qcur and qmode in ("s", "m"):
            if mo.group(1) not in [x[0] for x in qcur["o"]]:
                qcur["o"].append([mo.group(1), mo.group(2).strip()])
            continue
        mq = QNO.match(ln)
        if mq and qmode in ("s", "m", ""):
            close_q()
            qcur = {"t": qmode or "s", "q": mq.group(2).strip(), "o": [], "a": [], "exp": ""}
            continue
        if qmode == "j":
            if ln.strip("（）()　 ") == "":
                continue
        # 普通行：当前题已出答案就开新题，否则续写（折行题干/长解析）
        if qcur is None or qcur["a"]:
            close_q()
            qcur = {"t": qmode or "s", "q": ln.strip(), "o": [], "a": [], "exp": ""}
            continue
        if qcur["exp"] and len(qcur["exp"]) < 300:
            qcur["exp"] += " " + ln
        elif not qcur["a"]:
            qcur["q"] += " " + ln
    close_lesson()

    # 清洗
    out = []
    for L in lessons:
        blocks = []
        for b in L["blocks"]:
            txt = [t for t in b["t"] if not QNO.match(t)]
            txt = [t for t in txt if t not in ("判断题", "单选题", "多选题", "配套题目", "表格", "题号")]
            if txt:
                blocks.append({"h": b["h"], "t": txt})
        qs = []
        for q in L["questions"]:
            if q["t"] == "j":
                qs.append({"t": "j", "q": q["q"], "a": q["a"][:1], "exp": q["exp"]})
            elif q["a"] and len(q["o"]) >= 2:
                qs.append({"t": q["t"], "q": q["q"], "o": [o[1] for o in q["o"]],
                           "a": q["a"], "exp": q["exp"]})
        if blocks:
            out.append({"id": L["id"], "no": L["no"], "title": L["title"], "part": L["part"],
                        "blocks": blocks, "questions": qs})
    return out


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    specs = [
        ("575432155550", "ict", "华为 ICT 备赛知识库", "数通 · DCN · 安全 · WLAN"),
        ("575566457463", "aisec", "AI 安全备赛知识库", "大模型 · 智能体 · 多模态 · 隐私 · 合规"),
    ]
    vols, idxs = [], []
    for docid, vid, name, sub in specs:
        ls = parse_doc(docid, vid, name)
        nq = sum(len(x["questions"]) for x in ls)
        chars = sum(len("".join(b["t"])) for x in ls for b in x["blocks"])
        print(vid, "知识点", len(ls), "题", nq, "字", chars,
              dict(collections.Counter(q["t"] for x in ls for q in x["questions"])))
        vol = {"schema": "tkp.passage/1", "id": vid, "title": name, "sub": sub,
               "stats": {"lessons": len(ls), "questions": nq, "chars": chars},
               "lessons": ls}
        io.open(os.path.join(OUT, vid + ".json"), "w", encoding="utf-8", newline="\n").write(
            json.dumps(vol, ensure_ascii=False, separators=(",", ":")))
        vols.append({"id": vid, "title": name, "sub": sub, "file": vid + ".json",
                     "stats": vol["stats"]})
        for L in ls[:2]:
            print("  ", L["no"], L["title"], "| 段", len(L["blocks"]), "| 题", len(L["questions"]))
    io.open(os.path.join(OUT, "index.json"), "w", encoding="utf-8", newline="\n").write(
        json.dumps({"schema": "tkp.passageidx/1", "vols": vols, "updated": "2026-12-21"},
                   ensure_ascii=False, indent=1))
    print("index 写好")
