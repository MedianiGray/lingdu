# -*- coding: utf-8 -*-
"""三级网络技术 · 综合应用题库（wl3-big，非真题，2026-12-26）。

为什么单独建库：40/40/20 里唯一没底的 20 分就是综合应用题——它考的不是背，
是「读需求 → 排主机数 → 定掩码 → 算网络号/可用范围 → 写配置」这条链。
这库按真题形态组织：一道大题 = 一组题，5 空 × 4 分 = 20 分，每空答案唯一、可自动判分。

三类题：
A 规划型：给地址块与主机需求，填掩码、网络地址、首/末可用地址、广播地址（脚本用 ipaddress 算，跑完自检）
B 配置型：给场景，填命令里的关键参数（H3C / VRP 语法，须按考点考试环境核对）
C 反算型：给 IP + 掩码，填网络地址、广播地址、可用主机数、首/末可用地址

跑法：python3 -X utf8 tools/add_bank_wl3_big.py
产物：data/banks/wl3-big.json（入库命令见文件末尾提示）
"""
import ipaddress
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "banks", "wl3-big.json")

SEC = "综合应用题"
PER = 4.0          # 每空 4 分，5 空 20 分
Q = []
CHECKS = []        # 自检：(题干预期算法, 答案)


def add_group(title, topic, stem_lines, blanks):
    """blanks: [(题干文字, 标准答案)]，长度应为 5。"""
    for text, ans in blanks:
        Q.append({"t": "f", "topic": topic, "q": text, "o": [], "a": [], "af": ans,
                  "sec": SEC, "score": PER, "group": title})
    CHECKS.append((title, len(blanks)))


def min_prefix(need):
    """能容纳 need 台主机的最大掩码长度（前缀）。"""
    h = 1
    while (2 ** h - 2) < need:
        h += 1
    return 32 - h


def plan_block(base_cidr, prefix, index):
    net = ipaddress.ip_network(base_cidr, strict=False)
    return list(net.subnets(new_prefix=prefix))[index]


# ---------------- A 组：规划型（脚本算，含自检） ----------------
A_CASES = [
    ("某公司分到 172.20.0.0/16，行政部需要 900 台主机，按顺序占用第一个子网。",
     "172.20.0.0/16", 900, 0, "规划 · 子网划分"),
    ("某高校分到 10.12.0.0/16，图书馆需要 500 台主机，按顺序占用第一个子网。",
     "10.12.0.0/16", 500, 0, "规划 · 子网划分"),
    ("某单位分到 192.168.32.0/24，财务科需要 60 台主机，按顺序占用第一个子网。",
     "192.168.32.0/24", 60, 0, "规划 · 子网划分"),
    ("某园区分到 172.18.0.0/16，研发中心需要 2000 台主机，按顺序占用第一个子网。",
     "172.18.0.0/16", 2000, 0, "规划 · 子网划分"),
    ("某公司分到 10.30.0.0/16，客服部需要 120 台主机，按顺序占用第三个子网（序号从 1 起算）。",
     "10.30.0.0/16", 120, 2, "规划 · 子网划分"),
    ("某医院分到 172.24.8.0/21，影像科需要 100 台主机，按顺序占用第一个子网。",
     "172.24.8.0/21", 100, 0, "规划 · 子网划分"),
    # ---- 第二批（2026-12-26 扩到 20 道大题）----
    ("某中学分到 172.16.32.0/19，网络机房需要 300 台主机，按顺序占用第一个子网。",
     "172.16.32.0/19", 300, 0, "规划 · 子网划分"),
    ("某公司分到 10.64.0.0/14，数据分析部需要 1000 台主机，按顺序占用第一个子网。",
     "10.64.0.0/14", 1000, 0, "规划 · 子网划分"),
    ("某机关分到 192.168.100.0/22，会议中心需要 400 台主机，按顺序占用第二个子网（序号从 1 起算）。",
     "192.168.100.0/22", 400, 1, "规划 · 子网划分"),
]

