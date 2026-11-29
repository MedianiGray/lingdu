#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""三层一致性校验：平台原始 JSON(bank16-19) ↔ 全量 CSV ↔ 站点 questions.json。
逐题比对题干、选项、答案、题型、题号；输出不一致明细。
"""
import json, os, csv, re

SRC = r"C:\Users\35342\Doubao\chats\2026-11-27\new-chat-3\题库"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LETTERS = "ABCDEFGH"
BANKS = [("bank19.json", "hcia"), ("bank17.json", "chain"), ("bank18.json", "rag"), ("bank16.json", "agent")]


def norm(s):
    return re.sub(r"[\s\u3000]", "", s or "")


def load_raw():
    raw = {}
    for fn, key in BANKS:
        for q in json.load(open(os.path.join(SRC, fn), encoding="utf-8")):
            d = q.get("data") or {}
            if not d:
                continue
            opts = sorted(d.get("answers") or [], key=lambda a: a.get("answerIdx", 0))
            idx = [int(x) for x in str(d.get("rightAnswer") or "").split(",") if x.strip().isdigit()]
            raw[d["questionsID"]] = {
                "b": key,
                "q": (d.get("title") or "").strip(),
                "o": [(o.get("answer") or "").strip() for o in opts],
                "a": [LETTERS[i] for i in sorted(idx) if i < len(LETTERS)],
                "t": {"单选": "s", "多选": "m", "判断题": "j"}.get((d.get("questionType") or {}).get("quesTypeName", ""), "s"),
            }
    return raw


def load_csv():
    out = {}
    with open(os.path.join(SRC, "题库_全量.csv"), encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            opts = []
            for p in (r["选项"] or "").split("|"):
                p = p.strip()
                m = re.match(r"^[A-H][\.．、]\s*(.+)$", p)
                opts.append((m.group(1) if m else p).strip())
            ans = sorted(re.sub(r"[^A-H]", "", x) for x in re.split(r"[、,，/]", r["正确答案"]) if re.sub(r"[^A-H]", "", x))
            out[int(r["题目ID"])] = {
                "q": (r["题干"] or "").strip(),
                "o": opts,
                "a": ans,
                "no": int(r["题号"]),
                "t": {"单选": "s", "多选": "m", "判断题": "j"}.get((r["题型"] or "").strip(), "s"),
            }
    return out


raw, csvd = load_raw(), load_csv()
site = json.load(open(os.path.join(ROOT, "data", "questions.json"), encoding="utf-8"))["questions"]
site_by_id = {x["id"]: x for x in site}
rd = json.load(open(os.path.join(ROOT, "data", "removed.json"), encoding="utf-8"))
removed = {x["id"]: x for x in (rd["removed"] if isinstance(rd, dict) else rd)}
rp = json.load(open(os.path.join(ROOT, "data", "repairs.json"), encoding="utf-8"))
repaired = set(rp.get("split", []) + rp.get("merged", []) + rp.get("repaired", []))
consolidated = {rp.get("consolidated_dup")} if rp.get("consolidated_dup") else set()
synth = {9999050}

print("原始平台题目数:", len(raw), " CSV 行数:", len(csvd), " 站点题数:", len(site))

diff_q = diff_o = diff_a = diff_t = 0
bad = []
for qid, r in raw.items():
    s = site_by_id.get(qid)
    if not s or qid in repaired:
        continue
    if norm(r["q"]) != norm(s["q"]):
        diff_q += 1; bad.append(("题干", qid))
    if [norm(x) for x in r["o"]] != [norm(x) for x in s["o"]]:
        diff_o += 1; bad.append(("选项", qid))
    if r["a"] != sorted(s["a"]):
        diff_a += 1; bad.append(("答案", qid))
    if r["t"] != s["t"]:
        diff_t += 1; bad.append(("题型", qid))

print("站点 vs 平台原始 JSON 不一致 → 题干:%d 选项:%d 答案:%d 题型:%d（已标注修复 %d 题另行核对）" % (diff_q, diff_o, diff_a, diff_t, len(repaired)))
print("不一致明细(前10):", bad[:10])

# CSV 与平台原始比对
c_q = c_o = c_a = c_t = 0
cbad = []
for qid, r in raw.items():
    c = csvd.get(qid)
    if not c:
        cbad.append(("缺行", qid)); continue
    if norm(r["q"]) != norm(c["q"]): c_q += 1; cbad.append(("题干", qid))
    if [norm(x) for x in r["o"]] != [norm(x) for x in c["o"]]: c_o += 1; cbad.append(("选项", qid))
    if r["a"] != c["a"]: c_a += 1; cbad.append(("答案", qid))
    if r["t"] != c["t"]: c_t += 1; cbad.append(("题型", qid))
print("CSV vs 平台原始 JSON 不一致 → 题干:%d 选项:%d 答案:%d 题型:%d 缺行:%d" % (c_q, c_o, c_a, c_t, sum(1 for x in cbad if x[0] == "缺行")))
print("CSV 不一致明细(前10):", cbad[:10])

# 站点缺哪些（允许合并掉的完全重复）
missing = [qid for qid in raw if qid not in site_by_id]
unexpected = [qid for qid in missing if qid not in consolidated]
print("原始有、站点无:", len(missing), "其中预期合并:", [q for q in missing if q in consolidated], "意外缺失:", unexpected)
# 站点多出（允许 13127 拆出的第 50 题补录）
extra = [qid for qid in site_by_id if qid not in raw]
unexpected_extra = [qid for qid in extra if qid not in synth]
print("站点有、原始无:", extra, "其中预期补录:", [q for q in extra if q in synth], "意外多出:", unexpected_extra)
print("结论:", "一致" if not unexpected and not unexpected_extra and diff_q + diff_o + diff_a + diff_t == 0 else "需复核")
