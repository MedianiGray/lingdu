# -*- coding: utf-8 -*-
"""看一节里的题目到底怎么存（选项在哪个字段、答案怎么写），好照实渲染。"""
import json

v = json.load(open(r"I:\UserData\35342\Doubao\chats\2026-11-27\new-chat-3\tiku-hub\data\passage\ict.json", encoding="utf-8"))
for L in v["lessons"][:2]:
    print("==", L["no"], L["title"])
    for q in L["questions"]:
        print(json.dumps(q, ensure_ascii=False)[:400])
    for b in L["blocks"][:2]:
        print("BLK", b.get("h"), "|", str(b.get("t"))[:260])
    print()
