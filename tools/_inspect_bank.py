import json, os
B = r"C:\Users\35342\Doubao\chats\2026-11-27\new-chat-3\题库"
d = json.load(open(os.path.join(B, "bank19.json"), encoding="utf-8"))
print(type(d), len(d))
print(json.dumps(d[0], ensure_ascii=False)[:1200])
