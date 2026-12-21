# 从 WPS 题库文档里抽出"题干 + 四选项 + 正确答案 + 解析"
import json, io, re, os

ROOT = r"I:\UserData\35342\Doubao\chats\2026-11-27\new-chat-3\tiku-hub"
TD = os.path.join(ROOT, "data", "wps", "text")

Q_NO = re.compile(r"^\s*(\d{1,4})\s*[．.、]\s*(.{4,})$")
OPT = re.compile(r"^\s*([ABCD])\s*[．.、]\s*(.+)$")
ANS = re.compile(r"正确答案\s*[:：]\s*([ABCD]{1,4})")
EXP = re.compile(r"解析\s*[:：]\s*(.*)$")


def parse(docid):
    d = json.load(io.open(os.path.join(TD, docid + ".json"), encoding="utf-8"))
    t = (d.get("text") or "").replace("\r", "")
    lines = [l.strip() for l in t.split("\n")]
    qs, cur = [], None
    for ln in lines:
        if not ln:
            continue
        m = Q_NO.match(ln)
        if m:
            # 新题开始：上一题若完整先收
            if cur and cur.get("a") and len(cur["opts"]) >= 2:
                qs.append(cur)
            cur = {"no": int(m.group(1)), "t": m.group(2).strip(), "opts": [], "a": "", "exp": ""}
            continue
        if cur is None:
            continue
        mo = OPT.match(ln)
        if mo:
            cur["opts"].append([mo.group(1), mo.group(2).strip()])
            continue
        ma = ANS.search(ln)
        if ma:
            cur["a"] = ma.group(1).strip()
            mx = EXP.search(ln)
            if mx:
                cur["exp"] = mx.group(1).strip()
            continue
        mex = EXP.match(ln)
        if mex:
            cur["exp"] = (cur["exp"] + " " + mex.group(1)).strip()
            continue
        # 其余行当题干续行（PDF 折行）
        if not cur["opts"] and not cur["a"]:
            cur["t"] += ln
        elif cur["a"] and len(cur["exp"]) < 400:
            cur["exp"] += ln
    if cur and cur.get("a") and len(cur["opts"]) >= 2:
        qs.append(cur)

    # 清洗：选项去重、补全 A-D
    out = []
    for q in qs:
        seen, opts = set(), []
        for k, v in q["opts"]:
            if k in seen:
                # 同名选项（解析里的 A./B. 列表）——出现重复字母就截到此为止
                break
            seen.add(k)
            opts.append({"k": k, "t": v})
        if len(opts) < 2 or not q["a"]:
            continue
        q["opts"] = opts
        out.append(q)
    return out, d


if __name__ == "__main__":
    for did in ["545148750371", "545141162979"]:
        qs, d = parse(did)
        print("=" * 24, did, d.get("n"), "| 抽出", len(qs), "题")
        import collections
        c = collections.Counter(len(q["opts"]) for q in qs)
        print("选项数分布:", dict(c))
        for q in qs[:3]:
            print("Q%d %s" % (q["no"], q["t"][:60]))
            for o in q["opts"]:
                print("   ", o["k"], o["t"][:40])
            print("    答案", q["a"], "| 解析", q["exp"][:60])
