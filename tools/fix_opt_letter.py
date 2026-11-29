import json, os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
p = os.path.join(ROOT, "data", "questions.json")
d = json.load(open(p, encoding="utf-8"))
fixed = []
for x in d["questions"]:
    if x["id"] in (13184, 13350):
        last = x["o"][-1]
        m = re.match(r"^[A-H][\.．、]\s*(.+)$", last)
        if m:
            x["o"][-1] = m.group(1).strip()
            fixed.append((x["id"], x["o"][-1]))
json.dump(d, open(p, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
print("fixed", fixed)
