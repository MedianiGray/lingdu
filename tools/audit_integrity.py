# -*- coding: utf-8 -*-
"""全量结构合法性校验：对做题台全部题库做机器可判定的硬检查。

只判「结构是否合法」，不判内容对错（内容对错由 verify_answers / 平台负责）。
退出码非 0 表示存在硬错误，可纳入构建前检查。
"""
import json, os, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
TAG_NAMES = {"安全考点", "无线考点", "数通考点"}
FILES = [
    ("questions.json", "questions"),
    ("cloud-prov.json", "questions"),
    ("base-sw.json", "questions"),
    ("net-bank.json", "questions"),
    ("cloud-bank.json", "questions"),
    ("cloud-exam-2023.json", "questions"),
    ("cloud-prov-final.json", "questions"),
]
VALID_TYPES = {"s", "m", "j", "f"}


def load_all():
    out = []
    per_file = {}
    for fn, key in FILES:
        d = json.load(open(os.path.join(DATA, fn), encoding="utf-8"))
        qs = d[key]
        per_file[fn] = len(qs)
        for q in qs:
            q = dict(q)
            q["_file"] = fn
            out.append(q)
    return out, per_file


def main():
    Q, per_file = load_all()
    errors = []
    no_answer = []
    by_type = collections.Counter()

    for q in Q:
        qid = q.get("id", q.get("no", "?"))
        where = f'{q["_file"]}:{qid}'
        t = q.get("t")
        by_type[t] += 1

        if t not in VALID_TYPES:
            errors.append(f"{where} 非法题型 {t!r}")
            continue
        if not str(q.get("q", "")).strip():
            errors.append(f"{where} 题干为空")

        if t == "f":
            af = str(q.get("af", "")).strip()
            if not af:
                errors.append(f"{where} 填空无参考答案 af")
            elif af in TAG_NAMES:
                errors.append(f"{where} 填空 af 为考点标签误填：{af}")
            continue

        opts = q.get("o") or []
        if not opts or (t != "j" and len(opts) < 2):
            errors.append(f"{where} 选项缺失或不足：{len(opts)} 个")
        if len(set(map(str, opts))) != len(opts):
            errors.append(f"{where} 存在重复选项")

        ans = q.get("a") or []
        if not ans:
            no_answer.append(where)  # 自判/无答案，单独统计不算硬错误
            continue

        # 答案字母越界
        for x in ans:
            idx = ord(x) - 65
            if idx < 0 or idx >= len(opts):
                errors.append(f"{where} 答案字母 {x} 越界（共 {len(opts)} 选项）")

        if t in ("s", "j") and len(ans) != 1:
            errors.append(f"{where} {t} 应恰好 1 个答案，实际 {len(ans)}：{ans}")
        if t == "m" and len(ans) < 2:
            # 文档核定的多选允许只剩 1 项：官方文档已排除其余选项时，不为了凑数造假
            if not q.get("docVerify"):
                errors.append(f"{where} 多选答案少于 2 个：{ans}")
        if len(set(ans)) != len(ans):
            errors.append(f"{where} 答案字母重复：{ans}")

    print("各文件题数：", per_file)
    print("题型分布：", dict(by_type))
    print("总题数：", len(Q))
    print("无答案（走自判）：", len(no_answer))
    print("结构硬错误：", len(errors))
    for e in errors[:50]:
        print("  ERROR", e)
    if len(errors) > 50:
        print("  ... 其余", len(errors) - 50, "条省略")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
