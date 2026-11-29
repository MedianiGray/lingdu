import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
p = os.path.join(ROOT, "data", "questions.json")
d = json.load(open(p, encoding="utf-8"))
rep = []

def find(qid):
    for x in d["questions"]:
        if x["id"] == qid:
            return x
    return None

# 13184：平台把「减少磁盘I/O开销，缩短开发周期」在斜杠处拆成两项，合并回一项
x = find(13184)
if x and len(x["o"]) == 5:
    x["o"] = x["o"][:3] + ["减少磁盘I/O开销，缩短开发周期"]
    x["a"] = ["A", "B", "C", "D"]
    rep.append({"id": 13184, "action": "merge-io-option", "after": x["o"]})

# 13350：同样在「I/O」处被拆开，合并后四项全为正确项
x = find(13350)
if x and len(x["o"]) == 5:
    merged = x["o"][0].rstrip("/") + "/O开销，缩短开发周期"
    merged = merged.replace("I/O开销", "I/O开销")
    x["o"] = [merged] + x["o"][2:]
    x["a"] = ["A", "B", "C", "D"]
    rep.append({"id": 13350, "action": "merge-io-option", "after": x["o"]})

json.dump(d, open(p, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
json.dump({"repairs": rep}, open(os.path.join(ROOT, "data", "repairs.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=2)
print(json.dumps(rep, ensure_ascii=False, indent=2))
