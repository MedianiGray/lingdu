# -*- coding: utf-8 -*-
"""全库体检明细：按类别列出具体题号，供逐条处理。"""
import json, os, re, collections, difflib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")
SRC = [("questions.json", "hcia"), ("base-sw.json", "basesw"), ("net-bank.json", "netbank"),
       ("cloud-bank.json", "cloudpub"), ("cloud-prov.json", "cloudprov"),
       ("cloud-exam-2023.json", "cloudexam"), ("cloud-prov-final.json", "cloudfinal")]


def normq(s):
    return re.sub(r'[\s，,。.？?：:；;（）()、“”\'’\-—_/]', '', s or "")


banks = []
for fn, key in SRC:
    p = os.path.join(D, fn)
    if not os.path.exists(p):
        continue
    d = json.load(open(p, encoding="utf-8"))
    banks.append((key, d["questions"]))
setsdir = os.path.join(D, "sets")
if os.path.isdir(setsdir):
    for fn in sorted(os.listdir(setsdir)):
        if fn in ("index.json", "crosscheck.json"):
            continue
        d = json.load(open(os.path.join(setsdir, fn), encoding="utf-8"))
        banks.append((d["meta"]["key"], d["questions"]))

print("### 1. 缺答案")
for key, qs in banks:
    miss = [q for q in qs if not q.get("a")]
    if miss:
        c = collections.Counter(q.get("t") for q in miss)
        print(f'  {key}: {len(miss)} 题  题型 {dict(c)}  题号 {[str(q.get("no") or q.get("seq")) for q in miss][:60]}')

print("\n### 2. 判断题选项异常")
for key, qs in banks:
    for q in qs:
        if q.get("t") == "j" and (q.get("o") or [])[:2] != ["正确", "错误"]:
            print(f'  {key}#{q.get("no") or q.get("seq")} o={q.get("o")} a={q.get("a")} | {q.get("q","")[:60]}')

print("\n### 3. 多选题只有 1 个答案（可能是单选误标）")
for key, qs in banks:
    for q in qs:
        if q.get("t") == "m" and len(q.get("a") or []) == 1:
            print(f'  {key}#{q.get("no") or q.get("seq")} a={q.get("a")} | {q.get("q","")[:70]}')

print("\n### 4. 单选多答案")
for key, qs in banks:
    for q in qs:
        if q.get("t") == "s" and len(q.get("a") or []) > 1:
            print(f'  {key}#{q.get("no") or q.get("seq")} a={q.get("a")} | {q.get("q","")[:70]}')

print("\n### 5. 选项<2（排除填空）")
cnt = collections.Counter()
for key, qs in banks:
    for q in qs:
        if q.get("t") != "f" and len(q.get("o") or []) < 2:
            cnt[key] += 1
            if cnt[key] <= 6:
                print(f'  {key}#{q.get("no") or q.get("seq")} t={q.get("t")} o={q.get("o")} | {q.get("q","")[:60]}')
print("  按库统计:", dict(cnt))

print("\n### 6. 解析覆盖")
ex = json.load(open(os.path.join(D, "explain.json"), encoding="utf-8"))
keys = [k for k in ex if ":" in k]
bybank = collections.Counter(k.split(":")[0] for k in keys)
for key, qs in banks:
    n = len(qs)
    have = bybank.get(key, 0)
    print(f'  {key:11s} 真解析 {have:4d} / {n:4d}  ({have/n*100:5.1f}%)')
# 孤儿键
valid = {}
for key, qs in banks:
    for q in qs:
        valid[key + ":" + str(q.get("no") or q.get("seq"))] = q
orphan = [k for k in keys if k not in valid]
print("  孤儿解析键:", len(orphan), orphan[:12])

print("\n### 7. 跨库重复题干（同题多处收录）")
seen = {}
dup = []
for key, qs in banks:
    for q in qs:
        n = normq(q.get("q"))
        if len(n) < 12:
            continue
        seen.setdefault(n, []).append((key, q.get("no") or q.get("seq")))
for n, lst in seen.items():
    if len(lst) > 1:
        dup.append((n, lst))
print(f"  完全相同的题干 {len(dup)} 组，涉及 {sum(len(l) for _, l in dup)} 题")
c = collections.Counter()
for _, lst in dup:
    c[tuple(sorted(set(k for k, _ in lst)))] += 1
for k, v in c.most_common(12):
    print(f'    {v} 组: {" + ".join(k)}')

print("\n### 8. 答案可信度分布")
av = json.load(open(os.path.join(D, "answer-verify.json"), encoding="utf-8"))
print("  stats:", av.get("stats"))
print("  doubt:", len(av.get("doubt") or []), " reviewed:", len(av.get("reviewed") or []),
      " consistent:", len(av.get("consistent") or []), " platform:", len(av.get("platform") or []))
for it in (av.get("doubt") or [])[:10]:
    print("   doubt:", json.dumps(it, ensure_ascii=False)[:160])