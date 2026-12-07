# -*- coding: utf-8 -*-
"""公开卷 3 道存疑题补推定答案（极简档也要有一句答案）"""
import json, os

D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")

ANS = {
 34: (["A", "D"], "推定 A、D：Solaris 与 AIX 是 NFS 原生客户端；Windows 需要另装 Client for NFS 组件，教材多数版本不把它算作 NFS 服务端直接支持的系统。"),
 45: (["A"], "推定「正确」：DeviceManager 批量创建 LUN 时按 3 位数字（001、002…）自动追加编号，这是多数版本的实际行为；个别精简版本为 2 位。"),
 49: (["C"], "推定 C（VSAM）：FusionManager 的虚拟防火墙、负载均衡、DHCP 由 VSAM 这类「虚拟服务应用」虚拟机承载，PVM 是通用业务虚拟机形态。"),
}

cb = json.load(open(os.path.join(D, "cloud-bank.json"), encoding="utf-8"))
for q in cb["questions"]:
    if q["no"] in ANS:
        a, note = ANS[q["no"]]
        q["a"] = a
        q["inferred"] = True
        q["answerNote"] = note
        print(q["no"], "->", a)

cb["stats"]["withAnswer"] = len([q for q in cb["questions"] if q.get("a") or (q.get("af") or "").strip()])
json.dump(cb, open(os.path.join(D, "cloud-bank.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

vp = os.path.join(D, "answer-verify.json")
v = json.load(open(vp, encoding="utf-8"))
moved = 0
for no in ANS:
    qid = "9600%02d" % no
    qid = str(960000 + no)
    if qid in v.get("doubt", {}):
        v["doubt"].pop(qid)
        v.setdefault("reviewed", {})[qid] = {"reason": "公开卷问卷平台未给答案；按华为云/ICT 教材口径推定（版本差异已记入答案来由）", "by": "site", "at": "2026-12-07"}
        moved += 1
st = v.setdefault("stats", {})
st["doubt"] = len(v.get("doubt", {}))
st["reviewed"] = len(v.get("reviewed", {}))
json.dump(v, open(vp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("doubt→reviewed", moved, "现存疑", st["doubt"])