import json, csv, os, re, sys
SRC = r"C:\Users\35342\Doubao\chats\2026-11-27\new-chat-3\题库"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for qid in [13184, 13350]:
    print("=== id", qid)
    for fn in ["bank19.json", "bank17.json", "bank18.json", "bank16.json"]:
        for q in json.load(open(os.path.join(SRC, fn), encoding="utf-8")):
            d = q.get("data") or {}
            if d.get("questionsID") == qid:
                opts = sorted(d.get("answers") or [], key=lambda a: a.get("answerIdx", 0))
                print("RAW", fn, repr(d.get("title"))[:80])
                for o in opts:
                    print("   ", o.get("answerIdx"), repr(o.get("answer")))
                print("   rightAnswer", d.get("rightAnswer"))
    with open(os.path.join(SRC, "题库_全量.csv"), encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            if int(r["题目ID"]) == qid:
                print("CSV 选项:", repr(r["选项"]))
    site = json.load(open(os.path.join(ROOT, "data", "questions.json"), encoding="utf-8"))["questions"]
    for x in site:
        if x["id"] == qid:
            print("SITE 选项:", [repr(o) for o in x["o"]], "答案", x["a"])