for stem, cidr, need, idx, topic in A_CASES:
    p = min_prefix(need)
    sub = plan_block(cidr, p, idx)
    assert sub.num_addresses - 2 >= need, (stem, sub, need)
    title = "综合应用题 · A 型（规划）：%s（5 空 × 4 分）" % stem.split("，")[0]
    blanks = [
        ("%s（1）该部门应采用的子网掩码是（用点分十进制填写）。" % stem, str(sub.netmask)),
        ("%s（2）该子网的网络地址是（　）。" % stem, str(sub.network_address)),
        ("%s（3）该子网第一个可用主机地址是（　）。" % stem, str(sub.network_address + 1)),
        ("%s（4）该子网最后一个可用主机地址是（　）。" % stem, str(sub.broadcast_address - 1)),
        ("%s（5）该子网的广播地址是（　）。" % stem, str(sub.broadcast_address)),
    ]
    add_group(title, topic, [stem], blanks)

# ---------------- C 组：反算型（给 IP + 掩码） ----------------
C_CASES = [
    ("某主机地址为 192.168.10.130/26。", "192.168.10.130/26", "规划 · 子网划分"),
    ("某主机地址为 172.16.5.77/27。", "172.16.5.77/27", "规划 · 子网划分"),
    ("某主机地址为 10.1.2.200/28。", "10.1.2.200/28", "规划 · 子网划分"),
    # ---- 第二批（2026-12-26）----
    ("某主机地址为 172.16.9.190/29。", "172.16.9.190/29", "规划 · 子网划分"),
    ("某主机地址为 10.20.30.66/30。", "10.20.30.66/30", "规划 · 子网划分"),
]

for stem, iface, topic in C_CASES:
    itf = ipaddress.ip_interface(iface)
    sub = itf.network
    title = "综合应用题 · C 型（反算）：%s（5 空 × 4 分）" % iface
    blanks = [
        ("%s（1）该主机所在子网的网络地址是（　）。" % stem, str(sub.network_address)),
        ("%s（2）该子网的广播地址是（　）。" % stem, str(sub.broadcast_address)),
        ("%s（3）该子网可用的主机地址共有（　）个（填数字）。" % stem, str(sub.num_addresses - 2)),
        ("%s（4）该子网的第一个可用主机地址是（　）。" % stem, str(sub.network_address + 1)),
        ("%s（5）该子网的子网掩码是（用点分十进制填写）。" % stem, str(sub.netmask)),
    ]
    add_group(title, topic, [stem], blanks)

