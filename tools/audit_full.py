# -*- coding: utf-8 -*-
"""全量机械体检：答案合法性与结构问题（a 为字母列表，t: s单选 m多选 j判断 f填空）"""
import json, os, re, collections

D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
FILES = [
    ("hcia", "questions.json", "no"), ("basesw", "base-sw.json", "seq"),
    ("netbank", "net-bank.json", "seq"), ("cloudpub", "cloud-bank.json", "no"),
    ("cloudprov", "cloud-prov.json", "seq"), ("cloudexam", "cloud-exam-2023.json", "no"),
    ("cloudfinal", "cloud-prov-final.json", "no"), ("swtask3", "sets/swtask3.json", "no"),
]
ex = json.load(open(os.path.join(D, "explain.json"), encoding="utf-8"))
issues = collections.defaultdict(list)
tot = ans = 0
L = "ABCDEFGH"

for key, fn, kf in FILES:
    d = json.load(open(os.path.join(D, fn), encoding="utf-8"))
    qs = d["questions"]
    n = a = 0
    for q in qs:
        n += 1
        no = q[kf]
        qid = "%s:%s" % (key, no)
        t = q.get("t")
        opt = q.get("o") or []
        A = q.get("a") or []
        words = len(re.sub(r'[\s\W_]+', '', q.get("q", "")))
        if not q.get("q"):
            issues["题干为空"].append(qid)
        if words < 4:
            issues["题干过短"].append("%s(%d字)" % (qid, words))
        if not opt and t != "f":
            issues["无选项"].append(qid)
        if t == "j":
            if len(opt) != 2:
                issues["判断选项非2项"].append("%s(%d项)" % (qid, len(opt)))
            if A and (len(A) != 1 or A[0] not in ("A", "B")):
                issues["判断答案非A/B"].append("%s(%s)" % (qid, "".join(A)))
        if t == "s" and len(A) > 1:
            issues["单选多答案"].append("%s(%s)" % (qid, "".join(A)))
        if t == "m" and len(A) == 1:
            issues["多选仅1答案"].append("%s(%s)" % (qid, "".join(A)))
        if t == "m" and len(A) >= len(opt) and len(opt) > 1:
            issues["多选全选"].append("%s(%d/%d)" % (qid, len(A), len(opt)))
        for ch in A:
            if ch not in L:
                issues["答案非法字符"].append("%s(%s)" % (qid, "".join(A)))
            elif L.index(ch) >= len(opt):
                issues["答案越界"].append("%s(%s,opt=%d)" % (qid, "".join(A), len(opt)))
        if len(set(A)) != len(A):
            issues["答案重复字母"].append("%s(%s)" % (qid, "".join(A)))
        if opt:
            ded = [re.sub(r'\s+', '', str(x)) for x in opt]
            if len(set(ded)) != len(ded):
                issues["选项内部重复"].append(qid)
        if t == "f" and not (A or (q.get("af") or "").strip()):
            issues["填空无答案"].append(qid)
        if t == "f" and A:
            issues["填空竟有字母答案"].append("%s(%s)" % (qid, "".join(A)))
        if A or (q.get("af") or "").strip():
            a += 1
        if qid not in ex:
            issues["缺解析:" + key].append(str(no))
    tot += n
    ans += a
    have = len([k for k in ex if k.startswith(key + ":")])
    print("%-11s %4d 题  有答案 %4d  解析 %4d (%3.0f%%)" % (key, n, a, have, have / n * 100))

print("---")
have = len([k for k in ex if ":" in k])
print("合计 %d 题，有答案 %d (%.1f%%)，解析 %d (%.1f%%)" % (tot, ans, ans / tot * 100, have, have / tot * 100))
print()
for k, v in sorted(issues.items(), key=lambda x: -len(x[1])):
    if k.startswith("缺解析"): 
        print("[%s] %d 条" % (k, len(v))); continue
    print("[%s] %d 条：%s%s" % (k, len(v), ", ".join(v[:16]), " …" if len(v) > 16 else ""))
if not issues:
    print("机械层零问题")
print("ISSUE_KEYS", len([k for k in issues]))