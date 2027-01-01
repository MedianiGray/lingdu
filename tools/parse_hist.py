# -*- coding: utf-8 -*-
"""解析《中国近现代史纲要》练习卷（答案与得分点 docx）→ 题目结构。

答案卷把「题干＋选项＋【答案：X】」放在同一份里，所以只解析答案卷：
题目、选项、答案、辨析四样同源，避免试卷/答案两份对不上。
"""
import re
import sys

sys.path.insert(0, __file__.rsplit("/", 1)[0])
import docx_text

SEC_RE = re.compile(r"^[一二三四五]、\s*(.+?)(?:（.*)?$")
ITEM_RE = re.compile(r"^(\d+)\.\s*(.+?)\s*【答案：\s*([A-D]+)\s*】\s*$")
JUDGE_RE = re.compile(r"^(\d+)\.\s*(.+?)\s*【答案：\s*([√×])\s*】\s*(?:【辨析】\s*(.*))?$")
OPT_RE = re.compile(r"^([A-D])[.．]\s*(.+)$")
SUB_RE = re.compile(r"^（\s*(\d+)\s*）\s*(.+)")
POINT_RE = re.compile(r"^[①②③④⑤⑥⑦⑧⑨⑩]")


def parse(path):
    ls = docx_text.lines(path)
    sec = ""
    out = []
    i = 0
    n = len(ls)
    while i < n:
        ln = ls[i]
        m = SEC_RE.match(ln)
        if m and len(ln) < 40:
            sec = m.group(1).strip()
            i += 1
            continue

        # 客观题：单选 / 多选（答案字母）
        m = ITEM_RE.match(ln)
        if m and sec in ("单项选择题", "多项选择题"):
            no = int(m.group(1))
            stem, ans = m.group(2), m.group(3)
            opts = []
            j = i + 1
            while j < n:
                mo = OPT_RE.match(ls[j])
                if not mo:
                    break
                opts.append((mo.group(1), mo.group(2).strip()))
                j += 1
            out.append({"sec": sec, "no": no, "stem": stem, "opts": opts, "ans": ans, "note": ""})
            i = j
            continue

        # 判断题
        m = JUDGE_RE.match(ln)
        if m and sec == "判断题":
            out.append({"sec": sec, "no": int(m.group(1)), "stem": m.group(2),
                        "opts": [], "ans": m.group(3), "note": (m.group(4) or "").strip()})
            i += 1
            continue

        # 主观题：材料分析 / 论述
        if sec in ("材料分析题", "论述题"):
            if ln.startswith("材料：") or ln.startswith("【参考答案") or POINT_RE.match(ln):
                i += 1
                continue
            # 论述题只有一行题干；材料分析题的题干以（1）（2）开头，可能连续两行
            qs = [ln]
            i += 1
            while sec == "材料分析题" and i < n and SUB_RE.match(ls[i]):
                qs.append(ls[i])
                i += 1
            pts = []
            while i < n and not POINT_RE.match(ls[i]) and not SEC_RE.match(ls[i]):
                if ls[i].startswith("【参考答案"):
                    i += 1
                    continue
                i += 1
            while i < n and POINT_RE.match(ls[i]):
                pts.append(ls[i])
                i += 1
            out.append({"sec": sec, "no": len([x for x in out if x["sec"] == sec]) + 1,
                        "stem": "\n".join(qs), "opts": [], "ans": "", "note": "\n".join(pts)})
            continue

        i += 1
    return out


if __name__ == "__main__":
    for p in sys.argv[1:]:
        qs = parse(p)
        from collections import Counter
        c = Counter(q["sec"] for q in qs)
        print(p.split("/")[-1], dict(c))
        for q in qs[:2] + qs[20:22] + qs[30:32]:
            print("  ", q["sec"], q["no"], q["stem"][:40], q["ans"], len(q["opts"]))