# ---------------- B 组：配置型（手写，答案唯一） ----------------
B_CASES = [
    {
        "title": "综合应用题 · B 型（配置）：VLAN 与静态路由（5 空 × 4 分）",
        "topic": "上机 · 交换机与路由配置",
        "stem": ("交换机 SW1 上：创建 VLAN 20，把 GigabitEthernet1/0/1 以接入模式划入 VLAN 20；"
                 "上行口 GigabitEthernet1/0/24 配成 Trunk 并只放行 VLAN 20 与 VLAN 30；"
                 "路由器 R1 上配置一条默认路由，下一跳为 10.1.1.2，最后保存配置。"
                 "（命令按 H3C / 华为 VRP 通用语法写，界面以考点考试环境为准）"),
        "blanks": [
            ("（1）把 G1/0/1 划入 VLAN 20，命令中 access vlan 后面应填（　）。", "20"),
            ("（2）把 G1/0/24 配成 Trunk，接口下第一条命令是 port link-type（　）。", "trunk"),
            ("（3）在 Trunk 口放行 VLAN 20 与 30：port trunk permit vlan（　）。", "20 30"),
            ("（4）在 R1 上配置默认路由：ip route-static 0.0.0.0 0（　）。", "10.1.1.2"),
            ("（5）保存当前配置的命令是（　）。", "save"),
        ],
    },
    {
        "title": "综合应用题 · B 型（配置）：ACL 限制访问（5 空 × 4 分）",
        "topic": "上机 · ACL 配置",
        "stem": ("要在路由器 R1 上做一条高级 ACL（编号 3000），禁止 192.168.10.0/24 网段访问 172.16.1.100 的 80 端口，"
                 "并把这条 ACL 应用在 GigabitEthernet0/0 接口的入方向。"),
        "blanks": [
            ("（1）高级 ACL 的编号范围从 3000 起，配置命令开头是 acl number（　）。", "3000"),
            ("（2）匹配 192.168.10.0/24 全网段，source 后面应写地址加反掩码（　）。", "192.168.10.0 0.0.0.255"),
            ("（3）匹配目的主机 172.16.1.100，destination 后面应填（　）。", "172.16.1.100 0"),
            ("（4）匹配 80 端口，命令片段是 destination-port eq（　）。", "80"),
            ("（5）在 G0/0 入方向应用该 ACL：traffic-filter inbound acl（　）。", "3000"),
        ],
    },
    {
        "title": "综合应用题 · B 型（配置）：NAT 让内网上网（5 空 × 4 分）",
        "topic": "上机 · NAT 配置",
        "stem": ("小型网络内网为 192.168.1.0/24，出口路由器 R1 的 GigabitEthernet0/1 接运营商，"
                 "公网地址为 202.1.1.1/30，网关为 202.1.1.2。要求用 NAT 让内网全部主机借用该公网地址上网。"),
        "blanks": [
            ("（1）先建一条基本 ACL 匹配内网，acl number 后面填（　）。", "2000"),
            ("（2）ACL 中允许内网：rule permit source 192.168.1.0（　）。", "0.0.0.255"),
            ("（3）在 G0/1 出方向做 NAT：nat outbound（　）（填 ACL 编号）。", "2000"),
            ("（4）给 G0/1 配公网地址：ip address 202.1.1.1（　）（点分十进制掩码）。", "255.255.255.252"),
            ("（5）内网访问公网还缺一条默认路由，下一跳填（　）。", "202.1.1.2"),
        ],
    },
    # ---- 第二批（2026-12-26 扩到 20 道大题）----
    {
        "title": "综合应用题 · B 型（配置）：OSPF 单区域（5 空 × 4 分）",
        "topic": "上机 · 路由协议配置",
        "stem": ("路由器 R1 的 GigabitEthernet0/0 接 10.1.1.0/24 网段，GigabitEthernet0/1 接 10.2.2.0/24 网段，"
                 "要求用 OSPF 单区域让两个网段互通，进程号 1，router-id 指定为 1.1.1.1。"
                 "（命令按 H3C / 华为 VRP 通用语法写，界面以考点考试环境为准）"),
        "blanks": [
            ("（1）启动 OSPF 进程并指定 router-id：ospf 1 router-id（　）。", "1.1.1.1"),
            ("（2）进入 OSPF 区域：area（　）。", "0"),
            ("（3）宣告 10.1.1.0/24 网段：network 10.1.1.0（　）（填反掩码）。", "0.0.0.255"),
            ("（4）宣告 10.2.2.0/24 网段：network 10.2.2.0（　）（填反掩码）。", "0.0.0.255"),
            ("（5）查看 OSPF 邻居状态：display ospf（　）。", "peer"),
        ],
    },
    {
        "title": "综合应用题 · B 型（配置）：DHCP 服务器（5 空 × 4 分）",
        "topic": "上机 · 服务配置",
        "stem": ("在交换机 SW1 上开 DHCP 服务器，给 VLAN 10 的终端分配地址：地址池名 p1，网段 192.168.1.0/24，"
                 "网关 192.168.1.1，DNS 服务器 114.114.114.114。"
                 "（命令按 H3C / 华为 VRP 通用语法写，界面以考点考试环境为准）"),
        "blanks": [
            ("（1）开启 DHCP 服务：dhcp（　）。", "enable"),
            ("（2）创建地址池：dhcp server ip-pool（　）。", "p1"),
            ("（3）宣告可分配的网段：network 192.168.1.0 mask（　）。", "255.255.255.0"),
            ("（4）给客户端下发网关：gateway-list（　）。", "192.168.1.1"),
            ("（5）给客户端下发 DNS：dns-list（　）。", "114.114.114.114"),
        ],
    },
    {
        "title": "综合应用题 · B 型（配置）：NAT Server 对外发布（5 空 × 4 分）",
        "topic": "上机 · NAT 配置",
        "stem": ("出口路由器 R1 的 GigabitEthernet0/1 接公网，地址 202.1.1.1；内网 Web 服务器 192.168.1.10 提供 80 端口服务，"
                 "内网 FTP 服务器 192.168.1.20 提供 21 端口服务，要求把这两个服务发布到公网地址上。"
                 "（命令按 H3C / 华为 VRP 通用语法写，界面以考点考试环境为准）"),
        "blanks": [
            ("（1）发布 Web：nat server protocol tcp global 202.1.1.1 80 inside（　）80。", "192.168.1.10"),
            ("（2）发布 FTP：nat server protocol tcp global 202.1.1.1（　）inside 192.168.1.20 21。", "21"),
            ("（3）若要求外网改用 8080 端口访问内网 80，global 202.1.1.1 后面填的端口是（　）。", "8080"),
            ("（4）查看已配置的 NAT Server 表项：display nat（　）。", "server"),
            ("（5）保存配置命令 save 交互确认，提示 [Y/N] 时输入（　）。", "Y"),
        ],
    },
]

