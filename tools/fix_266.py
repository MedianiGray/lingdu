# -*- coding: utf-8 -*-
"""修 #266：VRM 不负责给虚拟机分配 IP，答案 ABCD → ABD"""
import json, os
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
p = os.path.join(D, "cloud-prov.json")
d = json.load(open(p, encoding="utf-8"))
for q in d["questions"]:
    if q["seq"] == 266:
        if q["a"] != ["A", "B", "D"]:
            q["a"] = ["A", "B", "D"]
            q["answerNote"] = "原卷多选全选；为虚拟机分配 IP 由 DHCP/端口组完成，不属 VRM 职责，故去掉 C。"
        print("266 ->", q["a"])
json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)