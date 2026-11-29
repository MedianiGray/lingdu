import json, os, re
SRC = r"C:\Users\35342\Doubao\chats\2026-11-27\new-chat-3\题库"
BANKS = [("bank19.json", "HCIA-AI"), ("bank17.json", "技术链"), ("bank18.json", "DeepSeek+RAG"), ("bank16.json", "AIAgent")]

total = 0
for fn, name in BANKS:
    d = json.load(open(os.path.join(SRC, fn), encoding="utf-8"))
    arr = [x["data"] for x in d if x.get("data")]
    nos = []
    ids = []
    for q in arr:
        ids.append(q["questionsID"])
        # 题号不在 data 里，平台按数组顺序；用数组下标推断
        nos.append(len(nos) + 1)
    bad = [i for i, x in enumerate(arr) if not x.get("title") or not x.get("answers")]
    print(f"{name:12s} 记录={len(arr):3d}  ID范围={min(ids)}..{max(ids)}  重复ID={len(ids)-len(set(ids))}  空题干/空选项={len(bad)}")
    total += len(arr)
print("合计:", total)

# CSV 题号连续性
import csv
path = os.path.join(SRC, "题库_全量.csv")
rows = list(csv.DictReader(open(path, encoding="utf-8-sig", newline="")))
print("CSV 行数:", len(rows))
from collections import defaultdict
per = defaultdict(list)
for r in rows:
    per[r["题库"].strip()].append(int(r["题号"]))
for b, ns in per.items():
    ns = sorted(ns)
    miss = sorted(set(range(1, max(ns) + 1)) - set(ns))
    print(f"  {b:28s} 题号 {min(ns)}..{max(ns)} 共{len(ns)}  缺号={miss[:10]}{'...' if len(miss)>10 else ''}")

allno = sorted(int(r["题号"]) for r in rows)
print("全库题号:", min(allno), "..", max(allno), "缺号数:", len(set(range(1, max(allno) + 1)) - set(allno)), "重号数:", len(allno) - len(set(allno)))
allid = sorted(int(r["题目ID"]) for r in rows)
print("CSV 题目ID:", min(allid), "..", max(allid), "连续缺号:", len(set(range(min(allid), max(allid) + 1)) - set(allid)))

raw_ids = []
for fn, _ in BANKS:
    raw_ids += [x["data"]["questionsID"] for x in json.load(open(os.path.join(SRC, fn), encoding="utf-8")) if x.get("data")]
print("原始JSON题目ID:", min(raw_ids), "..", max(raw_ids), "条数:", len(raw_ids), "连续缺号:", len(set(range(min(raw_ids), max(raw_ids) + 1)) - set(raw_ids)))
print("CSV 与原始JSON ID集合一致:", set(allid) == set(raw_ids))
