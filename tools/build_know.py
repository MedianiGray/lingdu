# -*- coding: utf-8 -*-
"""题库 → 应知应会知识点卡（背诵用）

为什么要转：同一个知识点，做题时要判断、背知识点时要直接看；而两者内容必须
同源。这里只把已经入库的题（data/sets/rcd.json）翻成卡片，正面是要回忆的
问题，背面是要记住的答案，来源题号留在卡上，随时能对回原题。

凡源题库没有的（解析、党章原文补充条目）这里一律不造——宁缺，不编。

用法：python -X utf8 tools/build_know.py
产出：data/know/<库>.json、data/know/index.json
"""
import json
import os
from collections import Counter, OrderedDict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETS = os.path.join(ROOT, "data", "sets")
OUT = os.path.join(ROOT, "data", "know")

LETTERS = "ABCDEFGH"
TYPE_CN = {"s": "单选", "m": "多选", "j": "判断", "f": "填空"}


def card_of(q, key):
    """一题一张卡：f 是正面（要回忆的），b 是背面（要记住的）"""
    no = q.get("no")
    t = q.get("t")
    topic = q.get("topic") or "未归类"
    stem = (q.get("q") or "").strip()
    tip = q.get("tip") or ""
    opts = q.get("o") or []
    ans = q.get("a") or []
    af = (q.get("af") or "").strip()
    cid = "%s-k%s" % (key, no)

    if t == "f":
        # 填空：正面把空挖出来，背面给答案并还原整句
        front = stem.replace("()", "______")
        full = stem.replace("()", af) if ("()" in stem and af) else ""
        if tip.startswith("简答") or tip.startswith("论述"):
            kind = "qa"
            back = af or "（源题库未给参考答案）"
        elif tip.startswith("填空"):
            kind = "fill"
            back = af or "（源题库未给参考答案）"
            if full:
                back = af + "\n" + full
        else:
            kind = "qa"
            back = af or "（源题库未给参考答案）"
        return dict(id=cid, no=no, g=topic, k=kind, t=t, f=front, b=back, s=stem)

    if t == "j":
        return dict(id=cid, no=no, g=topic, k="judge", t=t,
                    f="判断对错：" + stem,
                    b=("正确" if ans and ans[0] == "正确" else "错误"), s=stem)

    # 单选 / 多选
    rows = []
    for i, o in enumerate(opts):
        rows.append(LETTERS[i] + " " + str(o).strip())
    front = stem + ("\n" + "\n".join(rows) if rows else "")
    picks = [a for a in ans if a in LETTERS]
    if not picks:
        back = "（源题库未给答案）"
    elif len(picks) == 1:
        i = LETTERS.index(picks[0])
        back = "正确答案：" + picks[0] + ("\n" + rows[i] if i < len(rows) else "")
    else:
        back = "正确答案：" + "、".join(picks) + "\n" + "\n".join(
            rows[LETTERS.index(p)] for p in picks if LETTERS.index(p) < len(rows))
    return dict(id=cid, no=no, g=topic, k=("multi" if t == "m" else "single"), t=t,
                f=front, b=back, s=stem)


def build(src, key, name, case):
    path = os.path.join(SETS, src + ".json")
    d = json.load(open(path, encoding="utf-8"))
    qs = d.get("questions") or []
    cards = [card_of(q, key) for q in qs]
    cards = [c for c in cards if c.get("f")]
    groups = Counter(c["g"] for c in cards)
    order = [g for g, _ in groups.most_common()]
    # 先按主题聚在一起，段切出来才是成块的知识，不是跳来跳去
    cards.sort(key=lambda c: (order.index(c["g"]), c["no"]))
    for i, c in enumerate(cards):
        c["i"] = i + 1
    payload = OrderedDict()
    payload["schema"] = "tkc.know/1"
    payload["meta"] = OrderedDict([
        ("key", key), ("name", name), ("case", case),
        ("from", d.get("meta", {}).get("source", src)),
        ("count", len(cards)),
        ("groups", [{"g": g, "n": groups[g]} for g in order]),
        ("note", "卡片全部由已入库题目翻成：正面是要回忆的问题，背面是要记住的答案；"
                 "不做题的讲解，也不补源题库里没有的内容。"),
    ])
    payload["cards"] = cards
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, key + ".json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))
    return payload


def main():
    libs = []
    p = build("rcd", "rcd", "入党积极分子 · 应知应会", "F")
    libs.append(OrderedDict([
        ("key", "rcd"), ("name", p["meta"]["name"]), ("case", "F"),
        ("count", p["meta"]["count"]), ("file", "rcd.json"),
        ("groups", p["meta"]["groups"]),
    ]))
    idx = OrderedDict([("schema", "tkc.knowidx/1"), ("libraries", libs)])
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "index.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(idx, f, ensure_ascii=False, separators=(",", ":"))
    print("know: %d 库 / %d 张卡" % (len(libs), sum(l["count"] for l in libs)))
    for l in libs:
        print("  %s · %s · %d 张 · 主题 %d 类" % (l["key"], l["name"], l["count"], len(l["groups"])))


if __name__ == "__main__":
    main()
