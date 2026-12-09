# -*- coding: utf-8 -*-
"""按云库《思博网络华为HCIA基础班》课程表（16 章，扫描件逐页读取）重排华为路由与交换考点。"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, "data", "final.json")

CH = [
    {"t": "一、网络基础与参考模型（HCIA 01–02）", "p": [
        "OSI 七层与 TCP/IP 四层对应：物理 / 数据链路 / 网络 / 传输 / 应用",
        "封装与解封装：数据 → 段 → 包 → 帧 → 比特；每层加自己的头",
        "TCP 三次握手（SYN、SYN+ACK、ACK）与四次挥手；窗口滑动机机制做流量控制",
        "UDP 无连接、开销小；常见端口 HTTP 80、HTTPS 443、SSH 22、Telnet 23、FTP 20/21、DNS 53、DHCP 67/68",
        "设备角色：交换机（二层转发）、路由器（三层选路）、防火墙（安全策略）、AP/AC（无线）",
        "局域网 / 城域网 / 广域网区别；星型、总线、环型、网状拓扑的取舍",
    ]},
    {"t": "二、常用协议与 IP 编址子网划分（HCIA 03–04）", "p": [
        "ARP 用 IP 换 MAC；免费 ARP 检测地址冲突；代理 ARP 跨网段代答",
        "ICMP：差错报告（目的不可达、超时）与重定向；ping / tracert 都靠它",
        "IPv4 报文关键字段：TTL 防环、协议号区分上层、分片与标识",
        "私网段 10.0.0.0/8、172.16.0.0/12、192.168.0.0/16；特殊地址 127.0.0.1、169.254、组播与广播",
        "子网划分：借主机位当网络位，可用主机数 2^n − 2；/26 可用 62 台",
        "VLSM 变长子网与 CIDR 汇总；网络地址、广播地址不能分配给主机",
    ]},
    {"t": "三、VRP 操作系统与设备管理（HCIA 05）", "p": [
        "三视图：用户视图 <Huawei> → system-view 进 [Huawei] → interface 进 [Huawei-GigabitEthernet0/0/1]，quit 退一层、return 回用户视图",
        "命令行帮助：? 列当前视图命令与参数，Tab 补全，命令可缩写到唯一前缀",
        "错误信息三种：Unrecognized（不认这条）/ Incomplete（参数不全）/ Wrong parameter（参数不对）",
        "VRP 文件系统：dir、pwd、cd、more、save 写配置、display current-configuration 看当前配置、display saved-configuration 看已保存配置",
        "用户级别 0–15（参观 / 监控 / 配置 / 管理）；Console、Telnet、SSH、WEB 网管四种登录方式",
        "改设备名 sysname、配管理地址 interface Vlanif + ip address；配置要 save 才在重启后保留",
    ]},
    {"t": "四、路由基础与静态路由（HCIA 06）", "p": [
        "路由表三要素：目的网段 / 掩码 / 下一跳或出接口；来源分直连、静态、动态",
        "最优路由：先比优先级（直连 0、OSPF 10、静态 60，越小越优），同优先级比开销",
        "最长掩码匹配原则：掩码越长越精确，先命中先转发",
        "静态路由 ip route-static 目的网段 掩码 下一跳；默认路由 0.0.0.0 0.0.0.0 指向出口",
        "路由递归：下一跳要先在路由表里能查到；等价路由做负载、浮动路由调优先级做备份",
        "路由汇总减少表项；汇总带来的环路要用空接口（NULL0）兜住",
    ]},
    {"t": "五、OSPF 动态路由（HCIA 07）", "p": [
        "动态路由分距离矢量（RIP，跳数上限 15）与链路状态（OSPF，用 SPF 算最短路径）",
        "OSPF 三张表：邻居表、LSDB 链路状态库、路由表；三张表对得上才算收敛",
        "报文五类：Hello、DD、LSR、LSU、LSAck；Hello 默认 10s、Dead 40s（广播网络）",
        "邻居状态机：Down → Init → 2-Way → ExStart → Exchange → Loading → Full",
        "DR/BDR 选举：先比接口优先级（默认 1，0 不参选），再比 Router ID，大者当选；广播网络才选",
        "区域：骨干 Area 0，非骨干必须挂在骨干上；ABR 连接两个区域、ASBR 引入外部路由",
        "配置：ospf 1 router-id x.x.x.x → area 0 → network 网段 反掩码",
    ]},
    {"t": "六、交换基础与 VLAN（HCIA 08）", "p": [
        "广播域与冲突域；交换机按 MAC 表转发：学源 MAC、查目的 MAC、未知单播泛洪",
        "MAC 地址 48 位，前 24 位厂商标识；单播 / 组播 / 广播帧的区分",
        "VLAN 隔离广播域；Access 口只属一个 VLAN，Trunk 口承载多个 VLAN 并打 802.1Q Tag",
        "华为命令：vlan batch 10 20、port link-type access/trunk、port default vlan 10、port trunk allow-pass vlan 10 20",
        "缺省 VLAN（PVID）：Access 口收到无 Tag 帧打自己 PVID，Trunk 口 PVID 帧发出时剥 Tag",
        "Hybrid 口可自由指定哪些 VLAN 带 Tag、哪些不带，是 Access 与 Trunk 的合体",
    ]},
    {"t": "七、STP 与三层互通（HCIA 09–10）", "p": [
        "二层环路危害：广播风暴、MAC 表抖动、重复帧；STP 用阻塞端口破环",
        "STP 选举：根桥（优先级小、再比 MAC）→ 每台非根选根端口 → 每条链路选指定端口 → 其余阻塞",
        "端口状态 Blocking / Listening / Learning / Forwarding；收敛慢，才有 RSTP 的快速收敛",
        "VLAN 间通信三条路：路由器物理口、路由器子接口（单臂路由 dot1q termination vid）、三层交换机 Vlanif",
        "Vlanif 要 up：本 VLAN 至少有一个 up 的成员口；三层交换机需 ip routing 才能转不同网段",
        "链路可靠性：Eth-Trunk 手工/LACP 聚合，提升带宽与冗余",
    ]},
    {"t": "八、ACL / NAT / 广域网接入（HCIA 11、14–15）", "p": [
        "ACL 分类与编号：基本 2000–2999 只看源 IP，高级 3000–3999 看源/目的/协议/端口",
        "通配符（反掩码）：0 表示这一位必须匹配，1 表示忽略；192.168.1.0 0.0.0.255 匹配整个 /24",
        "ACL 匹配机制：从上到下逐条匹配，命中即停；末尾隐含 deny，配完记得放行其余流量",
        "NAT：静态一对一、动态多对多、NAPT（easy-ip）多对一；NAT Server 做内网服务发布",
        "PPP 链路：LCP 协商 → 认证（PAP 明文 / CHAP 三次）→ NCP 协商网络层参数",
        "PPPoE 三阶段：发现（PADI/PADO/PADR/PADS）→ 会话 → 终结；家用宽带拨号就是这套",
    ]},
]

d = json.load(open(P, encoding="utf-8"))
for s in d["subjects"]:
    if s["key"] == "hcie":
        s["chapters"] = CH
        s["src"] = "按云库《思博网络华为HCIA基础班》课程表 16 章归并为 8 章（扫描件无文字层，已逐页读取整理）；HCIP 提升班 16 章作为进阶参考"
json.dump(d, open(P, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("hcie chapters:", len(CH), "points:", sum(len(c["p"]) for c in CH))