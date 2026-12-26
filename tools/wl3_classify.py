# -*- coding: utf-8 -*-
"""三级网络技术题库：按考试知识域归类（单维度）。
v2：匹配对象从 topic 扩到 topic + 题干；细化优先级；剩余标 Z 待人工，不硬塞。
分类标准只用「考什么知识」一个维度；来源标签（真题/样卷/老真卷）与题型不参与分类。
"""
import json, os, sys, collections

ROOT = r"I:\AI\site\lingdu\data\banks"
BANKS = {
    "ncre3neta.json": "选择题A",
    "ncre3netb.json": "选择题B",
    "ncre3netzt.json": "填空真题",
    "wl3-cmd.json": "命令题",
    "wl3-fill.json": "填空专项",
    "wl3-big.json": "综合应用",
    "wl3-ipv6.json": "IPv6专项",
}

# (label, keywords, scope)  scope: t=topic 优先, b=both, q=仅题干
# 顺序即优先级：越具体越靠前
RULES = [
    # —— 极具体实体词，命中即定案 ——
    ("A 技术基础", ["SPOOLing", "布线", "NetWare", "Unix", "I/O", "编程语言", "文件系统", "作业管理", "设备管理", "进程调度", "虚拟页式", "地址越界", "磁带", "RPI", "中断", "进程", "作业", "页式", "存储管理", "操作系统的基本", "操作系统的功能", "计算机分类", "冯·诺依曼", "指令系统", "总线", "主板", "CPU", "内存"], "b"),
    ("B 局域网与组网", ["HiperLAN", "扩频", "蓝牙", "HomeRF", "综合布线", "工作区子系统", "水平子系统", "垂直干线", "设备间子系统", "管理子系统", "建筑群子系统", "双绞线", "光纤", "同轴", "STP", "UTP", "屏蔽"], "b"),
    ("C IP 与路由", ["子网", "掩码", "地址块", "网络地址", "广播地址", "主机号", "网关", "/30", "/26", "/24", "/23", "VLSM", "路由表", "下一跳", "OSPF", "RIP", "BGP", "聚合", "网络互联", "地址规划", "地址类别", "①处", "②处", "③处", "第 2 条报文", "IP 层目的地址", "目的 MAC", "主机 IP"], "b"),
    ("G 配置与实操", ["配置语句", "配置命令", "system-view", "ip route", "ip address", "access-list", "sysname", "视图", "命令模式", "Cisco 路由器", "Cisco路由器", "H3C", "VRP", "接口配置", "配置模式", "执行的命令", "POS 接口", "crc"], "b"),
    ("F 网络安全", ["加密", "密码", "认证", "签名", "防火墙", "病毒", "木马", "攻击", "入侵", "VPN", "证书", "PKI", "电子商务", "支付", "防病毒", "漏洞", "DES", "RSA", "MD5", "SHA", "数字信封"], "b"),
    ("E 管理与运维", ["网络管理", "SNMP", "MIB", "RMON", "抓包", "sniffer", "故障", "排障", "性能管理", "配置管理", "计费管理", "安全管理功能", "QoS", "可用性", "可靠性指标", "双机", "备份", "容灾", "审计", "监控", "流量监听", "Windows", "UNIX", "Linux", "域管理", "安全体系", "评估标准", "等级保护", "可信计算机"], "b"),
    ("D 应用服务", ["DNS", "域名", "WWW", "HTTP", "Web", "FTP", "邮件", "SMTP", "POP3", "IMAP", "DHCP", "租用时间", "流媒体", "服务器安装", "虚拟主机", "URL"], "b"),
    ("C IP 与路由", ["IPv6", "IPv4", "IP 服务", "传输层协议", "IP 数据报", "分片", "ARP", "ICMP", "NAT", "RIP", "OSPF", "BGP", "路由", "SDN", "OpenFlow", "MPLS", "三次握手", "TCP", "UDP"], "b"),
    ("B 局域网与组网", ["交换机", "集线器", "VLAN", "生成树", "STP", "RSTP", "MSTP", "无线", "WLAN", "SSID", "AP", "网卡", "MAC 地址", "主机 MAC", "PoE", "链路聚合", "堆叠", "冗余", "CSMA", "以太网", "局域网", "Trunk"], "b"),
    ("H 规划与设计", ["需求分析", "拓扑", "设备选型", "接入", "xDSL", "ADSL", "HFC", "SDH", "城域网", "设计原则", "网络规划"], "b"),
    ("A 技术基础", ["OSI", "TCP/IP", "体系结构", "参考模型", "数据通信", "编码", "调制", "多路复用", "传输速率", "带宽", "误码率", "服务器", "多媒体", "压缩", "图像", "音频", "计算机", "软件", "硬件", "网络技术演变", "RPR", "ITU-T", "IEEE 802", "网络技术发展", "网络技术演变", "发展趋势"], "b"),
]

