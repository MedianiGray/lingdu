# 把 WPS 素材里的「计算机二级 WPS Office 题库」抽成站内一套（ncre）
# 源：data/wps/text/545148750371.json（用户云库里的题库文档，607 题，带正确答案与解析）
import json, io, os, re, collections

ROOT = r"I:\UserData\35342\Doubao\chats\2026-11-27\new-chat-3\tiku-hub"
TD = os.path.join(ROOT, "data", "wps", "text")
SETS = os.path.join(ROOT, "data", "sets")
DOC = "545148750371"

Q_NO = re.compile(r"^\s*(\d{1,4})\s*[．.、]\s*(.{4,})$")
OPT = re.compile(r"^\s*([ABCD])\s*[．.、]\s*(.+)$")
ANS = re.compile(r"正确答案\s*[:：]\s*([ABCD]{1,4})")
SEC = re.compile(r"^第\s*([一二三四五六七八九十\d]{1,4})\s*(章|部分)\s*(.{0,26})$")
NOISE = re.compile(r"(【图\s*\d+[:：][^】]*】|我的答案\s*[:：]?|已做|开始练习|练习名称|单选题数)")


def clean(s):
    s = NOISE.sub(" ", s or "")
    s = re.sub(r"\s+", " ", s)
    return s.strip(" ：:　")


# 主题按题干特征归，不靠文档里的目录表（表格行被抽成文本后会串行）
TOPIC_RULES = [
    ("WPS 表格", r"单元格|工作表|数据透视|函数|公式|排序|筛选|图表|条件格式|SUM|VLOOKUP|列宽|冻结"),
    ("WPS 演示", r"幻灯片|演示文稿|放映|母版|切换效果|动画|版式"),
    ("WPS 文字", r"段落|样式|页眉|页脚|目录|字体|行距|分栏|水印|文档|文本框|项目符号|脚注"),
    ("数据结构与算法", r"数据结构|算法|栈|队列|链表|二叉树|排序|时间复杂度|空间复杂度|查找|递归"),
    ("软件工程", r"软件工程|需求分析|需求规格|测试|生命周期|瀑布|模块化|内聚|耦合|维护"),
    ("数据库", r"数据库|SQL|关系模型|主键|外键|范式|E-R|元组|视图|索引"),
    ("计算机系统", r"CPU|存储器|二进制|冯|总线|指令|寄存器|操作系统|进程|内存|计算机"),
    ("网络与安全", r"网络|协议|TCP|IP|局域网|路由器|交换机|防火墙|病毒|加密"),
]


def topic_of(text):
    for name, pat in TOPIC_RULES:
        if re.search(pat, text or ""):
            return name
    return "公共基础"


def build():
    d = json.load(io.open(os.path.join(TD, DOC + ".json"), encoding="utf-8"))
    lines = [l.strip() for l in (d.get("text") or "").replace("\r", "").split("\n")]
    qs, cur = [], None
    part, chapter = "", ""

    def flush():
        if cur and cur["a"] and len(cur["opts"]) >= 2:
            qs.append(cur)

    for ln in lines:
        if not ln:
            continue
        m = Q_NO.match(ln)
        ms = SEC.match(ln)
        if ms and not m:
            head = ms.group(3).strip()
            if ms.group(2) == "部分":
                part, chapter = head, ""
            else:
                chapter = head
            continue
        if m:
            flush()
            cur = {"on": int(m.group(1)), "q": clean(m.group(2)), "opts": [], "a": "", "exp": "",
                   "part": part, "chapter": chapter}
            continue
        if cur is None:
            continue
        mo = OPT.match(ln)
        if mo and not cur["a"]:
            if mo.group(1) not in [x[0] for x in cur["opts"]]:
                cur["opts"].append([mo.group(1), clean(mo.group(2))])
            continue
        ma = ANS.search(ln)
        if ma:
            cur["a"] = ma.group(1).strip()
            continue
        if not cur["opts"] and not cur["a"]:
            cur["q"] += clean(ln)
        elif cur["a"] and len(cur["exp"]) < 500:
            cur["exp"] += " " + clean(ln)
    flush()

    # 去重 + 编号：同一题干同一组选项只留一条（留解析更长的）
    seen, out = {}, []
    for q in qs:
        opts = [o[1] for o in q["opts"]]
        if len(set(opts)) < len(opts):
            # 同名选项说明后面接的是解析里的 A./B. 列表，砍掉重复处
            uniq, ks = [], set()
            for k, v in q["opts"]:
                if k in ks:
                    break
                ks.add(k)
                uniq.append([k, v])
            q["opts"] = uniq
            opts = [o[1] for o in q["opts"]]
        if len(q["opts"]) < 3:
            continue
        key = re.sub(r"[^\u4e00-\u9fffA-Za-z0-9]", "", q["q"])[:40]
        if key and key in seen:
            i = seen[key]
            if len(q["exp"]) > len(out[i]["exp"]):
                out[i] = q
            continue
        seen[key] = len(out)
        out.append(q)

    questions = []
    for i, q in enumerate(out, 1):
        item = {"no": i, "q": q["q"], "o": [o[1] for o in q["opts"]],
                "a": list(q["a"]), "topic": topic_of(q["q"]),
                "srcNo": "doc-%d" % q["on"], "t": "s"}
        exp = clean(q["exp"])
        if exp:
            item["ex"] = {"w": "答案 " + "、".join(q["a"]) + "。" + exp,
                          "d": "题库自带解析", "s": "计算机二级 WPS Office 题库（云库文档）"}
        questions.append(item)

    stats = {"n": len(questions), "s": len(questions), "m": 0, "j": 0, "f": 0,
             "withAnswer": len(questions), "dropped": len(qs) - len(questions)}
    payload = {
        "schema": "tkc.set/1",
        "meta": {"key": "ncre", "name": "WPS 二级理论题库",
                 "source": "云库文档 545148750371.docx（%d 题，含正确答案与解析）" % len(questions),
                 "uploaded": "2026-12-21",
                 "note": "公共基础知识 + WPS 文字/表格/演示理论题，按原卷章节归主题。",
                 "case": "G"},
        "stats": stats,
        "questions": questions,
    }
    io.open(os.path.join(SETS, "ncre.json"), "w", encoding="utf-8", newline="\n").write(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")))

    # index.json 里登记（已存在则覆盖）
    ip = os.path.join(SETS, "index.json")
    idx = json.load(io.open(ip, encoding="utf-8"))
    ent = {"key": "ncre", "name": payload["meta"]["name"], "source": payload["meta"]["source"],
           "case": "G", "uploaded": "2026-12-21", "stats": stats}
    idx["sets"] = [s for s in idx["sets"] if s["key"] != "ncre"] + [ent]
    io.open(ip, "w", encoding="utf-8", newline="\n").write(json.dumps(idx, ensure_ascii=False, indent=1))

    print("抽题:", len(qs), "→ 去重后", len(questions))
    print("主题分布:", dict(collections.Counter(q["topic"] for q in questions).most_common(14)))
    print("带解析:", sum(1 for q in questions if q.get("ex")), "| 多选:", sum(1 for q in questions if len(q["a"]) > 1))
    for q in questions[:2]:
        print("---", q["no"], q["topic"], q["q"][:70])
        print("   ", q["o"], q["a"], (q.get("ex") or {}).get("w", "")[:80])


if __name__ == "__main__":
    build()
