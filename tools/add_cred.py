# -*- coding: utf-8 -*-
"""给缺「可信度」档的解析补档：依据 data/answer-verify.json 的逐题核验状态，
分档写明 高 / 中 / 存疑 与依据。幂等：已有「可信度」的条目不动。"""
import json, io, re, os

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = lambda p: json.load(io.open(os.path.join(BASE, "data", p), encoding="utf-8"))

ex = J("explain.json")
ver = J("answer-verify.json")
plat = ver.get("platform") or {}
rev = ver.get("reviewed") or {}
con = ver.get("consistent") or {}
dbt = ver.get("doubt") or {}

# 各库 id 规则（与 tools/build_site.py 一致）
idmap = {}
for it in J("cloud-bank.json").get("questions", []):
    idmap["cloudpub:%s" % it.get("no")] = 960000 + int(it["no"])
for it in J("cloud-prov.json").get("questions", []):
    idmap["cloudprov:%s" % it.get("seq")] = 970000 + int(it["seq"])
for it in J("base-sw.json").get("questions", []):
    idmap["basesw:%s" % it.get("seq")] = 980000 + int(it["seq"])
for it in J("cloud-exam-2023.json").get("questions", []):
    idmap["cloudexam:%s" % it.get("no")] = 1010000 + int(it["no"])
for it in J("cloud-prov-final.json").get("questions", []):
    idmap["cloudfinal:%s" % it.get("no")] = 1020000 + int(it["no"])
try:
    sets = J("sets").get("sets", [])
except Exception:
    sets = []
if not sets:
    p = os.path.join(BASE, "data", "sets")
    for fn in os.listdir(p):
        if fn.endswith(".json"):
            d = json.load(io.open(os.path.join(p, fn), encoding="utf-8"))
            order = d.get("order", 0)
            for it in d.get("questions", []):
                idmap["%s:%s" % (d.get("key") or fn[:-5], it.get("no"))] = 1030000 + order * 5000 + int(it["no"])


def cred(key):
    qid = idmap.get(key)
    sid = str(qid) if qid else ""
    if sid in plat:
        if plat[sid] == "ok":
            return "高——本题在华为人才在线平台实作答、平台判定与解析结论一致，属实测可核。"
        return "存疑——平台判定与本题答案不一致，答案以平台结果为准，此处保留差异说明。"
    if sid in rev:
        r = re.sub(r"\s+", "", rev[sid].get("reason", ""))[:40]
        return "高——已离线复核（%s），两版口径对得上。" % r
    if sid in con:
        return "中——多源变体的答案内容一致，但无平台判分，属「两处以上对得上」而非实测。"
    if sid in dbt:
        r = re.sub(r"\s+", "", dbt[sid].get("reason", ""))[:44]
        return "存疑——%s。" % r
    return "中——答案随原卷给出、未独立核验；理由按考点与干扰项比对得出，可作为复测依据。"


n = 0
for k, v in ex.items():
    if k == "meta" or not isinstance(v, dict):
        continue
    w = v.get("w") or ""
    if "可信度" in w:
        continue
    if not w.strip():
        continue
    v["w"] = w.rstrip() + " 可信度：" + cred(k)
    n += 1

json.dump(ex, io.open(os.path.join(BASE, "data", "explain.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("补可信度", n, "条；仍缺", sum(1 for k, v in ex.items() if k != "meta" and "可信度" not in (v.get("w") or "")))