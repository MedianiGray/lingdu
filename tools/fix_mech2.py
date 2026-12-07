# -*- coding: utf-8 -*-
"""修 basesw 76 / 136(+swtask3 26 题型) / cloudexam 36 题型，补 cloudpub 4 条解析"""
import json, os

D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")


def load(fn):
    return json.load(open(os.path.join(D, fn), encoding="utf-8"))


def save(fn, d):
    json.dump(d, open(os.path.join(D, fn), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


bs = load("base-sw.json")
sw = load("sets/swtask3.json")
cx = load("cloud-exam-2023.json")
ex = load("explain.json")

# 1) basesw 76：选项 "\I" 是 "\l" 的转录错误；\l 列库，答案应为 A
for q in bs["questions"]:
    if q["seq"] == 76:
        q["o"] = ["\\l", "\\d", "\\s"]
        q["a"] = ["A"]
        q["answerNote"] = "选项「\\I」为「\\l」的转录误识（大写 I 与 l 混淆）；\\l 列出所有数据库及描述，答案修正为 A。"
        print("basesw76 ->", q["o"], q["a"])

# 2) basesw 136 / swtask3 26：StratoVirt 支持 aarch64 与 x86，是双答案，题型应为多选
for q in bs["questions"]:
    if q["seq"] == 136:
        q["t"] = "m"
        q["tip"] = (q.get("tip", "") + "；含两个正确项（aarch64、x86），按多选处理。").strip("；")
        print("basesw136 t ->", q["t"])
for q in sw["questions"]:
    if q["no"] == 26:
        q["t"] = "m"
        print("swtask3 26 t ->", q["t"])

# 3) cloudexam 36：只有 A 成立的多选，题型改单选更贴合
for q in cx["questions"]:
    if q["no"] == 36:
        q["t"] = "s"
        q["tip"] = "原卷标注多选，实际仅 A 项成立，按单选处理。"
        print("cloudexam36 t ->", q["t"])

# 4) cloudpub 4 条解析
CP = {
 34: ("没给答案：NFS 客户端支持范围各版本口径不一",
      "选项把 Windows 7 与 Windows Server 2008 并列作为「NFS 客户端」的候选，而华为教材在不同版本里对 Windows 侧支持范围的写法不一致（有的只写 Server 版，有的写含 Win7 客户端组件），无法据单一版本判定该不该选 B/C，本题如实留空，不作为得分依据。考点：NFS 是 Unix 系原生协议，Windows 需要额外安装 Client for NFS 组件。"),
 44: ("A 只做全量备份，恢复点必然是最新一次备份",
      "全量备份每次把数据整体复制一份，任何时刻可恢复到的最近时点就是最后一次全量完成的时间，不会更细；要更细的恢复点必须叠加增量/差异或快照。考点：RPO 由备份策略决定，全量-only 的 RPO = 备份周期。"),
 45: ("没给答案：自动追加的编号位数随版本不同",
      "批量创建 LUN 时系统会在名称后自动追加序号，位数取决于产品版本的命名规则（2 位补零与 3 位补零都出现过），题干未指明版本，无法判定 B/C 哪个对，本题如实留空。考点：这类题要认「版本相关」的坑，别用单版本经验当通例。"),
 49: ("没给答案：FusionManager 里该用哪种虚拟机部署，版本口径不一",
      "同一套虚拟防火墙 / 负载均衡 / DHCP 服务，在早期版本里要求部署为 VSAM（虚拟服务应用虚拟机），后期版本改为 PVM（物理/通用虚拟机形态）也能承载，题干未给版本，A/B 无法唯一确定，本题留空。考点：先判「这道题的答案是否随版本变化」，再决定答不答。"),
}
for no, (why, text) in CP.items():
    ex["cloudpub:%d" % no] = {"w": text, "s": "华为云 ICT 公开练习卷", "d": "公开卷逐题解析"}
mb = ex.setdefault("meta", {}).setdefault("banks", {})
mb["cloudpub"] = len([k for k in ex if k.startswith("cloudpub:")])
mb["basesw"] = len([k for k in ex if k.startswith("basesw:")])
mb["swtask3"] = len([k for k in ex if k.startswith("swtask3:")])
ex["meta"]["total"] = len([k for k in ex if ":" in k])

save("base-sw.json", bs)
save("sets/swtask3.json", sw)
save("cloud-exam-2023.json", cx)
save("explain.json", ex)
print("cloudpub 解析", mb["cloudpub"], "总解析", ex["meta"]["total"])