# -*- coding: utf-8 -*-
"""比对「源文档答案」与「站内当前答案」，产出 data/answer-source.json。

源文档：tools/../_q_*.txt（#N [t] 题干 / 选项: ... / 答案: X | topic=...）
        _cp.txt（#N [t] 题干 => X）
只是把差异挖出来，不改任何题；改动与否由人决定，站上必须标出来。
"""
import io, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")


def norm(s):
    s = (s or "")
    s = re.sub(r"\s+", "", s)
    s = s.replace("，", ",").replace("。", ".").replace("？", "?").replace("！", "!")
    s = s.replace("（", "(").replace("）", ")").replace("：", ":").replace("；", ";")
    s = s.replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'")
    s = s.replace("、", "")
    return s.strip().lower()


def parse_hash_txt(path):
    """#N [t] stem \n  选项: A.x | B.y \n  答案: A/C | topic=..."""
    out = []
    cur = None
    for line in io.open(path, encoding="utf-8").read().splitlines():
        m = re.match(r"^#(\d+)\s*\[(\w)\]\s*(.*)$", line)
        if m:
            if cur:
                out.append(cur)
            cur = {"no": int(m.group(1)), "t": m.group(2), "q": m.group(3).strip(), "a": [], "o": []}
            continue
        if cur is None:
            continue
        s = line.strip()
        if s.startswith("选项:"):
            body = s[3:].strip()
            for part in body.split("|"):
                part = part.strip()
                if not part:
                    continue
                mm = re.match(r"^([A-F])[.、]\s*(.*)$", part)
                if mm:
                    cur["o"].append(mm.group(2).strip())
                else:
                    cur["o"].append(part)
        elif s.startswith("答案:"):
            body = s[3:].strip()
            ans = body.split("|")[0].strip()
            cur["a"] = [c for c in re.split(r"[/、,，\s]+", ans) if c in list("ABCDEF")]
    if cur:
        out.append(cur)
    return out


def parse_cp_txt(path):
    """#N [t] stem  => A \n   A.x | B.y"""
    out = []
    cur = None
    for line in io.open(path, encoding="utf-8").read().splitlines():
        m = re.match(r"^#(\d+)\s*\[(\w)\]\s*(.*)$", line)
        if m:
            if cur:
                out.append(cur)
            rest = m.group(3)
            ans = []
            mm = re.match(r"^(.*?)\s*=>\s*([A-F/、, ]+)\s*$", rest)
            stem = rest
            if mm:
                stem = mm.group(1)
                ans = [c for c in re.split(r"[/、,，\s]+", mm.group(2)) if c in list("ABCDEF")]
            cur = {"no": int(m.group(1)), "t": m.group(2), "q": stem.strip(), "a": ans, "o": []}
            continue
        if cur is None:
            continue
        s = line.strip()
        for part in s.split("|"):
            part = part.strip()
            mm = re.match(r"^([A-F])[.、]\s*(.*)$", part)
            if mm:
                cur["o"].append(mm.group(2).strip())
    if cur:
        out.append(cur)
    return out


def load_bank(name, bfilter=None):
    p = os.path.join(DATA, name)
    d = json.load(io.open(p, encoding="utf-8"))
    if bfilter:
        d["questions"] = [q for q in d["questions"] if q.get("b") == bfilter]
    return d


def key(q):
    return norm(q.get("q"))


BASEID = {"net-bank.json": 990000, "cloud-prov.json": 970000, "cloud-bank.json": 960000}

SRC = [
    ("net-bank.json", None, "_q_netbank.txt", parse_hash_txt),
    ("cloud-prov.json", None, "_cp.txt", parse_cp_txt),
    ("cloud-bank.json", None, "_pub50.txt", parse_hash_txt),
    ("questions.json", "hcia", "_q_hcia.txt", parse_hash_txt),
    ("questions.json", "rag", "_q_rag.txt", parse_hash_txt),
    ("questions.json", "chain", "_q_chain.txt", parse_hash_txt),
    ("questions.json", "agent", "_q_agent.txt", parse_hash_txt),
]

