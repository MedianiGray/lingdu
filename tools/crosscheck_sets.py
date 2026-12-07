# -*- coding: utf-8 -*-
"""套 ↔ 既有库 交叉比对：找出同一道题的两种转录在答案上是否互相打架。

用法：python tools/crosscheck_sets.py <setkey> <bankkey>
输出：data/sets/crosscheck.json（按 套key:题号 标记） + 控制台清单
判定口径：题干归一化后相似度 ≥ 0.86 视为同一题；答案集合不同即记为「双版不一致」。
"""
import json, os, re, sys, difflib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETS = os.path.join(ROOT, "data", "sets")


def norm(s):
    return re.sub(r'[\s，,。.？?：:；;（）()、\"“”\'’\-—_/]', '', s or "")


def main():
    key, bank = sys.argv[1], sys.argv[2]
    sp = os.path.join(SETS, key + ".json")
    sd = json.load(open(sp, encoding="utf-8"))
    bd = json.load(open(os.path.join(ROOT, "data", bank.replace("basesw", "base-sw")
                                     .replace("cloudprov", "cloud-prov") + ".json"), encoding="utf-8"))
    bq = bd["questions"]
    bno_key = "seq" if "seq" in (bq[0] if bq else {}) else "no"
    pool = [(q, norm(q["q"])) for q in bq]

    flags, matched, unmatched = {}, 0, []
    for q in sd["questions"]:
        n = norm(q["q"])
        best, br = None, 0
        for b, nb in pool:
            r = difflib.SequenceMatcher(None, n, nb).ratio()
            if r > br:
                br, best = r, b
        if br < 0.86:
            unmatched.append((q, br))
            continue
        matched += 1
        ba = best.get("a") or []
        if sorted(q.get("a") or []) != sorted(ba):
            flags[key + ":" + str(q["no"])] = {
                "bank": bank, "no": best.get(bno_key),
                "a": ba, "r": round(br, 2),
                "q": q["q"][:80],
                "state": "缺答案" if not ba else "答案不同",
            }

    cp = os.path.join(SETS, "crosscheck.json")
    old = json.load(open(cp, encoding="utf-8")) if os.path.exists(cp) else {"meta": {}, "q": {}}
    # 先清掉本套旧标记：改过编号后再合并会把旧键当成新题
    for k in list(old["q"].keys()):
        if k.split(":")[0] == key:
            old["q"].pop(k)
    old["q"].update(flags)
    old["meta"] = {"set": key, "bank": bank, "matched": matched,
                   "total": len(sd["questions"]), "conflict": len(flags),
                   "unmatched": len(unmatched)}
    json.dump(old, open(cp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    print("可对上 %d / %d，答案不一致 %d，对不上 %d" % (matched, len(sd["questions"]), len(flags), len(unmatched)))
    for k, v in flags.items():
        print("  套%s vs 库#%s [%s] %s" % (k.split(":")[1], v["no"], v["state"], v["q"][:56]))
    for q, r in unmatched:
        print("  对不上 套#%s r=%.2f %s" % (q["no"], r, q["q"][:56]))


if __name__ == "__main__":
    main()