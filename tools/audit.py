# -*- coding: utf-8 -*-
"""全库体检：结构、答案、解析覆盖、重复题、可疑错位。

用法：python tools/audit.py [--fix]
"""
import json, os, re, sys, itertools, collections, difflib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")


def load(name):
    p = os.path.join(D, name)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None


def normq(s):
    return re.sub(r'[\s，,。.？?：:；;（）()、“”\'’\-—_/]', '', s or "")


def main():
    banks = []  # (key, name, [questions])
    src = [("questions.json", "hcia"), ("base-sw.json", "basesw"), ("net-bank.json", "netbank"),
           ("cloud-bank.json", "cloudpub"), ("cloud-prov.json", "cloudprov"),
           ("cloud-exam-2023.json", "cloudexam"), ("cloud-prov-final.json", "cloudfinal")]
    for fn, key in src:
        d = load(fn)
        if not d:
            print("缺文件", fn)
            continue
        banks.append((key, os.path.basename(fn), d["questions"], d))

    # 站内实际 id / no 的最终形态要看 build，这里按数据源各自体检
    print("=" * 78)
    print("一、每库基本盘")
    print(f'{"库":10s} {"题数":>5s} {"有答案":>6s} {"单选":>5s} {"多选":>5s} {"判断":>5s} {"填空":>5s}  答案率')
    tot = collections.Counter()
    for key, fn, qs, d in banks:
        t = collections.Counter(q.get("t") for q in qs)
        wa = sum(1 for q in qs if q.get("a"))
        tot["n"] += len(qs); tot["wa"] += wa
        for k, v in t.items():
            tot[k] += v
        print(f'{key:10s} {len(qs):5d} {wa:6d} {t.get("s",0):5d} {t.get("m",0):5d} {t.get("j",0):5d} {t.get("f",0):5d}  {wa/len(qs)*100:5.1f}%')

    # 上传套
    setsdir = os.path.join(D, "sets")
    if os.path.isdir(setsdir):
        for fn in sorted(os.listdir(setsdir)):
            if fn in ("index.json", "crosscheck.json"):
                continue
            d = json.load(open(os.path.join(setsdir, fn), encoding="utf-8"))
            qs = d["questions"]
            t = collections.Counter(q.get("t") for q in qs)
            wa = sum(1 for q in qs if q.get("a"))
            print(f'{"套:"+d["meta"]["key"]:10s} {len(qs):5d} {wa:6d} {t.get("s",0):5d} {t.get("m",0):5d} {t.get("j",0):5d}  {wa/len(qs)*100:5.1f}%')
            banks.append((d["meta"]["key"], fn, qs, d))

    print("-" * 78)
    print(f'合计 {tot["n"]} 题，带答案 {tot["wa"]} 题（{tot["wa"]/tot["n"]*100:.1f}%）')

    print()
    print("=" * 78)
    print("二、结构体检")
    issues = collections.Counter()
    detail = []
    for key, fn, qs, d in banks:
        seen_id = set()
        for q in qs:
            no = q.get("no") or q.get("seq")
            tag = f'{key}#{no}'
            if not (q.get("q") or "").strip():
                issues["空题干"] += 1; detail.append((tag, "空题干", ""))
            o = q.get("o") or []
            if len(o) < 2:
                issues["选项<2"] += 1; detail.append((tag, "选项不足", str(o)[:50]))
            if any(not (x or "").strip() for x in o):
                issues["空选项"] += 1; detail.append((tag, "有空选项", str(o)[:50]))
            a = q.get("a") or []
            for ch in a:
                if ch not in "ABCDEFGH":
                    issues["答案非字母"] += 1; detail.append((tag, "答案非字母", str(a)))
                    break
            if a and ord(max(a)) - 65 >= len(o):
                issues["答案超选项范围"] += 1; detail.append((tag, "答案超范围", f'a={a} opts={len(o)}'))
            if q.get("t") == "j":
                if o[:2] != ["正确", "错误"]:
                    issues["判断题选项异常"] += 1
                    detail.append((tag, "判断题选项", str(o)[:40]))
                if a and a[0] not in ("A", "B"):
                    issues["判断题答案异常"] += 1
            if q.get("t") == "m" and len(a) == 1:
                issues["多选只有1个答案"] += 1; detail.append((tag, "多选单答案", q.get("q", "")[:40]))
            if q.get("t") == "s" and len(a) > 1:
                issues["单选多答案"] += 1; detail.append((tag, "单选多答案", f'a={a} {q.get("q","")[:34]}'))
    for k, v in issues.most_common():
        print(f'  {k:16s} {v}')
    if not issues:
        print("  无结构性异常")
    return banks, detail, issues


if __name__ == "__main__":
    main()