SOURCE_TAGS = {"其他", "综合概念", "2025 真题", "老真卷", "官方样卷", "考试宝原库", "综合题模板"}

# topic 的「命名域前缀」是本数据集最可靠的信号，优先于任何关键词
PREFIX_MAP = [
    ("配置 ·", "G 配置与实操"),
    ("高级 ·", "G 配置与实操"),
    ("上机 ·", "G 配置与实操"),
    ("运维 ·", "E 管理与运维"),
    ("管理 ·", "E 管理与运维"),
    ("规划 ·", "H 规划与设计"),
    ("装调 ·", "D 应用服务"),
    ("局域网 ·", "B 局域网与组网"),
    ("无线 ·", "B 局域网与组网"),
    ("路由 ·", "C IP 与路由"),
    ("交换 ·", "B 局域网与组网"),
    ("IP ·", "C IP 与路由"),
    ("安全 ·", "F 网络安全"),
    ("服务 ·", "D 应用服务"),
]


def classify(topic, stem):
    hay_t = topic or ""
    hay_q = stem or ""
    for pre, lab in PREFIX_MAP:
        if hay_t.startswith(pre):
            return lab, pre
    for label, kws, scope in RULES:
        for kw in kws:
            if scope == "t":
                if kw in hay_t:
                    return label, kw
            elif scope == "q":
                if kw in hay_q:
                    return label, kw
            else:
                if kw in hay_t or kw in hay_q:
                    return label, kw
    return None, None


def load():
    rows = []
    for fn, alias in BANKS.items():
        p = os.path.join(ROOT, fn)
        if not os.path.exists(p):
            continue
        with open(p, encoding="utf-8-sig") as f:
            j = json.load(f)
        qs = j.get("questions") if isinstance(j, dict) else j
        for i, q in enumerate(qs or []):
            rows.append({
                "bank": alias, "file": fn, "idx": i,
                "no": q.get("no"), "t": q.get("t"), "sec": q.get("sec") or "",
                "topic": (q.get("topic") or "").strip(),
                "q": q.get("q") or "",
                "af": (q.get("af") or "").strip(),
                "a": q.get("a") or [],
            })
    return rows


def main():
    rows = load()
    by = collections.defaultdict(list)
    left = []
    for r in rows:
        lab, kw = classify(r["topic"], r["q"])
        r["domain"] = lab
        r["hit"] = kw
        if lab:
            by[lab].append(r)
        else:
            left.append(r)

    print("总题数 =", len(rows))
    print("已归类 =", len(rows) - len(left), " 未归类 =", len(left))
    print()
    order = ["A 技术基础", "B 局域网与组网", "C IP 与路由", "D 应用服务",
             "E 管理与运维", "F 网络安全", "G 配置与实操", "H 规划与设计"]
    print("=== 知识域 × 题型 ===")
    for lab in order:
        g = by.get(lab, [])
        s = sum(1 for x in g if x["t"] == "s")
        f = sum(1 for x in g if x["t"] == "f")
        print(f"{lab:<14} n={len(g):5d}  单选={s:5d}  填空={f:5d}")

    print()
    print("=== 仍未归类（按 topic 聚合）===")
    c = collections.Counter(r["topic"] or "(空)" for r in left)
    for topic, n in c.most_common(20):
        print(f"{n:5d}  {topic}")
    if left:
        print()
        print("样例题干：")
        for r in left[:8]:
            print("   -", (r["q"] or "")[:80])

    with open(r"I:\AI\logs\wl3_classify.json", "w", encoding="utf-8") as f:
        json.dump({"by_domain": {k: v for k, v in by.items()}, "unclassified": left}, f, ensure_ascii=False, indent=1)
    print()
    print("明细 -> I:\\AI\\logs\\wl3_classify.json")


if __name__ == "__main__":
    main()