# 文档答案 vs 站内答案的人工核账（来源：tools/fix_judge_sw.py 的修正记录 + 用户文档截图）
# 结构与自动比对一致：s=文档原答案，c=站内当前答案
MANUAL = {
    # 基础软件库 5 道判断题：入库后按技术事实改过答案，原值记在这里
    "980054": {"s": ["A"], "c": ["B"], "r": "fix_judge_sw.py#54", "w": "普通视图不复制数据，物化视图才落物理表"},
    "980094": {"s": ["A"], "c": ["B"], "r": "fix_judge_sw.py#94", "w": "定时任务在 /var/spool/cron，不在 PGPROC"},
    "980096": {"s": ["A"], "c": ["B"], "r": "fix_judge_sw.py#96", "w": "改默认表空间只影响之后创建的对象"},
    "980129": {"s": ["B"], "c": ["A"], "r": "fix_judge_sw.py#129", "w": "表空间里还有对象时 DROP TABLESPACE 会报错"},
    "980139": {"s": ["A"], "c": ["B"], "r": "fix_judge_sw.py#139", "w": "运行态遇 I/O 进阻塞态，不进就绪态"},
    # 同一批题在「第五例 · 我的上传」里的另一份转录（编号不同）
    "1030080": {"s": ["A"], "c": ["B"], "r": "swtask3#80", "w": "普通视图不复制数据，物化视图才落物理表"},
    "1030107": {"s": ["A"], "c": ["B"], "r": "swtask3#107", "w": "改默认表空间只影响之后创建的对象"},
    "1030131": {"s": ["B"], "c": ["A"], "r": "swtask3#131", "w": "表空间里还有对象时 DROP TABLESPACE 会报错"},
    "1030139": {"s": ["A"], "c": ["B"], "r": "swtask3#139", "w": "运行态遇 I/O 进阻塞态，不进就绪态"},
}


def main():
    changed = {}
    missing = {}
    checked = 0
    report = []
    for bank_file, bfilter, txt_file, parser in SRC:
        fp = os.path.join(ROOT, txt_file)
        if not os.path.exists(fp):
            report.append("[skip] %s 不存在" % txt_file)
            continue
        src = parser(fp)
        by_key = {}
        for e in src:
            by_key.setdefault(norm(e["q"]), e)
        bank = load_bank(bank_file, bfilter)
        hit = 0
        base = BASEID.get(bank_file)
        for q in bank["questions"]:
            k = key(q)
            e = by_key.get(k)
            if e is None:
                # 退一步：按题号
                e = next((x for x in src if x["no"] == (q.get("no") or -1)), None)
            if e is None:
                missing.setdefault(bank_file + ":" + str(bfilter), []).append(q.get("no"))
                continue
            hit += 1
            checked += 1
            sa = sorted(e["a"])
            ca = sorted([str(x).upper() for x in (q.get("a") or [])])
            if not sa:
                continue
            if sa != ca:
                # 站点 id 规则与 tools/build_site.py 一致
                qid = q.get("id") or (base + int(q.get("seq") or q.get("no")))
                changed[str(qid)] = {
                    "s": sa, "c": ca,
                    "r": "%s#%d" % (txt_file, e["no"]),
                }
        report.append("[ok] %-18s b=%-6s 源 %4d 题，匹配 %4d" % (bank_file, bfilter or "-", len(src), hit))

    # 存疑：源卷选项里混进「【安全考点】」占位项，字母整体错位，站内按技术事实改过字母
    for k, v in changed.items():
        v["w"] = "原卷选项含占位项「【安全考点】」，字母整体错位，站内按技术事实改过"

    auto_n = len(changed)
    changed.update(MANUAL)

    out = {
        "schema": "tkc.answersrc/1",
        "meta": {
            "checked": checked,
            "changed": len(changed),
            "auto": auto_n,
            "manual": len(MANUAL),
            "note": "s=文档/原卷答案，c=站内当前答案；两者不同即站内改过答案，答题界面必须标出来。",
        },
        "map": changed,
    }
    with io.open(os.path.join(DATA, "answer-source.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1, sort_keys=True)
    print("\n".join(report))
    print("自动比对 %d 题命中差异 %d 处，人工核账 %d 处，合计 %d 处" % (checked, auto_n, len(MANUAL), len(changed)))


if __name__ == "__main__":
    main()