# -*- coding: utf-8 -*-
"""网络赛道 1500 题 docx → data/net-bank.json（schema tkc.bank/1，第 8 库）

源：网络赛道1500题-数通DCN安全.docx（zip 内，用户上传，非官方发布）
与 ingest_bank 的差异适配：
- 选项在同一段落内用换行分隔 → 先按 \\n 展开成逻辑行；
- 答案前缀是「正确答案:」→ 放宽答案正则；
- 小节标题是纯「单选题/多选题/判断题/填空题」→ 放宽小节正则；
- 题干自带【安全考点】【无线考点】【数通考点】→ 作为 topic 依据并从题面移除。
复用 ingest_bank 的切块、选项拆分与判分逻辑，不重写。
"""
import json, os, re
import docx
import ingest_bank as ib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = "/tmp/网络赛道1500题-数通DCN安全.docx"

# 适配本卷的正则（monkey-patch，仅本进程生效，不影响已封账两库的重跑口径）
ib.ANS = re.compile(r"^(?:正确)?答案\s*[:：]\s*(.*)$")
ib.SEC = re.compile(r"^(单选题|多选题|判断题|填空题)$|^[一二三四五六七八九十]+[、．.]\s*([^0-9]{1,10})$")

TAG = re.compile(r"【([^】]+)】")
TOPICS_NET = [
    ("网络安全", r"防火墙|安全区域|加密|散列|哈希|证书|攻击|病毒|VPN|IPSec|ACL|访问控制|认证|密码|MD5|SHA|SM[1234]|密钥"),
    ("无线 WLAN", r"WLAN|无线|AP|AC|CAPWAP|SSID|射频|信道|天线|802\.11|漫游|蓝牙|Wi-Fi|WiFi"),
    ("路由与交换", r"VLAN|路由|交换|OSPF|BGP|STP|RIP|端口|网关|MAC|IP|子网|掩码|三层|二层|交换机|路由器|VRP|VLANIF|聚合"),
]
TAG_MAP = {"安全考点": "网络安全", "无线考点": "无线 WLAN", "数通考点": "路由与交换"}


def logical_lines(path):
    d = docx.Document(path)
    out = []
    for p in d.paragraphs:
        for x in p.text.split("\n"):
            if x.strip():
                out.append(x.strip())
    return out


def strip_explains(lines):
    """解析区多行：从「解析:」起持续跳过，直到下一个题号或小节标题。"""
    out, on = [], False
    for ln in lines:
        if ln.startswith(ib.DROP_HEAD):
            on = True
            continue
        if on:
            if ib.QNO.match(ln) or (ib.SEC.match(ln) and len(ln) <= 18):
                on = False
            else:
                continue
        out.append(ln)
    return out


def topic_and_clean(q):
    """从题面提取【考点】定 topic，并把标签从题面删掉。"""
    m = TAG.search(q)
    if m and m.group(1) in TAG_MAP:
        t = TAG_MAP[m.group(1)]
    else:
        t = ib.topic_of(q, TOPICS_NET)
    q2 = TAG.sub("", q).strip()
    q2 = re.sub(r"\s{2,}", " ", q2)
    return t, q2


def main():
    blocks = ib.cut_blocks(strip_explains(logical_lines(SRC)))
    qs, dropped = [], 0
    for b in blocks:
        n = ib.normalize(b, TOPICS_NET)
        if n is None:
            dropped += 1
            continue
        if len(n["q"]) < 5:
            dropped += 1
            continue
        t, q2 = topic_and_clean(n["q"])
        n["topic"] = t
        n["q"] = q2
        if n["t"] == "f" and n.get("af") in TAG_MAP:
            n["tip"] = "；".join(x for x in [n["tip"], "原卷答案疑为考点标签误填，仅照录，请自行判断"] if x)
        qs.append(n)
    for i, q in enumerate(qs, 1):
        q["seq"] = i
    stats = {
        "n": len(qs),
        "s": sum(1 for q in qs if q["t"] == "s"),
        "m": sum(1 for q in qs if q["t"] == "m"),
        "j": sum(1 for q in qs if q["t"] == "j"),
        "f": sum(1 for q in qs if q["t"] == "f"),
        "withAnswer": sum(1 for q in qs if q["a"] or q["af"]),
        "blank": sum(1 for q in qs if not q["a"] and not q["af"]),
        "dropped": dropped,
    }
    out = {
        "schema": "tkc.bank/1",
        "meta": {"key": "netbank", "name": "网络赛道 · 省赛题库（数通 DCN 安全）",
                 "source": "网络赛道1500题-数通DCN安全.docx",
                 "note": "第三方整理的备赛 docx，非官方发布；数通/安全/无线方向，独立成第四例。"},
        "stats": stats, "questions": qs,
    }
    dst = os.path.join(ROOT, "data", "net-bank.json")
    json.dump(out, open(dst, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("net-bank:", stats)


if __name__ == "__main__":
    main()
