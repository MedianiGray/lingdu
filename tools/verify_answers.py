# -*- coding: utf-8 -*-
"""答案验证分层：从构建内联数据自动检出「存疑」答案 → data/answer-verify.json

三层验证状态（前端按 id 匹配）：
- src：     答案来自带答案原卷，默认基线，可信但未独立核验
- doubt：   内部多源答案内容冲突，或原卷答案异常，必须平台裁决（本脚本自动检出）
- platform：已在官方平台作答、平台判分通过，由前端验证后回填（不写死）

口径：内部只「标疑」，不替平台定对错；OCR 错字导致的字面差异先归一再判，减少误报。
"""
import json, os, re, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HTML = os.path.join(ROOT, "docs", "index.html")
TAG_NAMES = {"安全考点", "无线考点", "数通考点"}


def load():
    src = open(HTML, encoding="utf-8").read()
    m = re.search(r'id="bankData"[^>]*>(.*?)</script>', src, re.S)
    return json.loads(m.group(1))["questions"]


def norm(s):
    return re.sub(r"[\s，。、；：（）()\.\,\;\:？?！!“”\"'’]", "", s).lower()


def right_text(q):
    if q["t"] == "f":
        return tuple(["F:" + q.get("af", "")])
    return tuple(sorted(q["o"][ord(x) - 65] for x in q.get("a", []) if ord(x) - 65 < len(q["o"])))


def main():
    Q = load()
    groups = collections.defaultdict(list)
    for q in Q:
        groups[norm(q["q"])[:60]].append(q)

    doubt = {}

    def mark(q, reason):
        doubt[q["id"]] = {"status": "doubt", "reason": reason}

    for k, v in groups.items():
        if len(v) < 2:
            continue
        nt = set(tuple(sorted(norm(t) for t in right_text(x))) for x in v)
        if len(nt) > 1:
            for x in v:
                mark(x, "多源答案内容不一致，待平台验证")

    for q in Q:
        if q["t"] == "f" and q.get("af") in TAG_NAMES:
            mark(q, "原卷答案疑为考点标签误填，待平台验证")

    out = {
        "schema": "tkc.verify/1",
        "stats": {"total": len(Q), "doubt": len(doubt),
                  "src": len(Q) - len(doubt), "platform": 0},
        "doubt": doubt,
    }
    dst = os.path.join(ROOT, "data", "answer-verify.json")
    json.dump(out, open(dst, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("verify:", out["stats"])


if __name__ == "__main__":
    main()
