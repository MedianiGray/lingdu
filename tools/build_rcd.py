# -*- coding: utf-8 -*-
"""把《入党积极分子题库_刷题.html》内嵌的 Q 数组转成站点上传套格式（data/sets/rcd.json）

题目结构：id / t(fill|tf|single|multi|short|essay) / no / q / o / a
站点结构：tkc.set -> meta + stats + questions[no t q o a topic ...]
"""
import json, collections, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = r"I:\Users\35342\Downloads\入党积极分子题库_刷题.html"

s = open(SRC, encoding="utf-8").read()
i = s.index("const Q = ")
j = s.index("\n", i)
Q = json.loads(s[i + len("const Q = "):j].strip().rstrip(";"))

# 主题归类：越具体的先判，宽泛词（党员/人民）放后面，否则「一大…党员」会被吞进程序题
TOPIC = [
    (("纪律", "处分", "廉洁", "作风", "两个务必", "八项规定", "党内监督", "问责"), "党的纪律与作风"),
    (("入党", "预备党员", "转正", "介绍人", "宣誓", "誓词", "党龄", "积极分子", "申请人"), "党员与入党程序"),
    (("一大", "二大", "三大", "遵义", "长征", "延安", "抗战", "抗日战争", "解放战争", "新中国成立",
      "改革开放", "新时代", "百年", "建党", "成立", "历史"), "党史与历程"),
    (("马克思", "列宁", "毛泽东", "邓小平", "三个代表", "科学发展观", "习近平", "理论", "行动指南", "纲领"), "指导思想与理论"),
    (("民主集中制", "中央委员会", "全国代表大会", "支部", "委员会", "选举", "党组", "组织生活", "组织制度"), "党的组织制度"),
    (("党章", "党徽", "党旗", "准则", "条例"), "党章党规"),
    (("性质", "宗旨", "先锋队", "领导核心", "初心", "使命", "群众", "为人民服务", "根本利益"), "党的性质与宗旨"),
    (("党员", "党的组织", "党的领导", "党的建设", "执政"), "党的基础知识"),
]


def topic_of(text):
    for kws, name in TOPIC:
        for k in kws:
            if k in text:
                return name
    return "党的基础知识"


def letters(a):
    return [ch for ch in str(a or "").upper() if "A" <= ch <= "F"]


out, issues = [], []
order = {"single": 0, "multi": 1, "tf": 2, "fill": 3, "short": 4, "essay": 5}
Q.sort(key=lambda x: (order.get(x.get("t"), 9), x.get("no") or 0))

n = 0
for x in Q:
    t = x.get("t")
    n += 1
    item = {"no": n, "q": x["q"].replace("\u0001", "()"), "o": [], "a": [],
            "topic": topic_of(x["q"]), "srcNo": x.get("id")}
    if t == "single":
        item["t"] = "s"
        item["o"] = [o[1] for o in x["o"]]
        item["a"] = letters(x["a"])
        if len(item["a"]) != 1:
            issues.append(["single", x["id"], x["a"]])
    elif t == "multi":
        item["t"] = "m"
        item["o"] = [o[1] for o in x["o"]]
        item["a"] = letters(x["a"])
        if len(item["a"]) < 2:
            issues.append(["multi", x["id"], x["a"]])
    elif t == "tf":
        item["t"] = "j"
        item["o"] = ["正确", "错误"]
        item["a"] = letters(x["a"]) or ["A"]
        if item["a"][0] not in ("A", "B"):
            issues.append(["tf", x["id"], x["a"]])
    elif t == "fill":
        item["t"] = "f"
        item["af"] = x["a"]
        item["tip"] = "填空题：先自己写，提交后对照参考答案判对错"
    elif t in ("short", "essay"):
        item["t"] = "f"
        item["af"] = x["a"]
        item["tip"] = ("简答题：先在纸上列要点，提交后对照参考答案自判" if t == "short"
                       else "论述题：先想清层次与要点，提交后对照参考答案自判")
    else:
        issues.append(["unknown-type", x["id"], t])
        continue
    if item["t"] in ("s", "m") and any(ord(l) - 65 >= len(item["o"]) for l in item["a"]):
        issues.append(["ans-out-of-range", x["id"], x["a"], len(item["o"])])
    if not (item["a"] or item.get("af")):
        issues.append(["no-answer", x["id"]])
    out.append(item)

cnt = collections.Counter(i["t"] for i in out)
stats = {"n": len(out), "s": cnt["s"], "m": cnt["m"], "j": cnt["j"], "f": cnt["f"],
         "withAnswer": sum(1 for i in out if (i["a"] or i.get("af"))), "dropped": 0}
meta = {
    "key": "rcd", "name": "入党积极分子题库",
    "source": "入党积极分子题库_刷题.html（用户上传，132 题：单选 23 / 多选 20 / 判断 30 / 填空 36 / 简答 16 / 论述 7）",
    "uploaded": "2026-12-20",
    "note": "一套一库：党章党规、党史、指导思想、纪律与入党程序各归主题；填空与简答/论述按「先写后对照参考答案自判」处理。",
    "case": "F",
}
doc = {"schema": "tkc.set/1", "meta": meta, "stats": stats, "questions": out}
json.dump(doc, open(os.path.join(ROOT, "data", "sets", "rcd.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)

log = [
    "total %d %s" % (len(out), json.dumps(stats, ensure_ascii=False)),
    "topics " + json.dumps(collections.Counter(i["topic"] for i in out).most_common(), ensure_ascii=False),
    "issues %d" % len(issues),
] + [json.dumps(x, ensure_ascii=False) for x in issues[:20]]
open(os.path.join(ROOT, "tools", "_rcd_stats.txt"), "w", encoding="utf-8").write("\n".join(log))
