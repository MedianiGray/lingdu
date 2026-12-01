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


# 经逐题复核确认「方向一致、非真冲突」的题（选项详略/题型差异导致自动匹配误报）
REVIEWED = {
    13001: "与 13402 同题：选项为详略关系，人类授权、参与在两题均选中，判定一致",
    13402: "与 13001 同题：监督/授权/参与，13001 为其子集，无矛盾",
    990952: "与 991418 同一 Port 知识点：多选 ABCD 全选，与判断「正确」方向一致",
    991418: "与 990952 同一 Port 知识点：判断「正确」，与多选全选方向一致",
}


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

    # RAG 索引组：权威工程资料口径不统一（预处理是否算索引），保留待平台裁决
    for rid in (13023, 13403):
        if rid in doubt:
            doubt[rid]["reason"] = "两版本答案不同（文档清洗/知识库预处理）；权威资料对「预处理是否属索引」口径不一，待平台验证"

    # 复核一致覆盖：把已逐题确认方向一致的伪冲突从 doubt 移到 reviewed
    reviewed = {}
    for rid, why in REVIEWED.items():
        if rid in doubt:
            del doubt[rid]
            reviewed[rid] = {"status": "reviewed", "reason": why}

    # 平台层只由 verify_platform.py 的 apply 写入，这里必须原样继承，不能被离线核验清零
    prev_path = os.path.join(ROOT, "data", "answer-verify.json")
    prev = json.load(open(prev_path, encoding="utf-8")) if os.path.exists(prev_path) else {}
    pmap = prev.get("platform") or {}
    vd_path = os.path.join(ROOT, "data", "platform-verdicts.json")
    vd = json.load(open(vd_path, encoding="utf-8")) if os.path.exists(vd_path) else {"cases": []}
    ok_ids = {c["id"] for c in vd.get("cases", []) if c.get("verdict") == "right"}
    tried_ids = {c["id"] for c in vd.get("cases", [])}
    for i in ok_ids:
        pmap[str(i)] = "ok"
    for i in tried_ids - ok_ids:
        pmap[str(i)] = "bad"

    out = {
        "schema": "tkc.verify/1",
        "stats": {"total": len(Q), "consistent": len(consistent), "reviewed": len(reviewed),
                  "doubt": len(doubt),
                  "src": len(Q) - len(consistent) - len(reviewed) - len(doubt),
                  "platform": len(ok_ids), "platformTried": len(tried_ids)},
        "consistent": consistent,
        "reviewed": reviewed,
        "doubt": doubt,
        "platform": pmap,
    }
    dst = os.path.join(ROOT, "data", "answer-verify.json")
    json.dump(out, open(dst, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("verify:", out["stats"])


if __name__ == "__main__":
    main()