for c in B_CASES:
    add_group(c["title"], c["topic"], [c["stem"]], c["blanks"])

# ---------------- 自检：逐空重算，答案必须对得上 ----------------
def verify():
    for title, n in CHECKS:
        assert n == 5, "每组必须 5 空：%s 有 %d 空" % (title, n)
    for q in Q:
        assert q["af"], ("空答案", q["q"][:30])
        assert q["score"] == PER and q["sec"] == SEC
    # A 型逐题复核：把答案当 IP 解析回来，看是否真在子网内
    for stem, cidr, need, idx, _t in A_CASES:
        p = min_prefix(need)
        sub = plan_block(cidr, p, idx)
        grp = [q for q in Q if q["group"] and q["group"].endswith(stem.split("，")[0] + "（5 空 × 4 分）")]
        assert grp, stem
        nm, na, first, last, bc = [x["af"] for x in grp[:5]]
        assert ipaddress.ip_address(nm) == sub.netmask
        assert ipaddress.ip_address(na) == sub.network_address
        assert ipaddress.ip_address(first) == sub.network_address + 1
        assert ipaddress.ip_address(last) == sub.broadcast_address - 1
        assert ipaddress.ip_address(bc) == sub.broadcast_address
    for stem, iface, _t in C_CASES:
        sub = ipaddress.ip_interface(iface).network
        grp = [q for q in Q if q["group"] and iface in q["group"]]
        assert grp
        na, bc, n, first, nm = [x["af"] for x in grp[:5]]
        assert ipaddress.ip_address(na) == sub.network_address
        assert ipaddress.ip_address(bc) == sub.broadcast_address
        assert int(n) == sub.num_addresses - 2
        assert ipaddress.ip_address(first) == sub.network_address + 1
        assert ipaddress.ip_address(nm) == sub.netmask
    return len(set(q["group"] for q in Q))


def main():
    groups = verify()
    doc = {
        "meta": {
            "key": "wl3-big",
            "name": "三级网络技术 · 综合应用题（规划与配置 · 非真题）",
            "case": "E",
            "source": "按 NCRE 三级网络技术（2025 版大纲）第五部分「上机操作」与第二部分组网条目自编，答案用 ipaddress 逐题复算",
            "note": "一道大题 5 空 × 4 分 = 20 分，与真题综合应用 20 分对齐；A/C 型答案是脚本算的、可复核，B 型命令按 H3C / 华为 VRP 通用语法写，界面以考点考试环境为准。非真题原题。",
        },
        "questions": Q,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    print("wl3-big：%d 道大题 / %d 空 / 满分 %g 分" % (groups, len(Q), groups * 20))
    bytopic = {}
    for q in Q:
        bytopic[q["topic"]] = bytopic.get(q["topic"], 0) + 1
    for k in sorted(bytopic, key=lambda x: -bytopic[x]):
        print("  %-22s %d 空" % (k, bytopic[k]))


if __name__ == "__main__":
    main()
