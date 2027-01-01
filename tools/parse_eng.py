# -*- coding: utf-8 -*-
"""解析大学英语期末练习卷（试卷 docx + 参考答案 docx）→ 客观题结构。

只取「机器能判、原文能对上」的三类：
  Part II 阅读理解（每题 A–D，答案在答案卷表格里按 5 题一组给出）
  Part IV 语法填空（词库 A–J，答案卷给「字母 + 变形后的词」）
  Part III 句子匹配（答案卷给「1 A 2 C … 」，选项是被标号的 7 个段落，太长，只记答案）
作文与翻译是主观题，只在卷页照录，不入题库——机器判不了的不装能判。
"""
import re
import sys

sys.path.insert(0, __file__.rsplit("/", 1)[0])
import docx_text

PART_RE = re.compile(r"^Part\s+([IVX]+)　?\s*([A-Za-z ]+)")
Q_RE = re.compile(r"^(\d+)\.\s+(.+)$")
OPT_SPLIT = re.compile(r"[　\t]+")
OPT_ONE = re.compile(r"^([A-D])[.．]\s*(.+)$")
ANS_TAB_RE = re.compile(r"^[A-D]$")
MATCH_RE = re.compile(r"(\d+)\s+([A-G])")


def _options(chunk):
    """把 'A. xx　B. yy' 或 'A. xx' 拆成 [(A, xx), ...]，保序。"""
    out = []
    for piece in OPT_SPLIT.split(chunk):
        m = OPT_ONE.match(piece.strip())
        if m:
            out.append((m.group(1), m.group(2).strip()))
    return out


def parse_paper(path):
    ls = docx_text.lines(path)
    part = ""
    items = []
    i, n = 0, len(ls)
    while i < n:
        ln = ls[i]
        m = PART_RE.match(ln)
        if m:
            part = "Part " + m.group(1)
            i += 1
            continue
        m = Q_RE.match(ln)
        if m and part == "Part II":
            no = int(m.group(1))
            stem = m.group(2).strip()
            opts = []
            j = i + 1
            while j < n and len(opts) < 4:
                if PART_RE.match(ls[j]) or Q_RE.match(ls[j]):
                    break
                opts += _options(ls[j])
                j += 1
            items.append({"part": "II", "no": no, "stem": stem, "opts": opts})
            i = j
            continue
        i += 1
    return part, items


def parse_answers(path):
    """答案卷按 Part 分流：Part II 阅读、Part IV 填空、Part V 词汇都用「题号 / 答案」五题一组，
    不分 Part 就会互相覆盖（卷一的 Part V 1–5 会把 Part II 1–5 的答案盖掉）。"""
    ls = docx_text.lines(path)
    mcq, cloze, vocab, match = {}, {}, {}, {}
    cur = ""
    i, n = 0, len(ls)
    while i < n:
        ln = ls[i]
        m = PART_RE.match(ln)
        if m:
            cur = "Part " + m.group(1)
            i += 1
            continue
        if ln.strip() == "题号":
            nums, j = [], i + 1
            while j < n and re.match(r"^\d+$", ls[j].strip()):
                nums.append(int(ls[j].strip()))
                j += 1
            if j < n and ls[j].strip() == "答案":
                vals, k = [], j + 1
                while k < n and len(vals) < len(nums):
                    vals.append(ls[k].strip())
                    k += 1
                if len(vals) == len(nums) and nums:
                    bucket = {"Part II": mcq, "Part IV": cloze, "Part V": vocab}.get(cur)
                    if bucket is not None:
                        for q, v in zip(nums, vals):
                            bucket[q] = v
                i = k
                continue
        if cur == "Part III":
            for q, letter in MATCH_RE.findall(ln):
                match[int(q)] = letter
        i += 1
    return mcq, cloze, vocab, match


if __name__ == "__main__":
    import glob
    base = "/tmp/zipx/yingyu/英语/"
    for k in ("一", "二", "三"):
        paper = base + "大学英语期末练习卷_%s.docx" % k
        ans = base + "大学英语期末练习卷_%s_参考答案.docx" % k
        _p, items = parse_paper(paper)
        mcq, cloze, vocab, match = parse_answers(ans)
        got = [it for it in items if it["no"] in mcq]
        print("卷%s 阅读题 %d（有答案 %d）| 填空 %d | 词汇 %d | 匹配 %d"
              % (k, len(items), len(got), len(cloze), len(vocab), len(match)))
        print("   阅读答案", " ".join("%d%s" % (q, l) for q, l in sorted(mcq.items())))
        bad = [it["no"] for it in items if len(it["opts"]) != 4]
        print("   选项数不为 4 的题:", bad[:8])
