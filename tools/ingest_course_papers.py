# -*- coding: utf-8 -*-
"""把两门课的练习卷 docx 拆成「题库」+「卷页数据」。

口径（先定死，免得后面自己糊）：
  题库只收机器能判、原文能对上的客观题：英语取 Part II 阅读 15 + Part IV 语法填空 10；
  近代史取单选 20 + 多选 10 + 判断 10。作文、翻译、材料分析、论述这些主观题不入题库，
  只在卷页照录原文与参考答案——机器判不了的不装能判。
  卷页把两件事记全：试卷逐行原文、参考答案逐行原文，另给一张客观题答案速查表可核。

用法：python3 -X utf8 tools/ingest_course_papers.py <解压目录>
产物：data/banks/eng-final.json、data/banks/hist-modern.json、
      data/papers/eng-final.json、data/papers/hist-modern.json
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import docx_text
import parse_eng
import parse_hist

ROOT = os.path.dirname(HERE)
BANK_DIR = os.path.join(ROOT, "data", "banks")
PAPER_DIR = os.path.join(ROOT, "data", "papers")

EN_BASE = 1100000
HI_BASE = 1120000
VOL = ("一", "二", "三")


def _dump(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)


def eng(src):
    base = os.path.join(src, "英语")
    qs, papers = [], []
    for idx, vol in enumerate(VOL, 1):
        pl = os.path.join(base, "大学英语期末练习卷_%s.docx" % vol)
        al = os.path.join(base, "大学英语期末练习卷_%s_参考答案.docx" % vol)
        _part, items = parse_eng.parse_paper(pl)
        mcq, cloze, _vocab, match = parse_eng.parse_answers(al)
        blank_text = _cloze_stems(docx_text.lines(pl))
        bank_no = {}
        n = 0
        for it in items:
            ans = mcq.get(it["no"])
            if not ans or len(it["opts"]) != 4:
                continue
            n += 1
            bank_no[it["no"]] = EN_BASE + idx * 1000 + n
            qs.append({
                "no": n, "t": "s",
                "q": it["stem"],
                "o": [o[1] for o in it["opts"]],
                "a": [ans], "af": "",
                "topic": "卷%s · 阅读理解" % vol,
                "tip": "", "seq": EN_BASE + idx * 1000 + n,
                "answerNote": "答案见《练习卷（%s）参考答案》Part II 表格（原答案：%s）" % (vol, ans),
                "vol": "卷" + vol, "part": "II",
            })
        bank = _cloze_bank(docx_text.lines(pl), _part_of(docx_text.lines(pl), "Part IV"), cloze, blank_text)
        for c in bank:
            n += 1
            bank_no["IV-%d" % c["no"]] = EN_BASE + idx * 1000 + n
            qs.append({
                "no": n, "t": "s",
                "q": c["stem"],
                "o": c["opts"], "a": [c["ans"]], "af": "",
                "topic": "卷%s · 语法填空" % vol,
                "tip": "", "seq": EN_BASE + idx * 1000 + n,
                "answerNote": c["note"],
                "vol": "卷" + vol, "part": "IV",
            })
        papers.append({
            "key": "eng-final", "vol": "卷" + vol, "no": idx,
            "title": "大学英语期末考试练习卷（%s）" % vol,
            "exam": docx_text.lines(pl), "ans": docx_text.lines(al),
            "map": bank_no,
            "counts": {"阅读单选": len(items), "语法填空": len(bank), "句子匹配": len(match)},
        })
    meta = {
        "key": "eng-final", "name": "大学英语 · 期末练习卷（三套）", "case": "H", "base": EN_BASE,
        "source": "本人上传《大学英语期末练习卷》一/二/三 + 同套参考答案 docx（2027-01-02）",
        "note": "只把机器能判的客观题入库：Part II 阅读 15 题、Part IV 语法填空 10 题，共 25 题/卷。"
                "作文、句子匹配、翻译、词汇匹配的原文与参考答案在各自卷页照录，不硬凑成题库。",
        "ingestedAt": "",
    }
    stats = {"n": len(qs), "s": len(qs), "m": 0, "j": 0, "f": 0,
             "withAnswer": len(qs), "blank": 0, "dropped": 0}
    _dump(os.path.join(BANK_DIR, "eng-final.json"),
          {"schema": "tkc.bank/1", "meta": meta, "stats": stats, "questions": qs})
    _dump(os.path.join(PAPER_DIR, "eng-final.json"), papers)
    return qs, papers


def _part_of(ls, name):
    for i, l in enumerate(ls):
        if l.startswith(name):
            return i
    return -1


def _cloze_stems(ls):
    """从 Part IV 的正文里，把含 (N)________ 的句子抽出来做题干。"""
    i = _part_of(ls, "Part IV")
    j = _part_of(ls, "Part V")
    if i < 0:
        return {}
    seg = ls[i + 1:j if j > 0 else len(ls)]
    # 词库那一行也在这段里，且不含句号，会跟第一句粘成一句；从句号空白的正文行开始取
    st = 0
    for k, l in enumerate(seg):
        if re.search(r"\(\d{1,2}\)_{3,}", l):
            st = k
            break
    body = " ".join(seg[st:])
    out = {}
    for sent in re.split(r"(?<=[.!?])\s+", body):
        for m in re.finditer(r"\((\d{1,2})\)_+", sent):
            out[int(m.group(1))] = sent.strip()
    return out


def _word_bank(ls):
    i = _part_of(ls, "Part IV")
    if i < 0:
        return []
    for l in ls[i:i + 4]:
        if re.match(r"^A[.．]\s*\S", l):
            out = []
            for piece in re.split(r"[　\t]+", l):
                m = re.match(r"^([A-J])[.．]\s*(.+)$", piece.strip())
                if m:
                    out.append((m.group(1), m.group(2).strip()))
            return out
    return []


def _cloze_bank(ls, _i, cloze, blank_text):
    bank = []
    for letter_word in [_ for _ in ()]:
        pass
    for no in sorted(cloze):
        raw = cloze[no]
        m = re.match(r"^([A-J])\s*(.+)$", raw)
        if not m:
            continue
        letter, word = m.group(1), m.group(2).strip()
        wb = _word_bank(ls)
        if not any(x[0] == letter for x in wb):
            continue
        stem = blank_text.get(no) or ("第 %d 空：______" % no)
        bank.append({
            "no": no, "stem": stem,
            "opts": [x[1] for x in wb], "ans": letter,
            "note": "词库 %s 项；正确答案 %s，填 %s（原答案：%s）" % (
                len(wb), letter, wb[[x[0] for x in wb].index(letter)][1], word if word else "原形"),
        })
    return bank


def hist(src):
    base = os.path.join(src, "近代史")
    qs, papers = [], []
    jmap = {"单项选择题": "s", "多项选择题": "m", "判断题": "s"}
    for idx, vol in enumerate(VOL, 1):
        fn = [f for f in os.listdir(base) if f.startswith("练习卷" + vol) and "答案" in f][0]
        path = os.path.join(base, fn)
        title = re.sub(r"（答案与得分点）\.docx$", "", fn)
        parsed = parse_hist.parse(path)
        bank_no, n = {}, 0
        for p in parsed:
            if p["sec"] not in jmap:
                continue
            n += 1
            qid = HI_BASE + idx * 1000 + n
            if p["sec"] == "判断题":
                bank_no["%s-%d" % (p["sec"], p["no"])] = qid
                qs.append({
                    "no": n, "t": "s", "q": p["stem"],
                    "o": ["正确", "错误"],
                    "a": ["A" if p["ans"] == "√" else "B"], "af": "",
                    "topic": "卷%s · 判断题" % vol, "tip": "", "seq": qid,
                    "answerNote": ("原答案：%s。" % p["ans"]) + (("辨析：" + p["note"]) if p["note"] else ""),
                    "vol": "卷" + vol, "part": p["sec"],
                })
            else:
                bank_no["%s-%d" % (p["sec"], p["no"])] = qid
                qs.append({
                    "no": n, "t": jmap[p["sec"]], "q": p["stem"],
                    "o": [o[1] for o in p["opts"]],
                    "a": list(p["ans"]), "af": "",
                    "topic": "卷%s · %s" % (vol, p["sec"]), "tip": "", "seq": qid,
                    "answerNote": "答案见《%s（答案与得分点）》原答案：%s" % (title, p["ans"]),
                    "vol": "卷" + vol, "part": p["sec"],
                })
        papers.append({
            "key": "hist-modern", "vol": "卷" + vol, "no": idx, "title": title,
            "exam": [x for x in docx_text.lines(path)],
            "ans": [], "map": bank_no,
            "counts": {k: sum(1 for p in parsed if p["sec"] == k) for k in ("单项选择题", "多项选择题", "判断题", "材料分析题", "论述题")},
            "subjective": [p for p in parsed if p["sec"] in ("材料分析题", "论述题")],
        })
    meta = {
        "key": "hist-modern", "name": "中国近现代史纲要 · 期末练习卷（三套）", "case": "I", "base": HI_BASE,
        "source": "本人上传《中国近现代史纲要》期末练习卷一/二/三（基础保分卷、重点强化卷、模拟冲刺卷）+ 答案与得分点 docx（2027-01-02）",
        "note": "单选 20 + 多选 10 + 判断 10，共 40 题/卷入题库；材料分析、论述的题目与得分点在卷页照录。",
        "ingestedAt": "",
    }
    stats = {"n": len(qs), "s": sum(1 for q in qs if q["t"] == "s"),
             "m": sum(1 for q in qs if q["t"] == "m"), "j": 0, "f": 0,
             "withAnswer": len(qs), "blank": 0, "dropped": 0}
    _dump(os.path.join(BANK_DIR, "hist-modern.json"),
          {"schema": "tkc.bank/1", "meta": meta, "stats": stats, "questions": qs})
    _dump(os.path.join(PAPER_DIR, "hist-modern.json"), papers)
    return qs, papers


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else "/tmp/zipx"
    e_qs, e_p = eng(src)
    h_qs, h_p = hist(src)
    print("英语：%d 题 / %d 卷" % (len(e_qs), len(e_p)))
    print("近代史：%d 题 / %d 卷" % (len(h_qs), len(h_p)))
    for p in e_p + h_p:
        print("  %s %s → 题库映射 %d 条，%s" % (p["key"], p["vol"], len(p["map"]), p["counts"]))


if __name__ == "__main__":
    main()
