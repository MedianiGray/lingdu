# -*- coding: utf-8 -*-
"""完整性修复（一次性、可审计）：修复 audit_integrity 暴露的三类硬错误。

1. questions.json：4 道题干标注「（多选）」却被归为判断(j) → 改多选(m)，同步 banks 统计；
2. net-bank.json：10 道题选项被源 docx 换行劈碎 → 按 GROUPS 合并回完整选项，
   原卷答案字母按「合并后第 N 个完整选项」保持不变（顺序与原卷一致）；
3. net-bank.json：no.1501 选项缺失、af 为标签误填的残缺题 → 移出做题台，记入 removed.json。

幂等：仅当题目的当前碎片数与预期一致时才处理，已修复则跳过。
"""
import json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")

# 题干明确写「（多选）」却被误判为 j 的题：id -> 所属 bank
J_TO_M = {13001: "chain", 13002: "chain", 13004: "chain", 12906: "agent"}

# 碎裂选项合并分组（0-based 碎片序号）；每组合并为一个完整选项
GROUPS = {
    60:  [[0, 1], [2, 3], [4], [5, 6]],
    122: [[0, 1], [2, 3], [4, 5], [6, 7]],
    350: [[0], [1], [2, 3], [4, 5]],
    363: [[0, 1], [2], [3, 4], [5]],
    707: [[0, 1], [2], [3, 4], [5]],
    746: [[0, 1], [2, 3], [4], [5]],
    931: [[0, 1], [2], [3, 4], [5]],
    1041: [[0], [1, 2], [3, 4], [5]],
    1068: [[0, 1, 2], [3, 4, 5], [6], [7]],
}
DEDUP_NO = 311          # 纯重复选项，按出现顺序去重
DROP_NO = 1501          # 残缺题，移出做题台

# 第二批：括号未闭合 / 孤立字母标记导致的碎裂（audit 的「重复选项」未覆盖，由语义扫描发现）
GROUPS2 = {
    57:  [[0, 1], [2, 3], [4, 5], [6, 7]],
    380: [[0, 1], [2], [3, 4], [5, 6]],
    648: [[0, 1], [2], [3, 4], [5]],
    792: [[0], [1, 2], [3], [4]],
    794: [[0], [1, 2], [3, 4], [5]],
    1006: [[0, 1], [2], [3], [4]],
    1010: [[0], [1], [2, 3], [4]],
    1023: [[0], [1], [2, 3], [4]],
    1070: [[0], [1], [2, 3], [4]],
    377: [[0], [1], [2, 3]],
    649: [[0], [2], [4]],   # 跳过孤立的 "C."[1]、"D."[3] 字母标记
    659: [[0], [2], [4]],
    87:  [[1], [3], [5]],   # 跳过 "A."[0]、"B."[2]、"C."[4] 标记；原卷答案 B=一定相同
}


def join_parts(opts, idxs):
    txt = " ".join(opts[i] for i in idxs)
    return re.sub(r"\s+", " ", txt).strip()


def fix_questions():
    p = os.path.join(DATA, "questions.json")
    d = json.load(open(p, encoding="utf-8"))
    moved = []
    for q in d["questions"]:
        if q["id"] in J_TO_M and q["t"] == "j":
            q["t"] = "m"
            moved.append(q["id"])
    for bid in set(J_TO_M.values()):
        cnt = sum(1 for i in J_TO_M if J_TO_M[i] == bid and i in moved)
        if cnt:
            d["banks"][bid]["j"] -= cnt
            d["banks"][bid]["m"] += cnt
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("questions j→m:", moved)


def fix_netbank():
    p = os.path.join(DATA, "net-bank.json")
    d = json.load(open(p, encoding="utf-8"))
    Q = d["questions"]
    merged, deduped, dropped = [], [], None

    all_groups = {**GROUPS, **GROUPS2}
    for q in Q:
        no = q["no"]
        if no in all_groups:
            spec = all_groups[no]
            idxs = [i for grp in spec for i in grp]
            # 尚未合并（选项数 ≠ 合并后组数）且所有碎片下标有效才处理
            if len(q["o"]) != len(spec) and all(i < len(q["o"]) for i in idxs):
                q["o"] = [join_parts(q["o"], grp) for grp in spec]
                merged.append(no)
        elif no == DEDUP_NO:
            seen, newo = set(), []
            for x in q["o"]:
                if x not in seen:
                    seen.add(x)
                    newo.append(x)
            if len(newo) != len(q["o"]):
                q["o"] = newo
                deduped.append(no)
        if no == DROP_NO:
            dropped = q

    if dropped is not None:
        Q[:] = [q for q in Q if q["no"] != DROP_NO]

    # 答案字母越界保护
    for q in Q:
        for x in q.get("a", []):
            assert ord(x) - 65 < len(q["o"]), f'{q["no"]} 答案越界 {x}'

    # 重算统计
    qs = Q
    d["stats"] = {
        "n": len(qs),
        "s": sum(1 for q in qs if q["t"] == "s"),
        "m": sum(1 for q in qs if q["t"] == "m"),
        "j": sum(1 for q in qs if q["t"] == "j"),
        "f": sum(1 for q in qs if q["t"] == "f"),
        "withAnswer": sum(1 for q in qs if q.get("a") or q.get("af")),
        "blank": sum(1 for q in qs if not q.get("a") and not q.get("af")),
        "dropped": d["stats"].get("dropped", 0),
    }
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("netbank 合并:", merged)
    print("netbank 去重:", deduped)
    print("netbank 移除残缺题:", DROP_NO if dropped else None, "stats:", d["stats"])

    if dropped is not None:
        rp = os.path.join(DATA, "removed.json")
        r = json.load(open(rp, encoding="utf-8"))
        r["removed"].append({
            "id": 991501, "bank": "netbank", "no": DROP_NO,
            "why": "options-missing-af-tag",
            "detail": "原卷选项缺失、af 误填为「安全考点」，无法作答；题干存档，移出做题台。",
            "stem": dropped["q"],
        })
        json.dump(r, open(rp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def main():
    fix_questions()
    fix_netbank()


if __name__ == "__main__":
    main()
