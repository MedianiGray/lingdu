# -*- coding: utf-8 -*-
"""答案验证分层：从构建内联数据做答案可信度核验 → data/answer-verify.json

四层验证状态（前端按 id 匹配）：
- src：        答案来自带答案原卷，未参与多源比对的默认基线
- consistent： 重复/变体题，正确项内容经模糊语义比对一致（错字、选项字母、题型形态差异已归一）
- doubt：      仅语义级硬冲突（同题、正确项内容确实矛盾）或原卷答案异常，必须平台裁决
- platform：   已在官方平台作答、平台判分通过，由前端验证后回填（不写死）

口径：内部只「标疑 / 确认一致」，不替平台定对错；模糊匹配阈值 0.85，达不到才进 doubt。
"""
import json, os, re, collections, difflib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HTML = os.path.join(ROOT, "docs", "index.html")
TAG_NAMES = {"安全考点", "无线考点", "数通考点"}
THRESH = 0.85

OCR_FIX = (("al", "ai"), ("图数", "函数"), ("furst", "first"), ("vrrf", "vrrp"),
           ("按口", "接口"), ("fusionpute", "fusioncompute"), ("故据", "数据"),
           ("fusionacess", "fusionaccess"), ("fusionaceess", "fusionaccess"))


def load():
    src = open(HTML, encoding="utf-8").read()
    m = re.search(r'id="bankData"[^>]*>(.*?)</script>', src, re.S)
    return json.loads(m.group(1))["questions"]


def norm(s):
    s = re.sub(r"[\s，。、；：（）()\.\,\;\:？?！!“”\"'’]", "", s).lower()
    for a, b in OCR_FIX:
        s = s.replace(a, b)
    return s


def sim(a, b):
    if a == b:
        return 1.0
    if a in b or b in a:
        return 0.92
    return difflib.SequenceMatcher(None, a, b).ratio()


def set_match(s1, s2):
    if not s1 or not s2:
        return 0.0
    used, tot = set(), 0.0
    for x in s1:
        best, bi = 0.0, -1
        for j, y in enumerate(s2):
            if j in used:
                continue
            v = sim(x, y)
            if v > best:
                best, bi = v, j
        used.add(bi)
        tot += best
    return tot / len(s1)


def right_set(q):
    if q["t"] == "f":
        return ["F:" + norm(q.get("af", ""))]
    return sorted(norm(q["o"][ord(x) - 65]) for x in q.get("a", [])
                  if ord(x) - 65 < len(q["o"]))


def main():
    Q = load()
    groups = collections.defaultdict(list)
    for q in Q:
        groups[norm(q["q"])[:60]].append(q)

    doubt, consistent = {}, {}

    for k, v in groups.items():
        if len(v) < 2:
            continue
        sets = [right_set(x) for x in v]
        hard = False
        for i in range(len(sets)):
            for j in range(i + 1, len(sets)):
                if set_match(sets[i], sets[j]) < THRESH:
                    hard = True
        for x in v:
            if hard:
                doubt[x["id"]] = {"status": "doubt", "reason": "多源答案语义冲突，待平台验证"}
            else:
                consistent[x["id"]] = {"status": "consistent", "reason": "多源变体答案内容一致"}

    for q in Q:
        if q["t"] == "f" and q.get("af") in TAG_NAMES:
            doubt[q["id"]] = {"status": "doubt", "reason": "原卷答案疑为考点标签误填，待平台验证"}

    out = {
        "schema": "tkc.verify/1",
        "stats": {"total": len(Q), "consistent": len(consistent), "doubt": len(doubt),
                  "src": len(Q) - len(consistent) - len(doubt), "platform": 0},
        "consistent": consistent,
        "doubt": doubt,
    }
    dst = os.path.join(ROOT, "data", "answer-verify.json")
    json.dump(out, open(dst, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("verify:", out["stats"])


if __name__ == "__main__":
    main()
